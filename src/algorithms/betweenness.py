"""
Calculates exact and approximate betweenness centrality.

Uses shortest paths to measure how frequently stops
act as intermediaries between other stops.

********************************************************************************************************
******* MUST DETERMINE WHETHER TO USE ACTUAL DISTANCES OR FEWEST CONNECTIONS FOR SHORTEST PATHS ********
********************************************************************************************************

"""

def calculate_betweenness(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        df_betweenness: DataFrame containing stop IDs and exact betweenness scores.
    """


def calculate_approx_betweenness(graph, sample_size, seed=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        sample_size: Number of source nodes sampled for approximate betweenness.
        seed: Random seed used to make node sampling reproducible.

    Returns:
        df_approx_betweenness: DataFrame containing stop IDs and approximate betweenness scores.
    """
