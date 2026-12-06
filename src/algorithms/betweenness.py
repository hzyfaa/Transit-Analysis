"""
Calculates exact and approximate betweenness centrality.

Uses shortest paths to measure how frequently stops
act as intermediaries between other stops.

Shortest paths are defined by the fewest connections, as stated in the
project proposal. If a weight is given, the shortest paths use that distance
instead. Scheduled frequencies are not used.
"""

import networkx as nx
import pandas as pd


def _check_weight(graph, weight):
    # NetworkX treats a missing weight as 1, so check every edge has one
    if weight is None:
        return

    if any(weight not in data for _, _, data in graph.edges(data=True)):
        raise ValueError(f"Every connection needs a '{weight}' value to use it as a distance.")

def calculate_betweenness(graph, weight=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        weight: Optional edge attribute with the distances, such as distance_km.

    Returns:
        df_betweenness: DataFrame containing stop IDs and exact betweenness scores.
    """
    _check_weight(graph, weight)

    # weight=None counts every connection as one step
    scores = nx.betweenness_centrality(graph, normalized=True, weight=weight)

    df_betweenness = pd.DataFrame({
        "stop_id": list(scores.keys()),
        "betweenness": list(scores.values()),
    })

    # Highest scores first, with stop_id breaking ties so results are repeatable
    return df_betweenness.sort_values(
        ["betweenness", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)


def calculate_approx_betweenness(graph, sample_size, seed=None, weight=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        sample_size: Number of source nodes sampled for approximate betweenness.
        seed: Random seed used to make node sampling reproducible.
        weight: Optional edge attribute with the distances, such as distance_km.

    Returns:
        df_approx_betweenness: DataFrame containing stop IDs and approximate betweenness scores.
    """
    _check_weight(graph, weight)

    # The sample cannot be larger than the number of stops in the graph
    sample_size = min(sample_size, graph.number_of_nodes())

    # k is the number of randomly chosen source stops used for the estimate
    scores = nx.betweenness_centrality(
        graph, k=sample_size, normalized=True, weight=weight, seed=seed
    )

    df_approx_betweenness = pd.DataFrame({
        "stop_id": list(scores.keys()),
        "approx_betweenness": list(scores.values()),
    })

    return df_approx_betweenness.sort_values(
        ["approx_betweenness", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)

