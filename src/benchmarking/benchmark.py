"""
Measures execution time and memory usage of project functions.

Supports repeated runs and records performance measurements
alongside the input workload and graph size.
"""

def measure_performance(func, *args, runs=1, **kwargs):
    """
    Inputs:
        func: Function to benchmark.
        args: Positional arguments passed to the function.
        runs: Number of times to execute the function.
        kwargs: Keyword arguments passed to the function.

    Returns:
        result: Output returned by the benchmarked function.
        performance: Dictionary containing execution time and peak memory usage.
    """


def benchmark_pipeline(stages, dataset_name, workload_size, runs=1):
    """
    Inputs:
        stages: Dictionary mapping pipeline stage names to functions and their arguments.
        dataset_name: Name of the dataset being benchmarked.
        workload_size: Description or size of the dataset being processed.
        runs: Number of times to benchmark each stage.

    Returns:
        df_benchmark: DataFrame containing execution time and memory usage for each pipeline stage.
    """