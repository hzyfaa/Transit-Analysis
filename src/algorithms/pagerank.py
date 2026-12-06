"""
Calculates PageRank scores for stops in the directed graph.

Uses incoming connections to estimate the structural
importance of each stop.
"""

import networkx as nx
import pandas as pd


def calculate_pagerank(graph, alpha=0.85, max_iter=100, tolerance=1e-6):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        alpha: Probability of following an outgoing connection rather than teleporting.
        max_iter: Maximum number of PageRank iterations.
        tolerance: Convergence threshold for PageRank calculations.

    Returns:
        df_pagerank: DataFrame containing stop IDs and PageRank scores.
    """
    # weight=None ignores frequency, so PageRank uses the unweighted graph
    scores = nx.pagerank(
        graph, alpha=alpha, max_iter=max_iter, tol=tolerance, weight=None
    )

    df_pagerank = pd.DataFrame({
        "stop_id": list(scores.keys()),
        "pagerank": list(scores.values()),
    })

    # Highest scores first, with stop_id breaking ties so results are repeatable
    return df_pagerank.sort_values(
        ["pagerank", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)
