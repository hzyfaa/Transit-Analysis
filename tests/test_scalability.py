import pandas as pd
import pytest

from benchmarking.benchmark import measure_performance, benchmark_pipeline
from experiments.scalability import generate_workloads


def sample_data():
    trips = pd.DataFrame({
        "trip_id": ["T1", "T2", "T3", "T4"],
        "route_id": ["R1", "R1", "R2", "R2"],
    })

    stop_times = pd.DataFrame({
        "trip_id": ["T1", "T1", "T2", "T2", "T3", "T3", "T4", "T4"],
        "stop_id": ["S1", "S2", "S2", "S3", "S1", "S3", "S3", "S4"],
        "stop_sequence": [1, 2, 1, 2, 1, 2, 1, 2],
    })

    return trips, stop_times


def test_measure_performance():
    result, performance = measure_performance(sum, [1, 2, 3], runs=2)

    assert result == 6
    assert performance["runtime_seconds"] >= 0
    assert performance["peak_memory_mb"] >= 0
    assert performance["runs"] == 2


def test_measure_performance_invalid_runs():
    with pytest.raises(ValueError):
        measure_performance(sum, [1, 2], runs=0)


def test_benchmark_pipeline():
    stages = {
        "sum": (sum, ([1, 2, 3],), {}),
        "len": (len, ([1, 2, 3],), {}),
    }

    result = benchmark_pipeline(stages, "test", 3, runs=1)

    assert len(result) == 2
    assert "runtime_seconds" in result.columns
    assert "peak_memory_mb" in result.columns
    assert result["stage"].tolist() == ["sum", "len"]


def test_generate_workloads():
    trips, stop_times = sample_data()

    workloads = generate_workloads(
        stop_times,
        trips,
        [0.5, 1.0],
        seed=42,
    )

    assert 0.5 in workloads
    assert 1.0 in workloads
    assert workloads[1.0]["trip_count"] == 4
    assert workloads[1.0]["stop_time_count"] == 8


def test_generate_workloads_reproducibility():
    trips, stop_times = sample_data()

    first = generate_workloads(stop_times, trips, [0.5], seed=42)
    second = generate_workloads(stop_times, trips, [0.5], seed=42)

    assert first[0.5]["trips"]["trip_id"].tolist() == (
        second[0.5]["trips"]["trip_id"].tolist()
    )


def test_generate_workloads_invalid_fraction():
    trips, stop_times = sample_data()

    with pytest.raises(ValueError):
        generate_workloads(stop_times, trips, [0], seed=42)