import pandas as pd
import pytest

from graph.build_graph import build_transit_graph


@pytest.fixture
def nodes():
    return pd.DataFrame({
        "node_id": ["A", "B", "C"],
        "name": ["Alpha", "Beta", "Gamma"],
        "lat": [51.0, 51.1, 51.2],
        "lon": [-114.0, -114.1, -114.2],
    })


@pytest.fixture
def edges():
    return pd.DataFrame({
        "from_stop_id": ["A", "B"],
        "to_stop_id": ["B", "A"],
        "frequency": [4, 1],
        "route_count": [2, 1],
    })


def test_builds_directed_graph_and_keeps_unconnected_stops(nodes, edges):
    original_nodes = nodes.copy(deep=True)
    original_edges = edges.copy(deep=True)

    graph = build_transit_graph(nodes, edges)

    assert graph.is_directed()
    assert set(graph.nodes) == {"A", "B", "C"}
    assert graph.nodes["A"]["name"] == "Alpha"
    assert graph.nodes["A"]["lat"] == 51.0
    assert graph.edges["A", "B"]["frequency"] == 4
    assert graph.edges["A", "B"]["route_count"] == 2
    assert graph.edges["B", "A"]["frequency"] == 1
    assert graph.degree("C") == 0
    pd.testing.assert_frame_equal(nodes, original_nodes)
    pd.testing.assert_frame_equal(edges, original_edges)


def test_rejects_missing_columns(nodes, edges):
    with pytest.raises(ValueError, match=r"df_aggregated_edges: requires frequency"):
        build_transit_graph(nodes, edges.drop(columns=["frequency"]))


def test_rejects_edges_to_unknown_stops(nodes, edges):
    edges.loc[0, "to_stop_id"] = "MISSING"

    with pytest.raises(ValueError, match="do not exist in df_nodes"):
        build_transit_graph(nodes, edges)


def test_rejects_duplicate_directed_connections(nodes, edges):
    edges = pd.concat([edges, edges.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError, match=r"df_aggregated_edges: .*duplicate keys: from_stop_id, to_stop_id"):
        build_transit_graph(nodes, edges)


def test_rejects_duplicate_node_ids(nodes, edges):
    nodes.loc[1, "node_id"] = "A"

    with pytest.raises(ValueError, match=r"df_nodes: .*duplicate keys: node_id"):
        build_transit_graph(nodes, edges)


@pytest.mark.parametrize("bad_value", [0, -2, 1.5, "many"])
def test_rejects_invalid_frequency(nodes, edges, bad_value):
    edges["frequency"] = edges["frequency"].astype(object)
    edges.loc[0, "frequency"] = bad_value

    with pytest.raises(ValueError, match="frequency must contain positive"):
        build_transit_graph(nodes, edges)


def test_rejects_out_of_range_coordinates(nodes, edges):
    nodes.loc[0, "lat"] = 123.0

    with pytest.raises(ValueError, match="Latitude out of range"):
        build_transit_graph(nodes, edges)


def test_distance_columns_are_stored_on_the_edges(nodes, edges):
    edges["distance_km"] = [1.5, 1.5]
    edges["route_distance_km"] = [2.0, None]

    graph = build_transit_graph(nodes, edges)

    assert graph.edges["A", "B"]["distance_km"] == 1.5
    assert graph.edges["A", "B"]["route_distance_km"] == 2.0
    # an unknown distance is left off the edge instead of stored as NaN
    assert "route_distance_km" not in graph.edges["B", "A"]


def test_edges_have_no_distance_attributes_without_distance_columns(nodes, edges):
    graph = build_transit_graph(nodes, edges)

    assert set(graph.edges["A", "B"]) == {"frequency", "route_count"}
