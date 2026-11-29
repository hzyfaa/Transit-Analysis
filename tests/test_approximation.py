import networkx as nx
import pandas as pd
import pytest

from algorithms.betweenness import calculate_betweenness
from experiments.approximation import evaluate_approximation
from run_approximation import main as run_approximation_main


@pytest.fixture
def graph():
    # a directed path has nonconstant betweenness scores
    return nx.DiGraph([
        ("A", "B"),
        ("B", "C"),
        ("C", "D"),
        ("D", "E"),
        ("E", "F"),
    ])


def test_evaluates_every_sample_size_and_seed(graph):
    exact = calculate_betweenness(graph)

    result = evaluate_approximation(
        graph,
        exact,
        sample_sizes=[3, 6],
        k=2,
        seeds=[0, 1]
    )

    # two sample sizes and two seeds must produce four distinct runs
    assert len(result) == 4
    assert set(zip(result["sample_size"], result["seed"])) == {
        (3, 0), (3, 1), (6, 0), (6, 1),
    }
    assert result["n_stops"].eq(6).all()
    assert result["n_edges"].eq(5).all()
    assert result["k"].eq(2).all()
    assert result["approximation_seconds"].ge(0).all()

    # sampling every source should recover the exact ranking
    full_sample = result.loc[result["sample_size"].eq(6)]
    assert full_sample["sample_fraction"].eq(1.0).all()
    assert full_sample["kendall_tau_b"].to_numpy() == pytest.approx(
        [1.0, 1.0]
    )
    assert full_sample["top_k_overlap"].eq(1.0).all()


def test_fixed_seed_reproduces_comparison_results(graph):
    exact = calculate_betweenness(graph)

    first = evaluate_approximation(
        graph, exact, sample_sizes=[3], k=2, seeds=[42]
    )
    second = evaluate_approximation(
        graph, exact, sample_sizes=[3], k=2, seeds=[42]
    )

    # timings vary between runs, sampled results should not
    pd.testing.assert_frame_equal(
        first.drop(columns=["approximation_seconds"]),
        second.drop(columns=["approximation_seconds"]),
    )


@pytest.mark.parametrize("sample_sizes", [[], [0], [1], [7], [2, 2], [2.5]])
def test_rejects_invalid_sample_sizes(graph, sample_sizes):
    exact = calculate_betweenness(graph)
    with pytest.raises(ValueError, match="[Ss]ample"):
        evaluate_approximation(
            graph, exact, sample_sizes=sample_sizes, k=2, seeds=[0]
        )


def test_rejects_reference_from_different_stops(graph):
    exact = calculate_betweenness(graph)
    exact.loc[exact["stop_id"].eq("A"), "stop_id"] = "OTHER"
    with pytest.raises(ValueError, match="graph's stop IDs"):
        evaluate_approximation(
            graph, exact, sample_sizes=[3], k=2, seeds=[0]
        )


def test_runner_loads_saved_inputs_and_exports_results(graph, tmp_path):
    # save a small graph using the same schemas as the real pipeline
    input_dir = tmp_path / "graph_inputs"
    input_dir.mkdir()

    nodes = pd.DataFrame({
        "node_id": list(graph.nodes),
        "name": list(graph.nodes),
        "lat": [51.0] * graph.number_of_nodes(),
        "lon": [-114.0] * graph.number_of_nodes(),
    })
    edges = pd.DataFrame(
        list(graph.edges),
        columns=["from_stop_id", "to_stop_id"],
    )
    edges["frequency"] = 1
    edges["route_count"] = 1

    nodes.to_csv(input_dir / "nodes.csv", index=False)
    edges.to_csv(input_dir / "aggregated_edges.csv", index=False)

    exact_path = tmp_path / "betweenness.csv"
    calculate_betweenness(graph).to_csv(exact_path, index=False)

    output_path = tmp_path / "results" / "approximation.csv"

    # sampling all six sources should reproduce the exact ranking
    run_approximation_main([
        "--graph-input-dir", str(input_dir),
        "--exact-ranking", str(exact_path),
        "--output-file", str(output_path),
        "--sample-sizes", "6",
        "--seeds", "42",
        "--top-k", "2",
    ])

    # check the exported file, including the experiment parameters
    result = pd.read_csv(output_path)

    assert len(result) == 1
    assert result.loc[0, "sample_size"] == 6
    assert result.loc[0, "seed"] == 42
    assert result.loc[0, "n_stops"] == 6
    assert result.loc[0, "n_edges"] == 5
    assert result.loc[0, "k"] == 2
    assert result.loc[0, "kendall_tau_b"] == pytest.approx(1.0)
    assert result.loc[0, "top_k_overlap"] == pytest.approx(1.0)
    assert result.loc[0, "approximation_seconds"] >= 0