"""
Evaluates approximate betweenness using different sample sizes.

Compares approximate rankings against exact betweenness
using ranking agreement, runtime, and memory usage.
"""

def evaluate_approximation(graph, df_exact, sample_sizes, k=100, seeds=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        df_exact: DataFrame containing exact betweenness scores.
        sample_sizes: List of source-node sample sizes to test.
        k: Number of top-ranked stops used for ranking comparisons.
        seeds: Random seeds used for reproducible approximate calculations.

    Returns:
        df_approximation: DataFrame containing sample sizes, ranking accuracy, runtime, and memory usage.
    """