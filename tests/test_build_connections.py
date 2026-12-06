import pandas as pd
import pytest

from data_processing.build_connections import (
    add_connection_distances,
    add_route_distances,
    aggregate_connections,
    build_nodes,
    build_trip_connections,
)


def test_orders_stops_filters_trips_and_preserves_inputs():
    stop_times = pd.DataFrame({
        "trip_id": ["T1", "T2", "T1", "T3", "T2", "T1"],
        "stop_id": ["B", "E", "A", "X", "D", "C"],
        "stop_sequence": ["10", "20", "2", "1", "10", "20"],
    })

    active_trips = pd.DataFrame({
        "trip_id": ["T1", "T2"],
        "route_id": ["R1", "R2"],
    })

    original_stops = stop_times.copy(deep=True)
    original_trips = active_trips.copy(deep=True)

    result = build_trip_connections(stop_times, active_trips)

    assert list(result.itertuples(index=False, name=None)) == [
        ("T1", "R1", "A", "B"),
        ("T1", "R1", "B", "C"),
        ("T2", "R2", "D", "E"),
    ]

    pd.testing.assert_frame_equal(stop_times, original_stops)
    pd.testing.assert_frame_equal(active_trips, original_trips)

def test_counts_repeated_trips_and_loop_traversals():
    stop_times = pd.DataFrame({
        "trip_id": ["T1"] * 4 + ["T2"] * 2 + ["T3"] * 2,
        "stop_id": ["A", "B", "A", "B", "A", "B", "A", "B"],
        "stop_sequence": [0, 1, 2, 3, 0, 1, 0, 1],
    })

    active_trips = pd.DataFrame({
        "trip_id": ["T1", "T2", "T3"],
        "route_id": ["R1", "R1", "R2"],
    })

    connections = build_trip_connections(stop_times, active_trips)

    edges = aggregate_connections(connections).set_index(
        ["from_stop_id", "to_stop_id"]
    )

    assert len(edges) == 2
    assert edges.loc[("A", "B"), "frequency"] == 4
    assert edges.loc[("A", "B"), "route_count"] == 2
    assert edges.loc[("B", "A"), "frequency"] == 1
    assert edges.loc[("B", "A"), "route_count"] == 1
    assert edges["frequency"].sum() == len(connections) == 5

@pytest.mark.parametrize("include_trip", [True, False])
def test_handles_single_stop_or_no_active_trips(include_trip):
    stop_times = pd.DataFrame({
        "trip_id": ["T1"],
        "stop_id": ["A"],
        "stop_sequence": [0],
    })

    active_trips = pd.DataFrame({
        "trip_id": ["T1"],
        "route_id": ["R1"],
    })

    if not include_trip:
        active_trips = active_trips.iloc[:0]

    connections = build_trip_connections(stop_times, active_trips)
    edges = aggregate_connections(connections)

    assert connections.empty
    assert edges.empty
    assert list(edges.columns) == [
        "from_stop_id", "to_stop_id", "frequency", "route_count"
    ]

def test_builds_nodes_with_standard_columns_and_preserves_input():
    stops = pd.DataFrame({
        "stop_id": ["A", "B"],
        "stop_name": ["Alpha", "Beta"],
        "stop_lat": [51.0, 51.1],
        "stop_lon": [-114.0, -114.1],
        "stop_code": ["1", "2"],
    })
    original = stops.copy(deep=True)
    nodes = build_nodes(
        stops, ["stop_id", "stop_name", "stop_lat", "stop_lon"]
    )
    assert list(nodes.columns) == ["node_id", "name", "lat", "lon"]
    assert nodes["node_id"].tolist() == ["A", "B"]
    pd.testing.assert_frame_equal(stops, original)

@pytest.fixture
def distance_nodes():
    """A, B and C lie 0.009 degrees of latitude apart, which is about 1 km."""
    return pd.DataFrame({
        "node_id": ["A", "B", "C"],
        "name": ["Alpha", "Beta", "Gamma"],
        "lat": [51.000, 51.009, 51.027],
        "lon": [-114.0, -114.0, -114.0],
    })

def test_straight_line_distance_uses_the_haversine_formula(distance_nodes):
    edges = pd.DataFrame({
        "from_stop_id": ["A", "B"],
        "to_stop_id": ["B", "C"],
        "frequency": [3, 1],
        "route_count": [1, 1],
    })
    original = edges.copy(deep=True)

    result = add_connection_distances(edges, distance_nodes)

    assert list(result.columns) == [
        "from_stop_id", "to_stop_id", "frequency", "route_count", "distance_km"
    ]
    # one degree of latitude is 111.195 km, so 0.009 degrees is 1.0008 km
    assert result["distance_km"].tolist() == pytest.approx([1.0008, 2.0016], rel=1e-3)
    pd.testing.assert_frame_equal(edges, original)

