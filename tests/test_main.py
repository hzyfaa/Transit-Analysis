import math

import pandas as pd
import pytest

from main import main, run_data_pipeline, run_graph_analysis


@pytest.fixture(autouse=True)
def run_in_temp_folder(tmp_path, monkeypatch):
    # main.py can write to data/processed, so keep that inside pytest's temporary folder
    monkeypatch.chdir(tmp_path)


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
    nodes, connections, _edges = run_data_pipeline(gtfs_folder, "2026-11-14")

    assert sorted(nodes["node_id"]) == ["A", "Z"]
    assert len(connections) == 1


def test_pipeline_rejects_a_date_without_service(gtfs_folder):
    with pytest.raises(ValueError, match="No active trips found on 2027-06-01"):
        run_data_pipeline(gtfs_folder, "2027-06-01")


def test_graph_analysis_builds_graph_from_pipeline_tables(gtfs_folder):
    nodes, _connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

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


def test_main_saves_graph_tables_next_to_the_results(gtfs_folder, tmp_path, monkeypatch):
    # only --results-dir is given, the experiment scripts still need these tables
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--data-dir", str(gtfs_folder),
            "--date", "2026-11-09",
            "--results-dir", str(tmp_path / "outputs" / "results" / "calgary"),
            "--top-k", "2",
        ],
    )

    main()

    processed_dir = tmp_path / "data" / "processed" / "calgary" / "2026-11-09"

    assert (processed_dir / "nodes.csv").is_file()
    assert (processed_dir / "aggregated_edges.csv").is_file()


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


@pytest.fixture
def calendar_dates_only_folder(tmp_path):
    """Write a tiny GTFS dataset with calendar_dates.txt only (the OVapi arrangement)."""
    tables = {
        "routes": {"route_id": ["R1"]},
        "stops": {
            "stop_id": ["A", "B", "C"],
            "stop_name": ["Alpha", "Beta", "Gamma"],
            "stop_lat": [52.0, 52.1, 52.2],
            "stop_lon": [4.0, 4.1, 4.2],
        },
        "trips": {
            "route_id": ["R1", "R1"],
            "service_id": ["DAY1", "DAY2"],
            "trip_id": ["T1", "T2"],
        },
        "stop_times": {
            "trip_id": ["T1", "T1", "T1", "T2", "T2"],
            "stop_id": ["A", "B", "C", "A", "B"],
            "stop_sequence": [1, 2, 3, 1, 2],
        },
        "calendar_dates": {
            "service_id": ["DAY1", "DAY2"],
            "date": [20261116, 20261117],
            "exception_type": [1, 1],
        },
    }

    for name, columns in tables.items():
        pd.DataFrame(columns).to_csv(tmp_path / f"{name}.txt", index=False)

    return tmp_path


def test_pipeline_supports_calendar_dates_without_calendar(calendar_dates_only_folder):
    nodes, connections, _edges = run_data_pipeline(
        calendar_dates_only_folder, "2026-11-16"
    )

    # only DAY1 runs on 2026-11-16, so only trip T1 contributes
    assert sorted(nodes["node_id"]) == ["A", "B", "C"]
    assert len(connections) == 2


def test_date_without_service_reports_the_range_for_calendar_dates_only(calendar_dates_only_folder):
    with pytest.raises(ValueError, match="2026-11-16 to 2026-11-17"):
        run_data_pipeline(calendar_dates_only_folder, "2026-11-20")


def test_graph_analysis_can_use_sampled_betweenness(gtfs_folder):
    nodes, _connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    _graph, rankings = run_graph_analysis(
        nodes, edges, betweenness_sample_size=2, betweenness_seed=1
    )

    # sampled scores are stored under their own name, never as "betweenness"
    assert set(rankings) == {
        "degree", "weighted_degree", "approx_betweenness", "pagerank"
    }
    assert list(rankings["approx_betweenness"].columns) == [
        "stop_id", "approx_betweenness"
    ]
    assert set(rankings["approx_betweenness"]["stop_id"]) == {"A", "B", "C"}


def test_main_saves_sampled_betweenness_under_its_own_name(gtfs_folder, tmp_path, monkeypatch):
    results_dir = tmp_path / "results"

    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--data-dir", str(gtfs_folder),
            "--date", "2026-11-09",
            "--results-dir", str(results_dir),
            "--top-k", "2",
            "--betweenness-sample-size", "2",
        ],
    )

    main()

    saved_dir = results_dir / "2026-11-09"
    comparisons = pd.read_csv(saved_dir / "ranking_comparisons.csv")

    assert (saved_dir / "approx_betweenness.csv").is_file()
    assert not (saved_dir / "betweenness.csv").exists()
    assert len(comparisons) == 6
    assert "approx_betweenness" in set(comparisons["measure_1"]) | set(comparisons["measure_2"])
    assert "betweenness" not in set(comparisons["measure_1"]) | set(comparisons["measure_2"])


