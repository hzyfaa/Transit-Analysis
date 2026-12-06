import networkx as nx
import pandas as pd
import pytest

from algorithms.betweenness import (
    calculate_approx_betweenness,
    calculate_betweenness,
)


@pytest.fixture
def shortcut_graph():
    """
    A -> B -> C is two connections, and A -> C is one long connection.

    By connections, the shortest path from A to C is the direct one.
    By distance, the path through B (1 + 1 = 2 km) beats the direct one (10 km).
    """
    graph = nx.DiGraph()
    graph.add_edge("A", "B", distance_km=1.0)
    graph.add_edge("B", "C", distance_km=1.0)
    graph.add_edge("A", "C", distance_km=10.0)
    return graph


def test_default_betweenness_counts_connections_not_distances(shortcut_graph):
    scores = calculate_betweenness(shortcut_graph).set_index("stop_id")["betweenness"]

    assert scores["B"] == 0


def test_distance_betweenness_follows_the_shortest_distance(shortcut_graph):
    result = calculate_betweenness(shortcut_graph, weight="distance_km")

    assert list(result.columns) == ["stop_id", "betweenness"]

    scores = result.set_index("stop_id")["betweenness"]

    # B lies on the only shortest path from A to C, out of (3-1)*(3-2) = 2 pairs
    assert scores["B"] == pytest.approx(1 / 2)
    assert result["stop_id"].tolist()[0] == "B"


def test_sampling_every_stop_matches_exact_distance_betweenness(shortcut_graph):
    exact = calculate_betweenness(shortcut_graph, weight="distance_km")
    sampled = calculate_approx_betweenness(
        shortcut_graph, sample_size=3, seed=0, weight="distance_km"
    )

    assert list(sampled.columns) == ["stop_id", "approx_betweenness"]

    exact_scores = exact.set_index("stop_id")["betweenness"]
    sampled_scores = sampled.set_index("stop_id")["approx_betweenness"]

    for stop in exact_scores.index:
        assert sampled_scores[stop] == pytest.approx(exact_scores[stop])


def test_a_missing_distance_is_rejected_instead_of_counted_as_one(shortcut_graph):
    del shortcut_graph.edges["A", "C"]["distance_km"]

    with pytest.raises(ValueError, match="Every connection needs a 'distance_km' value"):
        calculate_betweenness(shortcut_graph, weight="distance_km")

    with pytest.raises(ValueError, match="Every connection needs a 'distance_km' value"):
        calculate_approx_betweenness(shortcut_graph, 2, seed=0, weight="distance_km")


def test_approximation_is_repeatable_with_the_same_seed():
    graph = nx.gnp_random_graph(30, 0.15, seed=3, directed=True)
    graph = nx.relabel_nodes(graph, str)

    first = calculate_approx_betweenness(graph, sample_size=10, seed=7)
    second = calculate_approx_betweenness(graph, sample_size=10, seed=7)

    pd.testing.assert_frame_equal(first, second)


def test_sample_size_larger_than_graph_is_capped(shortcut_graph):
    result = calculate_approx_betweenness(shortcut_graph, sample_size=1000, seed=1)

    assert len(result) == 3
