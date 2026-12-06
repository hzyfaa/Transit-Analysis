import networkx as nx
import pandas as pd
import pytest

from experiments.connectivity import (
    calculate_largest_scc,
    simulate_stop_removals,
    summarize_connectivity,
)
from run_connectivity import main as run_connectivity_main


def add_triangle(graph, stops):
    # connect the stops both ways so they form one component
    for stop_1 in stops:
        for stop_2 in stops:
            if stop_1 != stop_2:
                graph.add_edge(stop_1, stop_2)


@pytest.fixture
def hub_graph():
    # two triangles (A, B, C) and (D, E, F) that only meet through the hub H
    graph = nx.DiGraph()
    add_triangle(graph, ["A", "B", "C"])
    add_triangle(graph, ["D", "E", "F"])

    for stop in ["A", "D"]:
        graph.add_edge("H", stop)
        graph.add_edge(stop, "H")

    return graph


def make_ranking(stop_ids, scores):
    return pd.DataFrame({
        "stop_id": stop_ids,
        "total_degree": scores,
    })


@pytest.fixture
def hub_rankings():
    stops = ["H", "A", "D", "B", "C", "E", "F"]

    return {"degree": make_ranking(stops, [7, 6, 5, 4, 3, 2, 1])}


def test_largest_scc_ignores_one_way_connections():
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("B", "A")])
    graph.add_edges_from([("C", "D"), ("D", "E"), ("E", "C")])
    graph.add_edge("B", "C")
    graph.add_node("F")

    assert calculate_largest_scc(graph) == 3


def test_largest_scc_of_an_empty_graph_is_zero():
    assert calculate_largest_scc(nx.DiGraph()) == 0


def test_removing_the_hub_splits_the_network(hub_graph, hub_rankings):
    result = simulate_stop_removals(
        hub_graph, hub_rankings, [0, 1 / 7], ["degree"]
    )

    assert result["stops_removed"].tolist() == [0, 1]
    assert result["largest_scc_size"].tolist() == [7, 3]
    assert result["retained_fraction"].tolist() == pytest.approx([1, 3 / 7])


def test_ties_are_broken_by_stop_id(hub_graph):
    # every score is the same so stop A is removed first
    # B and C are left apart from H, D, E and F, so the largest part has 4 stops
    tied = make_ranking(["H", "F", "E", "D", "C", "B", "A"], [1] * 7)

    result = simulate_stop_removals(hub_graph, {"degree": tied}, [1 / 7], ["degree"])

    assert result["largest_scc_size"].tolist() == [4]


def test_random_removal_records_trials_and_seeds(hub_graph, hub_rankings):
    result = simulate_stop_removals(
        hub_graph, hub_rankings, [0, 1 / 7], ["random"], trials=4, seed=10
    )

    assert len(result) == 8
    assert sorted(result["trial"].unique()) == [0, 1, 2, 3]
    assert sorted(result["seed"].unique()) == [10, 11, 12, 13]

    # nothing removed means the whole network is kept
    assert result.loc[result["removal_fraction"] == 0, "retained_fraction"].eq(1).all()


def test_same_seed_gives_the_same_random_removals(hub_graph, hub_rankings):
    settings = {"removal_fractions": [0.2, 0.5], "methods": ["random"], "trials": 5, "seed": 3}

    first = simulate_stop_removals(hub_graph, hub_rankings, **settings)
    second = simulate_stop_removals(hub_graph, hub_rankings, **settings)

    pd.testing.assert_frame_equal(first, second)


def test_random_removal_is_never_worse_than_removing_the_hub(hub_graph, hub_rankings):
    # removing any other single stop leaves 4 or more stops connected, the hub leaves 3
    targeted = simulate_stop_removals(hub_graph, hub_rankings, [1 / 7], ["degree"])
    random = simulate_stop_removals(
        hub_graph, hub_rankings, [1 / 7], ["random"], trials=20, seed=0
    )

    assert (random["retained_fraction"] >= targeted["retained_fraction"].iloc[0]).all()


def test_methods_keep_the_order_they_were_given(hub_graph, hub_rankings):
    result = simulate_stop_removals(
        hub_graph, hub_rankings, [0, 0.5], ["random", "degree"], trials=2, seed=0
    )

    assert result["method"].tolist() == ["random"] * 4 + ["degree"] * 2


@pytest.mark.parametrize("fractions", [[-0.1], [1.5]])
def test_rejects_fractions_outside_zero_to_one(hub_graph, hub_rankings, fractions):
    with pytest.raises(ValueError, match="between 0 and 1"):
        simulate_stop_removals(hub_graph, hub_rankings, fractions, ["degree"])


def test_rejects_a_method_without_a_ranking(hub_graph, hub_rankings):
    with pytest.raises(ValueError, match="No ranking was given for method: pagerank"):
        simulate_stop_removals(hub_graph, hub_rankings, [0.1], ["pagerank"])


def test_rejects_a_ranking_with_missing_stops(hub_graph):
    incomplete = {"degree": make_ranking(["H", "A"], [2, 1])}

    with pytest.raises(ValueError, match="must contain the graph's stop IDs"):
        simulate_stop_removals(hub_graph, incomplete, [0.1], ["degree"])


def test_rejects_zero_trials(hub_graph, hub_rankings):
    with pytest.raises(ValueError, match="At least one trial"):
        simulate_stop_removals(hub_graph, hub_rankings, [0.1], ["random"], trials=0)


