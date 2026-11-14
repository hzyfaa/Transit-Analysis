"""
Calculates PageRank scores for stops in the directed graph.

Uses incoming connections to estimate the structural
importance of each stop.
"""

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