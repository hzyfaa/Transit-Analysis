"""
Tests how removing selected stops affects network connectivity.

Compares centrality-based removals against repeated
random removals using the largest strongly connected component.
"""

def calculate_largest_scc(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        largest_scc_size: Number of nodes in the largest strongly connected component.
    """

rankings = {
    "degree": df_degree,
    "betweenness": df_betweenness,
    "pagerank": df_pagerank
}

def simulate_stop_removals(graph, rankings, removal_fractions, methods, trials=1, seed=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        rankings: Dictionary containing stop rankings for each removal method.
        removal_fractions: Percentages of stops to remove during each experiment.
        methods: Removal strategies, such as degree, betweenness, and random.
        trials: Number of random trials to perform for each experiment.
        seed: Random seed used for reproducibility.

    Returns:
        df_connectivity: DataFrame containing removal methods, removal percentages, and largest SCC sizes.
    """