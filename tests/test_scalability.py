import pandas as pd
import pytest

from experiments.scalability import (
    generate_workloads,
    load_active_schedule,
    run_scalability_experiments,
)
from run_scalability import main as run_scalability_main


@pytest.fixture
def trips():
    return pd.DataFrame({
        "route_id": ["R1", "R1", "R1", "R2", "R2", "R3"],
        "service_id": ["WK"] * 6,
        "trip_id": ["T1", "T2", "T3", "T4", "T5", "T6"],
    })


@pytest.fixture
def stop_times():
    # T1 and T2 go A-B-C, T3 goes C-B-A, T4 goes A-B-D, T5 goes A-D, T6 goes C-D
    stops_of_trip = {
        "T1": ["A", "B", "C"],
        "T2": ["A", "B", "C"],
        "T3": ["C", "B", "A"],
        "T4": ["A", "B", "D"],
        "T5": ["A", "D"],
        "T6": ["C", "D"],
    }

    rows = []

    for trip_id, stop_ids in stops_of_trip.items():
        for sequence, stop_id in enumerate(stop_ids, start=1):
            rows.append({
                "trip_id": trip_id,
                "stop_id": stop_id,
                "stop_sequence": sequence,
            })

    return pd.DataFrame(rows)


@pytest.fixture
def stops():
    return pd.DataFrame({
        "stop_id": ["A", "B", "C", "D", "UNUSED"],
        "stop_name": ["Alpha", "Beta", "Gamma", "Delta", "Unused"],
        "stop_lat": [51.0, 51.1, 51.2, 51.3, 51.4],
        "stop_lon": [-114.0, -114.1, -114.2, -114.3, -114.4],
    })


def test_workloads_keep_whole_trips(trips, stop_times):
    workloads = generate_workloads(stop_times, trips, [0.5, 1.0], seed=0)

    half = workloads[0.5]
    half_ids = half["trips"]["trip_id"]

    assert list(workloads) == [0.5, 1.0]
    assert len(half["trips"]) == 3
    assert set(half["stop_times"]["trip_id"]) == set(half_ids)
    assert len(workloads[1.0]["stop_times"]) == len(stop_times)


def test_bigger_workloads_contain_the_smaller_ones(trips, stop_times):
    workloads = generate_workloads(stop_times, trips, [1 / 3, 2 / 3, 1.0], seed=4)

    small = set(workloads[1 / 3]["trips"]["trip_id"])
    medium = set(workloads[2 / 3]["trips"]["trip_id"])
    large = set(workloads[1.0]["trips"]["trip_id"])

    assert small < medium < large


def test_same_seed_picks_the_same_trips(trips, stop_times):
    first = generate_workloads(stop_times, trips, [0.5], seed=1)[0.5]["trips"]
    again = generate_workloads(stop_times, trips, [0.5], seed=1)[0.5]["trips"]
    other = generate_workloads(stop_times, trips, [0.5], seed=2)[0.5]["trips"]

    assert first["trip_id"].tolist() == again["trip_id"].tolist()
    assert first["trip_id"].tolist() != other["trip_id"].tolist()


def test_workload_does_not_depend_on_the_other_fractions(trips, stop_times):
    together = generate_workloads(stop_times, trips, [0.5, 1.0], seed=3)
    alone = generate_workloads(stop_times, trips, [0.5], seed=3)

    assert (
        together[0.5]["trips"]["trip_id"].tolist()
        == alone[0.5]["trips"]["trip_id"].tolist()
    )


def test_route_workloads_keep_all_trips_of_a_route(trips, stop_times):
    workloads = generate_workloads(
        stop_times, trips, [1 / 3, 2 / 3], seed=0, select_by="routes"
    )

    for workload in workloads.values():
        selected = workload["trips"]

        for route_id in selected["route_id"].unique():
            route_trips = trips.loc[trips["route_id"] == route_id, "trip_id"]
            assert set(route_trips) <= set(selected["trip_id"])

    assert workloads[1 / 3]["trips"]["route_id"].nunique() == 1
    assert workloads[2 / 3]["trips"]["route_id"].nunique() == 2


@pytest.mark.parametrize("fractions", [[0], [1.5], [-0.2]])
def test_rejects_fractions_outside_zero_to_one(trips, stop_times, fractions):
    with pytest.raises(ValueError, match="greater than 0 and at most 1"):
        generate_workloads(stop_times, trips, fractions)


def test_rejects_repeated_fractions_and_unknown_select_by(trips, stop_times):
    with pytest.raises(ValueError, match="must be unique"):
        generate_workloads(stop_times, trips, [0.5, 0.5])

    with pytest.raises(ValueError, match="select_by must be"):
        generate_workloads(stop_times, trips, [0.5], select_by="stops")


@pytest.fixture
def workload(trips, stop_times):
    # T6 is left out so stop D is used and the unused stop is not
    return {
        1.0: {
            "trips": trips[trips["trip_id"] != "T6"],
            "stop_times": stop_times[stop_times["trip_id"] != "T6"],
        }
    }