def test_main_rejects_a_sample_size_below_one(gtfs_folder, monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--data-dir", str(gtfs_folder),
            "--date", "2026-11-09",
            "--top-k", "2",
            "--betweenness-sample-size", "0",
        ],
    )

    with pytest.raises(SystemExit):
        main()


@pytest.fixture
def distance_folder(tmp_path):
    """Write a tiny GTFS dataset whose stop times include shape_dist_traveled."""
    tables = {
        "routes": {"route_id": ["R1"]},
        "stops": {
            "stop_id": ["A", "B", "C"],
            "stop_name": ["Alpha", "Beta", "Gamma"],
            "stop_lat": [51.000, 51.009, 51.027],
            "stop_lon": [-114.0, -114.0, -114.0],
        },
        "trips": {
            "route_id": ["R1"],
            "service_id": ["WK"],
            "trip_id": ["T1"],
        },
        "stop_times": {
            "trip_id": ["T1", "T1", "T1"],
            "stop_id": ["A", "B", "C"],
            "stop_sequence": [1, 2, 3],
            "shape_dist_traveled": [0.0, 1.0, 3.0],
        },
        "calendar": {
            "service_id": ["WK"],
            "monday": [1],
            "tuesday": [1],
            "wednesday": [1],
            "thursday": [1],
            "friday": [1],
            "saturday": [0],
            "sunday": [0],
            "start_date": [20261101],
            "end_date": [20261231],
        },
    }

    for name, columns in tables.items():
        pd.DataFrame(columns).to_csv(tmp_path / f"{name}.txt", index=False)

    return tmp_path


def test_pipeline_adds_straight_line_and_route_distances(distance_folder):
    _nodes, _connections, edges = run_data_pipeline(distance_folder, "2026-11-09")

    assert list(edges.columns) == [
        "from_stop_id",
        "to_stop_id",
        "frequency",
        "route_count",
        "distance_km",
        "route_distance_km",
    ]
    assert edges["distance_km"].tolist() == pytest.approx([1.0008, 2.0016], rel=1e-3)
    assert edges["route_distance_km"].tolist() == pytest.approx([1.0, 2.0])


def test_pipeline_has_only_straight_line_distances_without_shape_distances(gtfs_folder):
    _nodes, _connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    assert "distance_km" in edges.columns
    assert "route_distance_km" not in edges.columns


def test_pipeline_skips_route_distances_in_the_wrong_units(distance_folder, capsys):
    stop_times = pd.read_csv(distance_folder / "stop_times.txt")
    stop_times["shape_dist_traveled"] *= 1000
    stop_times.to_csv(distance_folder / "stop_times.txt", index=False)

    _nodes, _connections, edges = run_data_pipeline(distance_folder, "2026-11-09")

    assert "route_distance_km" not in edges.columns
    assert "Route distances skipped" in capsys.readouterr().out


@pytest.mark.parametrize(
    "distance_weight, expected_measure",
    [
        ("distance_km", "distance_betweenness"),
        ("route_distance_km", "route_distance_betweenness"),
    ],
)
def test_graph_analysis_can_add_distance_betweenness(
        distance_folder, distance_weight, expected_measure):
    nodes, _connections, edges = run_data_pipeline(distance_folder, "2026-11-09")

    graph, rankings = run_graph_analysis(
        nodes, edges, distance_weight=distance_weight
    )

    # the fewest-connections betweenness is kept next to the distance-based one
    assert {"betweenness", expected_measure} <= set(rankings)
    assert list(rankings[expected_measure].columns) == ["stop_id", expected_measure]
    # B is the only stop between A and C
    assert rankings[expected_measure]["stop_id"].tolist()[0] == "B"
    assert graph.edges["A", "B"][distance_weight] > 0


def test_sampled_distance_betweenness_uses_its_own_name(distance_folder):
    nodes, _connections, edges = run_data_pipeline(distance_folder, "2026-11-09")

    _graph, rankings = run_graph_analysis(
        nodes,
        edges,
        betweenness_sample_size=3,
        distance_weight="route_distance_km",
    )

    assert {"approx_betweenness", "approx_route_distance_betweenness"} <= set(rankings)
    assert "route_distance_betweenness" not in rankings


def test_main_saves_distance_betweenness_and_compares_it(distance_folder, tmp_path, monkeypatch):
    results_dir = tmp_path / "results"

    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--data-dir", str(distance_folder),
            "--date", "2026-11-09",
            "--results-dir", str(results_dir),
            "--top-k", "2",
            "--distance-weight", "distance_km",
        ],
    )

    main()

    saved_dir = results_dir / "2026-11-09"
    comparisons = pd.read_csv(saved_dir / "ranking_comparisons.csv")

    assert (saved_dir / "distance_betweenness.csv").is_file()
    assert (saved_dir / "betweenness.csv").is_file()
    # five measures give ten distinct pairs
    assert len(comparisons) == 10
    assert "distance_betweenness" in set(comparisons["measure_1"]) | set(comparisons["measure_2"])
