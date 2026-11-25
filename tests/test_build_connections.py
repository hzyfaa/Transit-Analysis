import pandas as pd
import pytest

from data_processing.build_connections import (
    build_nodes,
    build_trip_connections,
    aggregate_connections,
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