def test_results_describe_the_workload(workload, stops):
    result = run_scalability_experiments(
        workload, stops, dataset_name="demo", runs=2, betweenness_sample_size=2
    )

    assert result["stage"].tolist() == [
        "data_preparation",
        "graph_construction",
        "degree",
        "weighted_degree",
        "pagerank",
        "approx_betweenness",
        "exact_betweenness",
    ]

    first = result.iloc[0]

    assert first["dataset"] == "demo"
    assert first["workload_size"] == 1.0
    assert first["n_trips"] == 5
    assert first["n_stop_times"] == 14
    assert first["n_traversals"] == 9
    assert first["n_nodes"] == 4
    assert first["n_edges"] == 6
    assert first["largest_scc_size"] == 3
    assert first["betweenness_sample_size"] == 2
    assert result["status"].eq("completed").all()
    assert result.loc[result["stage"] != "exact_betweenness", "runs"].eq(2).all()
    assert result["peak_memory_mb"].gt(0).all()


def test_exact_betweenness_is_skipped_on_big_graphs(workload, stops):
    result = run_scalability_experiments(
        workload, stops, exact_betweenness_max_nodes=3
    )

    exact = result[result["stage"] == "exact_betweenness"].iloc[0]

    assert exact["status"] == "skipped: more than 3 stops"
    assert pd.isna(exact["median_seconds"])
    assert exact["n_nodes"] == 4
    assert not exact["exceeded_limit"]


def test_a_limit_of_zero_says_exact_betweenness_was_turned_off(workload, stops):
    result = run_scalability_experiments(
        workload, stops, exact_betweenness_max_nodes=0
    )

    exact = result[result["stage"] == "exact_betweenness"].iloc[0]

    assert exact["status"] == "skipped: exact betweenness turned off"


def test_exact_betweenness_can_run_less_often(workload, stops):
    result = run_scalability_experiments(workload, stops, runs=2, exact_runs=1)

    runs = result.set_index("stage")["runs"]

    assert runs["degree"] == 2
    assert runs["exact_betweenness"] == 1


def test_memory_is_traced_except_for_exact_betweenness(workload, stops):
    result = run_scalability_experiments(workload, stops)

    traced = result.set_index("stage")["traced_peak_mb"]

    assert traced.drop("exact_betweenness").notna().all()
    assert pd.isna(traced["exact_betweenness"])


def test_stages_over_the_limits_are_marked(workload, stops):
    too_slow = run_scalability_experiments(workload, stops, max_seconds=-1)
    too_big = run_scalability_experiments(workload, stops, max_memory_mb=1)
    fine = run_scalability_experiments(
        workload, stops, max_seconds=1000, max_memory_mb=100000
    )

    assert too_slow["exceeded_limit"].all()
    assert too_big["exceeded_limit"].all()
    assert not fine["exceeded_limit"].any()


@pytest.fixture
def gtfs_folder(tmp_path, trips, stop_times, stops):
    # T6 runs on saturdays only
    trips = trips.assign(service_id=["WK", "WK", "WK", "WK", "WK", "SAT"])

    calendar = pd.DataFrame({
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
    })

    stop_times.assign(arrival_time="08:00:00").to_csv(tmp_path / "stop_times.txt", index=False)
    trips.to_csv(tmp_path / "trips.txt", index=False)
    stops.to_csv(tmp_path / "stops.txt", index=False)
    calendar.to_csv(tmp_path / "calendar.txt", index=False)

    return tmp_path


def test_loads_the_schedule_of_one_date(gtfs_folder):
    # 2026-11-09 is a monday
    trips, stop_times, stops = load_active_schedule(gtfs_folder, "2026-11-09")

    assert sorted(trips["trip_id"]) == ["T1", "T2", "T3", "T4", "T5"]
    assert sorted(stop_times["trip_id"].unique()) == ["T1", "T2", "T3", "T4", "T5"]
    assert list(stop_times.columns) == ["trip_id", "stop_id", "stop_sequence"]
    assert len(stops) == 5


def test_a_date_without_service_shows_the_date_range(gtfs_folder):
    with pytest.raises(ValueError, match="2026-11-01 to 2026-12-31"):
        load_active_schedule(gtfs_folder, "2027-06-01")


def test_script_saves_the_results(gtfs_folder, tmp_path):
    output_file = tmp_path / "results" / "scalability.csv"

    run_scalability_main([
        "--data-dir", str(gtfs_folder),
        "--date", "2026-11-09",
        "--output-file", str(output_file),
        "--fractions", "0.5", "1.0",
        "--runs", "1",
        "--betweenness-sample-size", "2",
    ])

    results = pd.read_csv(output_file)

    assert set(results["workload_size"]) == {0.5, 1.0}
    assert set(results["dataset"]) == {gtfs_folder.name}
    assert results["stage"].nunique() == 7

    loading = pd.read_csv(tmp_path / "results" / "scalability_loading.csv")
    assert len(loading) == 1
    assert loading.loc[0, "stage"] == "load_gtfs"
    assert loading.loc[0, "n_active_trips"] == 5
    assert loading.loc[0, "input_mb"] > 0
    assert loading.loc[0, "median_seconds"] > 0
