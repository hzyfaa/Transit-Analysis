"""
Measures execution time and memory usage of project functions.

Supports repeated runs and records performance measurements
alongside the input workload and graph size.
"""

import gc
import statistics
import threading
import tracemalloc
from time import perf_counter

import pandas as pd
import psutil

BYTES_PER_MB = 1024 * 1024


def _watch_memory(process, readings, stop_event):
    # runs in its own thread and saves the memory use every 0.01 seconds
    while not stop_event.is_set():
        readings.append(process.memory_info().rss)
        stop_event.wait(0.01)


def _run_once(func, args, kwargs):
    process = psutil.Process()

    # clear out old objects so they do not change the memory reading
    gc.collect()

    memory_before = process.memory_info().rss
    readings = [memory_before]
    stop_event = threading.Event()

    watcher = threading.Thread(
        target=_watch_memory, args=(process, readings, stop_event)
    )
    watcher.start()

    start = perf_counter()

    try:
        result = func(*args, **kwargs)
    finally:
        seconds = perf_counter() - start
        stop_event.set()
        watcher.join()

    readings.append(process.memory_info().rss)
    peak_memory = max(readings)

    peak_memory_mb = peak_memory / BYTES_PER_MB
    memory_increase_mb = (peak_memory - memory_before) / BYTES_PER_MB

    return result, seconds, peak_memory_mb, memory_increase_mb


def _trace_memory(func, args, kwargs):
    # tracemalloc slows the code down, so this is a separate run that is not timed
    tracemalloc.start()

    try:
        func(*args, **kwargs)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    return peak / BYTES_PER_MB


def measure_performance(func, *args, runs=1, trace_memory=False, **kwargs):
    """
    Inputs:
        func: Function to benchmark.
        args: Positional arguments passed to the function.
        runs: Number of times to execute the function.
        trace_memory: Run the function once more with tracemalloc to also record traced_peak_mb.
        kwargs: Keyword arguments passed to the function.

    Returns:
        result: Output returned by the benchmarked function.
        performance: Dictionary containing execution time and peak memory usage.

    Notes:
        The function is run several times so it must not change its inputs.
        peak_memory_mb is the highest memory used by the whole Python process.
        memory_increase_mb is the peak minus the memory used before the function
        started, which is closer to what the function itself needed.
        traced_peak_mb is the most memory that Python, pandas and NumPy
        allocated during the function. It is a lot more precise than the
        process memory when the data is already loaded.
    """
    if runs < 1:
        raise ValueError("runs must be at least 1.")

    all_seconds = []
    all_peaks = []
    all_increases = []

    for _ in range(runs):
        result, seconds, peak_memory_mb, memory_increase_mb = _run_once(
            func, args, kwargs
        )

        all_seconds.append(seconds)
        all_peaks.append(peak_memory_mb)
        all_increases.append(memory_increase_mb)

    performance = {
        "runs": runs,
        "median_seconds": statistics.median(all_seconds),
        "min_seconds": min(all_seconds),
        "max_seconds": max(all_seconds),
        "peak_memory_mb": max(all_peaks),
        "memory_increase_mb": max(all_increases),
    }

    if trace_memory:
        performance["traced_peak_mb"] = _trace_memory(func, args, kwargs)

    return result, performance


def benchmark_pipeline(stages, dataset_name, workload_size, runs=1, show_progress=False, trace_memory=False):
    """
    Inputs:
        stages: Dictionary mapping pipeline stage names to functions and their arguments.
        dataset_name: Name of the dataset being benchmarked.
        workload_size: Description or size of the dataset being processed.
        runs: Number of times to benchmark each stage.
        show_progress: Print a line before and after each stage.
        trace_memory: Also record traced_peak_mb for each stage.

    Returns:
        df_benchmark: DataFrame containing execution time and memory usage for each pipeline stage.

    Notes:
        Each stage is written as "stage_name": (function, (arg_1, arg_2)),
        with the arguments in a tuple. Every stage is measured separately.
    """
    rows = []

    for stage_name, (func, args) in stages.items():
        if show_progress:
            print(f"  {stage_name} ({runs} runs)...", end=" ", flush=True)

        _, performance = measure_performance(
            func, *args, runs=runs, trace_memory=trace_memory
        )

        if show_progress:
            print(f"done, median {performance['median_seconds']:.1f} s")

        rows.append({
            "dataset": dataset_name,
            "workload_size": workload_size,
            "stage": stage_name,
            **performance,
        })

    return pd.DataFrame(rows)
