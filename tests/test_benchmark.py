import pytest

from benchmarking.benchmark import benchmark_pipeline, measure_performance


def add(a, b=0):
    return a + b


def test_returns_the_result_of_the_function():
    result, performance = measure_performance(add, 2, b=3)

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


def test_a_big_allocation_shows_in_the_memory_increase():
    def make_big_list():
        data = [0] * 20_000_000
        return len(data)

    _, performance = measure_performance(make_big_list)

    # the list needs about 160 MB
    assert performance["memory_increase_mb"] > 50


def test_rejects_zero_runs():
    with pytest.raises(ValueError, match="runs must be at least 1"):
        measure_performance(add, 1, runs=0)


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
