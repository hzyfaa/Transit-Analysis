import pandas as pd
import pytest
import math

from main import main, run_data_pipeline, run_graph_analysis


@pytest.fixture
def gtfs_folder(tmp_path):
    """Write a tiny GTFS dataset: 2 weekday trips on R1, 1 on R2, 1 on Saturday."""
    tables = {
        "routes": {"route_id": ["R1", "R2"]},
        "stops": {
            "stop_id": ["A", "B", "C", "Z"],
            "stop_name": ["Alpha", "Beta", "Gamma", "Unused"],
            "stop_lat": [51.0, 51.1, 51.2, 51.3],
            "stop_lon": [-114.0, -114.1, -114.2, -114.3],
        },
        "trips": {
            "route_id": ["R1", "R1", "R2", "R2"],
            "service_id": ["WK", "WK", "WK", "SAT"],
            "trip_id": ["T1", "T2", "T3", "T4"],
        },
        "stop_times": {
            "trip_id": ["T1", "T1", "T2", "T2", "T3", "T3", "T4", "T4"],
            "stop_id": ["A", "B", "A", "B", "A", "C", "Z", "A"],
            "stop_sequence": [1, 2, 1, 2, 1, 2, 1, 2],
        },
        "calendar": {
            "service_id": ["WK", "SAT"],
            "monday": [1, 0],
            "tuesday": [1, 0],
            "wednesday": [1, 0],
            "thursday": [1, 0],
            "friday": [1, 0],
            "saturday": [0, 1],
            "sunday": [0, 0],
            "start_date": [20261101, 20261101],
            "end_date": [20261231, 20261231],
        },
    }

    for name, columns in tables.items():
        pd.DataFrame(columns).to_csv(tmp_path / f"{name}.txt", index=False)

    return tmp_path


def test_pipeline_counts_every_traversal_on_the_selected_date(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    # Stop Z is only visited by the Saturday trip, so it is not a node
    assert sorted(nodes["node_id"]) == ["A", "B", "C"]
    assert len(connections) == 3

    edges = edges.set_index(["from_stop_id", "to_stop_id"])

    assert edges.loc[("A", "B"), "frequency"] == 2
    assert edges.loc[("A", "B"), "route_count"] == 1
    assert edges.loc[("A", "C"), "frequency"] == 1
    assert edges["frequency"].sum() == len(connections)


def test_pipeline_uses_the_saturday_service_on_saturday(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-14")

    assert sorted(nodes["node_id"]) == ["A", "Z"]
    assert len(connections) == 1


def test_pipeline_rejects_a_date_without_service(gtfs_folder):
    with pytest.raises(ValueError, match="No active trips found on 2027-06-01"):
        run_data_pipeline(gtfs_folder, "2027-06-01")


def test_graph_analysis_builds_graph_from_pipeline_tables(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    graph, rankings = run_graph_analysis(nodes, edges)

    assert graph.number_of_nodes() == len(nodes) == 3
    assert graph.number_of_edges() == len(edges) == 2
    assert graph.edges["A", "B"]["frequency"] == 2
    assert graph.edges["A", "B"]["route_count"] == 1

    expected_score_columns = {
        "degree": "total_degree",
        "weighted_degree": "weighted_total_degree",
        "betweenness": "betweenness",
        "pagerank": "pagerank",
    }

    assert set(rankings) == set(expected_score_columns)

    # every measure must return one score per active stop
    for measure, score_column in expected_score_columns.items():
        table = rankings[measure]

        assert table["stop_id"].is_unique
        assert set(table["stop_id"]) == {"A", "B", "C"}
        assert table[score_column].notna().all()
        assert table[score_column].is_monotonic_decreasing

    # the fixture contains A -> B twice and A -> C once
    degree = rankings["degree"].set_index("stop_id")
    assert degree["total_degree"].to_dict() == {
        "A": 2,
        "B": 1,
        "C": 1,
    }

    weighted_degree = rankings["weighted_degree"].set_index("stop_id")
    assert weighted_degree["weighted_total_degree"].to_dict() == {
        "A": 3,
        "B": 2,
        "C": 1,
    }

    # no stop lies between two other stops in this graph
    betweenness = rankings["betweenness"].set_index("stop_id")
    assert betweenness["betweenness"].to_dict() == {
        "A": 0.0,
        "B": 0.0,
        "C": 0.0,
    }

    # unweighted PageRank treats B and C symmetrically,
    # despite their different scheduled frequencies
    pagerank = rankings["pagerank"].set_index("stop_id")["pagerank"]
    assert pagerank.sum() == pytest.approx(1.0)
    assert pagerank["B"] == pytest.approx(pagerank["C"])
    assert pagerank["B"] > pagerank["A"]


def test_main_saves_ranking_comparisons(gtfs_folder, tmp_path, monkeypatch):
    # keep generated files in pytest's temporary directory
    results_dir = tmp_path / "results"

    # simulate a terminal command using the small GTFS fixture
    # select top-2 (this fixture has only three active stops)
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--data-dir", str(gtfs_folder),
            "--date", "2026-11-09",
            "--results-dir", str(results_dir),
            "--top-k", "2",
        ],
    )

    main()

    saved_dir = results_dir / "2026-11-09"
    comparisons = pd.read_csv(saved_dir / "ranking_comparisons.csv")

    expected_pairs = {
        ("degree", "weighted_degree"),
        ("degree", "betweenness"),
        ("degree", "pagerank"),
        ("weighted_degree", "betweenness"),
        ("weighted_degree", "pagerank"),
        ("betweenness", "pagerank"),
    }

    assert len(comparisons) == 6
    assert set(zip(
        comparisons["measure_1"],
        comparisons["measure_2"],
    )) == expected_pairs
    # every comparison must record the full stop count and requested k
    assert comparisons["n_stops"].eq(3).all()
    assert comparisons["k"].eq(2).all()

    indexed = comparisons.set_index(["measure_1", "measure_2"])
    degree_comparison = indexed.loc[("degree", "weighted_degree")]

    # degree scores are [2, 1, 1], weighted degree scores are [3, 2, 1]
    # two pairs agree and one is tied only in degree, giving sqrt(2/3)
    # both top-2 selections contain A and B
    assert degree_comparison["kendall_tau_b"] == pytest.approx(
        math.sqrt(2 / 3)
    )
    assert degree_comparison["top_k_overlap"] == pytest.approx(1.0)

    # constant betweenness scores make correlation undefined
    # confirm that exporting and reading the CSV preserves this as NaN
    involves_betweenness = (
            comparisons["measure_1"].eq("betweenness")
            | comparisons["measure_2"].eq("betweenness")
    )
    assert comparisons.loc[
        involves_betweenness, "kendall_tau_b"
    ].isna().all()
    # adding comparison output must preserve the existing ranking exports
    for measure in ["degree", "weighted_degree", "betweenness", "pagerank"]:
        assert (saved_dir / f"{measure}.csv").is_file()