def test_a_degree_of_longitude_is_shorter_than_a_degree_of_latitude():
    nodes = pd.DataFrame({
        "node_id": ["N", "S", "W", "E"],
        "name": ["North", "South", "West", "East"],
        "lat": [61.0, 60.0, 60.0, 60.0],
        "lon": [10.0, 10.0, 10.0, 11.0],
    })
    edges = pd.DataFrame({
        "from_stop_id": ["S", "W"],
        "to_stop_id": ["N", "E"],
    })

    result = add_connection_distances(edges, nodes)

    north_south, west_east = result["distance_km"]

    # at 60 degrees north, one degree of longitude is half a degree of latitude
    assert north_south == pytest.approx(111.195, rel=1e-3)
    assert west_east == pytest.approx(111.195 / 2, rel=1e-2)

def test_distance_is_the_same_in_both_directions(distance_nodes):
    edges = pd.DataFrame({
        "from_stop_id": ["A", "C"],
        "to_stop_id": ["C", "A"],
    })

    result = add_connection_distances(edges, distance_nodes)

    assert result["distance_km"].iloc[0] == pytest.approx(result["distance_km"].iloc[1])

def test_distance_of_no_edges_is_an_empty_column(distance_nodes):
    edges = pd.DataFrame({"from_stop_id": [], "to_stop_id": []})

    result = add_connection_distances(edges, distance_nodes)

    assert result.empty
    assert "distance_km" in result.columns

@pytest.fixture
def distance_stop_times():
    """
    T1: A, B, C with shape distances 0, 1.0, 3.0 (one trip each way is T2)
    T2: A, B with shape distances 0, 1.2
    T3 (inactive): B, C with a very different distance
    """
    return pd.DataFrame({
        "trip_id": ["T1", "T1", "T1", "T2", "T2", "T3", "T3"],
        "stop_id": ["A", "B", "C", "A", "B", "B", "C"],
        "stop_sequence": [1, 2, 3, 1, 2, 1, 2],
        "shape_dist_traveled": [0.0, 1.0, 3.0, 0.0, 1.2, 0.0, 99.0],
    })

@pytest.fixture
def distance_edges(distance_nodes):
    edges = pd.DataFrame({
        "from_stop_id": ["A", "B"],
        "to_stop_id": ["B", "C"],
        "frequency": [2, 1],
        "route_count": [1, 1],
    })
    return add_connection_distances(edges, distance_nodes)

def test_route_distance_is_the_median_distance_between_consecutive_stops(
        distance_edges, distance_stop_times):
    active_trips = pd.DataFrame({"trip_id": ["T1", "T2"], "route_id": ["R1", "R1"]})

    result = add_route_distances(distance_edges, distance_stop_times, active_trips)

    assert result["from_stop_id"].tolist() == ["A", "B"]
    # A to B is 1.0 on T1 and 1.2 on T2, B to C is 2.0 (T3 is not active)
    assert result["route_distance_km"].tolist() == pytest.approx([1.1, 2.0])

def test_unusable_route_distances_fall_back_to_the_straight_line(
        distance_edges, distance_stop_times):
    active_trips = pd.DataFrame({"trip_id": ["T1", "T2"], "route_id": ["R1", "R1"]})
    # the only record for B to C now goes backwards
    distance_stop_times.loc[2, "shape_dist_traveled"] = 0.5

    result = add_route_distances(distance_edges, distance_stop_times, active_trips)

    assert result["route_distance_km"].iloc[0] == pytest.approx(1.1)
    assert result["route_distance_km"].iloc[1] == pytest.approx(
        distance_edges["distance_km"].iloc[1]
    )

def test_route_distances_in_metres_are_rejected(distance_edges, distance_stop_times):
    active_trips = pd.DataFrame({"trip_id": ["T1", "T2"], "route_id": ["R1", "R1"]})
    distance_stop_times["shape_dist_traveled"] *= 1000

    with pytest.raises(ValueError, match="does not look like kilometres"):
        add_route_distances(distance_edges, distance_stop_times, active_trips)

def test_route_distances_do_not_change_their_inputs(distance_edges, distance_stop_times):
    active_trips = pd.DataFrame({"trip_id": ["T1", "T2"], "route_id": ["R1", "R1"]})
    original_edges = distance_edges.copy(deep=True)
    original_stop_times = distance_stop_times.copy(deep=True)

    add_route_distances(distance_edges, distance_stop_times, active_trips)

    pd.testing.assert_frame_equal(distance_edges, original_edges)
    pd.testing.assert_frame_equal(distance_stop_times, original_stop_times)
