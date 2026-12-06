import numpy as np
import pytest

from benchmarking.benchmark import benchmark_pipeline, measure_performance


def add(a, b=0):
    return a + b


def test_returns_the_result_of_the_function():
    result, _performance = measure_performance(add, 2, b=3)

    assert result == 5


def test_performance_has_the_expected_values():
    _, performance = measure_performance(add, 1, runs=3)

    assert performance["runs"] == 3
    assert performance["min_seconds"] <= performance["median_seconds"]
    assert performance["median_seconds"] <= performance["max_seconds"]
    assert performance["peak_memory_mb"] > 0
    assert performance["memory_increase_mb"] >= 0


def test_function_is_run_once_for_each_run():
    calls = []

    def count_call():
        calls.append(1)

    measure_performance(count_call, runs=4)

    assert len(calls) == 4


def test_traced_memory_is_only_recorded_when_asked():
    _, normal = measure_performance(add, 1)
    _, traced = measure_performance(add, 1, trace_memory=True)

    assert "traced_peak_mb" not in normal
    assert traced["traced_peak_mb"] >= 0


def test_traced_memory_sees_a_big_allocation():
    def make_big_array():
        data = np.ones(5_000_000)
        return len(data)

    _, performance = measure_performance(make_big_array, trace_memory=True)

    # 5 million floats need about 40 MB
    assert performance["traced_peak_mb"] > 30


def test_rejects_zero_runs():
    with pytest.raises(ValueError, match="runs must be at least 1"):
        measure_performance(add, 1, runs=0)


def test_pipeline_prints_progress_only_when_asked(capsys):
    stages = {"first": (add, (1, 2))}

    benchmark_pipeline(stages, "demo", 1.0)
    assert capsys.readouterr().out == ""

    benchmark_pipeline(stages, "demo", 1.0, show_progress=True)
    assert "first" in capsys.readouterr().out


def test_pipeline_gives_one_row_per_stage():
    stages = {
        "first": (add, (1, 2)),
        "second": (add, (3,)),
    }

    result = benchmark_pipeline(stages, "demo", 0.5, runs=2)

    assert result["stage"].tolist() == ["first", "second"]
    assert result["dataset"].eq("demo").all()
    assert result["workload_size"].eq(0.5).all()
    assert result["runs"].eq(2).all()
