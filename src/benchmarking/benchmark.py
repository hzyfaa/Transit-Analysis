
"""
Measures execution time and memory usage of project functions.

Supports repeated runs and records performance measurements
alongside the input workload and graph size.
"""

import time
import tracemalloc

import pandas as pd


def measure_performance(func, *args, runs=1, **kwargs):
    """
    Measure runtime and peak memory usage of a function.

    Returns:
        result: Result from the last run.
        performance: Dictionary containing timing and memory metrics.
    """
    if not isinstance(runs, int) or runs < 1:
        raise ValueError("runs must be a positive integer.")

    execution_times = []
    peak_memory_values = []
    result = None

    for _ in range(runs):
        tracemalloc.start()
        start_time = time.perf_counter()

        try:
            result = func(*args, **kwargs)
            elapsed = time.perf_counter() - start_time

            _, peak_memory = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        execution_times.append(elapsed)
        peak_memory_values.append(peak_memory / (1024 * 1024))

    performance = {
        "runtime_seconds": sum(execution_times) / runs,
        "runtime_min_seconds": min(execution_times),
        "runtime_max_seconds": max(execution_times),
        "peak_memory_mb": max(peak_memory_values),
        "average_peak_memory_mb": sum(peak_memory_values) / runs,
        "runs": runs,
    }

    return result, performance


def benchmark_pipeline(stages, dataset_name, workload_size, runs=1):
    """
    Benchmark multiple pipeline stages.

    stages format:
        {
            "stage_name": (function, args, kwargs),
            "another_stage": function,
        }

    Returns:
        DataFrame containing benchmark results.
    """
    if not isinstance(stages, dict) or not stages:
        raise ValueError("stages must be a non-empty dictionary.")

    results = []

    for stage_name, stage in stages.items():
        if isinstance(stage, tuple):
            if len(stage) != 3:
                raise ValueError(
                    "Stage tuples must contain (function, args, kwargs)."
                )

            func, args, kwargs = stage
        else:
            func = stage
            args = ()
            kwargs = {}

        if not callable(func):
            raise TypeError(f"Stage '{stage_name}' must be callable.")

        if not isinstance(args, tuple):
            raise TypeError(f"Arguments for '{stage_name}' must be a tuple.")

        if not isinstance(kwargs, dict):
            raise TypeError(f"Keyword arguments for '{stage_name}' must be a dictionary.")

        _, performance = measure_performance(
            func,
            *args,
            runs=runs,
            **kwargs,
        )

        results.append(
            {
                "dataset": dataset_name,
                "workload_size": workload_size,
                "stage": stage_name,
                **performance,
            }
        )

    return pd.DataFrame(results)
