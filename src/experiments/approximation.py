"""
Evaluate sampled betweenness against an exact reference ranking.
"""
from numbers import Integral
from time import perf_counter

import pandas as pd

from algorithms.betweenness import calculate_approx_betweenness
from evaluation.ranking_comparison import compare_rankings


def evaluate_approximation(graph,
                           df_exact,
                           sample_sizes,
                           k=50,
                           seeds=None):
    """
    Compare sampled betweenness with exact scores for the same graph.

    Runs each sample size with every supplied seed. Defaults to seeds:
    {0, 1, 2}. Sample sizes must be distinct integers from:
    [2 -> graph nodes].

    approximation_seconds measures the approximate-betweenness function,
    including its ranking-table construction and sorting. It excludes
    data loading, graph construction, exact scores, and comparisons.

    Note: df_exact must contain normalized, unweighted exact betweenness
    calculated from this graph, using string stop IDs.

    Returns:
        DataFrame with one row per sample-size/seed combination.
        Undefined Kendall correlations remain NaN.
    """
    n_nodes = graph.number_of_nodes()
    sample_sizes = list(sample_sizes)
    seeds = [0, 1, 2] if seeds is None else list(seeds)

    # validate experiment settings before calculations
    if not sample_sizes:
        raise ValueError("At least one sample size is required.")

    if any(
            isinstance(size, bool)
            or not isinstance(size, Integral)
            or not 2 <= size <= n_nodes
            for size in sample_sizes
    ):
        raise ValueError(
            "Sample sizes must be integers between 2 and the node count."
        )

    if len(set(sample_sizes)) != len(sample_sizes):
        raise ValueError("Sample sizes must be unique.")

    if not seeds:
        raise ValueError("At least one seed is required.")

    if any(
            isinstance(seed, bool)
            or not isinstance(seed, Integral)
            or seed < 0
            for seed in seeds
    ):
        raise ValueError("Seeds must be non-negative integers.")

    if len(set(seeds)) != len(seeds):
        raise ValueError("Seeds must be unique.")

    # reuse comparison module to validate the reference scores and k
    # this check is outside the measured approximation time
    compare_rankings(
        df_exact,
        df_exact,
        k=k,
        score_column_1="betweenness",
        score_column_2="betweenness"
    )

    if set(df_exact["stop_id"]) != set(graph.nodes):
        raise ValueError("Exact ranking must contain the graph's stop IDs.")

    rows = []

    for sample_size in sample_sizes:
        for seed in seeds:
            start = perf_counter()
            approximate = calculate_approx_betweenness(
                graph,
                sample_size=int(sample_size),
                seed=int(seed)
            )
            elapsed = perf_counter() - start

            comparison = compare_rankings(
                df_exact,
                approximate,
                k=k,
                score_column_1="betweenness",
                score_column_2="approx_betweenness"
            )

            rows.append({
                "sample_size": int(sample_size),
                "sample_fraction": int(sample_size) / n_nodes,
                "seed": int(seed),
                "n_edges": graph.number_of_edges(),
                "approximation_seconds": elapsed,
                **comparison,
            })

    return pd.DataFrame(rows)