def test_summary_gives_mean_and_spread_of_the_trials():
    df_connectivity = pd.DataFrame({
        "method": ["random", "random", "degree"],
        "removal_fraction": [0.5, 0.5, 0.5],
        "stops_removed": [2, 2, 2],
        "trial": [0, 1, 0],
        "seed": [0, 1, None],
        "largest_scc_size": [4, 2, 1],
        "retained_fraction": [0.4, 0.2, 0.1],
    })

    summary = summarize_connectivity(df_connectivity).set_index("method")

    assert summary.loc["random", "trials"] == 2
    assert summary.loc["random", "mean_retained_fraction"] == pytest.approx(0.3)
    assert summary.loc["random", "std_retained_fraction"] == pytest.approx(0.1414214)
    assert summary.loc["random", "min_retained_fraction"] == 0.2
    assert summary.loc["random", "max_retained_fraction"] == 0.4

    # one trial has no spread
    assert summary.loc["degree", "std_retained_fraction"] == 0


def test_script_saves_the_results(tmp_path, hub_graph, hub_rankings):
    graph_dir = tmp_path / "graph"
    rankings_dir = tmp_path / "rankings"
    output_dir = tmp_path / "results"
    graph_dir.mkdir()
    rankings_dir.mkdir()

    nodes = pd.DataFrame({"node_id": list(hub_graph.nodes)})
    nodes["name"] = nodes["node_id"]
    nodes["lat"] = 51.0
    nodes["lon"] = -114.0
    edges = pd.DataFrame(list(hub_graph.edges), columns=["from_stop_id", "to_stop_id"])
    edges["frequency"] = 1
    edges["route_count"] = 1

    nodes.to_csv(graph_dir / "nodes.csv", index=False)
    edges.to_csv(graph_dir / "aggregated_edges.csv", index=False)
    hub_rankings["degree"].to_csv(rankings_dir / "degree.csv", index=False)

    run_connectivity_main([
        "--graph-input-dir", str(graph_dir),
        "--rankings-dir", str(rankings_dir),
        "--output-dir", str(output_dir),
        "--measures", "degree",
        "--removal-percentages", "0", "15",
        "--trials", "3",
    ])

    results = pd.read_csv(output_dir / "connectivity.csv")
    summary = pd.read_csv(output_dir / "connectivity_summary.csv")

    # one degree trial and three random trials, each with two percentages
    assert len(results) == 8
    assert set(summary["method"]) == {"degree", "random"}


def test_appending_stop_names_does_not_change_removal_order(
        hub_graph, hub_rankings
):
    ranking = hub_rankings["degree"].copy()

    # appending descriptive information must not change which score is used
    # sorting by these names would incorrectly put A ("West Station") first
    # sorting by total_degree should still put the highest-scoring stop H first
    ranking["name"] = [
        "Central Hub",  # H
        "West Station",  # A
        "East Station",  # D
        "North Stop",  # B
        "South Stop",  # C
        "Park Stop",  # E
        "River Stop",  # F
    ]
    original = ranking.copy(deep=True)

    result = simulate_stop_removals(
        hub_graph,
        {"degree": ranking},
        [1 / 7],
        ["degree"]
    )

    # removing H splits the network into two three-stop components
    # this confirms that the degree score, not the appended name, was used
    assert result["largest_scc_size"].tolist() == [3]
    # preparing the removal order must not modify the caller's ranking table
    pd.testing.assert_frame_equal(ranking, original)


def test_rejects_duplicate_ranking_ids(hub_graph, hub_rankings):
    ranking = hub_rankings["degree"]
    # duplicate the highest-ranked stop while retaining every original stop
    # a set-based completeness check alone would not detect this
    duplicated = pd.concat(
        [ranking, ranking.iloc[[0]]],
        ignore_index=True
    )

    # removing the first two rows could select H twice, removing only one
    #   unique stop while reporting two removals. Reject the ranking instead
    with pytest.raises(ValueError, match="duplicate stop IDs"):
        simulate_stop_removals(
            hub_graph,
            {"degree": duplicated},
            [2 / 7],
            ["degree"]
        )


@pytest.mark.parametrize(
    "bad_score",
    ["invalid", float("nan"), float("inf"), -float("inf")]
)
def test_rejects_invalid_ranking_scores(
        hub_graph,
        hub_rankings,
        bad_score):
    ranking = hub_rankings["degree"].copy()
    # allow deliberate invalid test values, including text
    # this lets us test our validator rather than pd assignment rules
    ranking["total_degree"] = ranking["total_degree"].astype(object)
    ranking.loc[0, "total_degree"] = bad_score
    # text, missing values, and infinities are invalid centrality scores
    # reject them before they can influence the targeted removal order
    with pytest.raises(ValueError, match="finite numeric scores"):
        simulate_stop_removals(
            hub_graph,
            {"degree": ranking},
            [1 / 7],
            ["degree"]
        )


def test_rejects_missing_score_column(hub_graph, hub_rankings):
    # simulate a ranking file whose score column does not match the expected
    #   schema. The function must not silently choose another available column.
    ranking = hub_rankings["degree"].rename(
        columns={"total_degree": "unexpected"}
    )

    with pytest.raises(ValueError, match="missing columns"):
        simulate_stop_removals(
            hub_graph,
            {"degree": ranking},
            [1 / 7],
            ["degree"]
        )


def test_accepts_explicit_custom_score_column(hub_graph, hub_rankings):
    # a caller may use a different score-column name if it is explicitly mapped
    # renaming the column preserves the scores and therefore the removal order
    ranking = hub_rankings["degree"].rename(
        columns={"total_degree": "custom_score"}
    )

    result = simulate_stop_removals(
        hub_graph,
        {"custom": ranking},
        [1 / 7],
        ["custom"],
        score_columns={"custom": "custom_score"}
    )
    # the supplied mapping should still select H, leaving a largest SCC of 3
    assert result["largest_scc_size"].tolist() == [3]
