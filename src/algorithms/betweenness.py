"""
Calculates exact and approximate betweenness centrality.

Uses shortest paths to measure how frequently stops
act as intermediaries between other stops.

Shortest paths are defined by the fewest connections, as stated in the
project proposal. Distances and scheduled frequencies are not used.
"""

import networkx as nx
import pandas as pd

def calculate_betweenness(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        df_betweenness: DataFrame containing stop IDs and exact betweenness scores.
    """
    # weight=None makes every connection count as one step
    scores = nx.betweenness_centrality(graph, normalized=True, weight=None)

    df_betweenness = pd.DataFrame({
        "stop_id": list(scores.keys()),
        "betweenness": list(scores.values()),
    })

    # Highest scores first, with stop_id breaking ties so results are repeatable
    return df_betweenness.sort_values(
        ["betweenness", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)


def calculate_approx_betweenness(graph, sample_size, seed=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        sample_size: Number of source nodes sampled for approximate betweenness.
        seed: Random seed used to make node sampling reproducible.

    Returns:
        df_approx_betweenness: DataFrame containing stop IDs and approximate betweenness scores.
    """
    # The sample cannot be larger than the number of stops in the graph
    sample_size = min(sample_size, graph.number_of_nodes())

    # k is the number of randomly chosen source stops used for the estimate
    scores = nx.betweenness_centrality(
        graph, k=sample_size, normalized=True, weight=None, seed=seed
    )

    df_approx_betweenness = pd.DataFrame({
        "stop_id": list(scores.keys()),
        "approx_betweenness": list(scores.values()),
    })

    return df_approx_betweenness.sort_values(
        ["approx_betweenness", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)

