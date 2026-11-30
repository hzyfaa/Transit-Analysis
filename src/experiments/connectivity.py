"""
Tests how removing selected stops affects network connectivity.

Compares centrality-based removals against repeated
random removals using the largest strongly connected component.
"""

import random

import networkx as nx
import pandas as pd


def calculate_largest_scc(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        largest_scc_size: Number of nodes in the largest strongly connected component.
    """
    if graph.number_of_nodes() == 0:
        return 0

    largest_scc = max(nx.strongly_connected_components(graph), key=len)
    return len(largest_scc)


def simulate_stop_removals(
    graph,
    rankings,
    removal_fractions,
    methods,
    trials=1,
    seed=None,
):
    """
    Simulates stop removals and measures the largest SCC.

    Inputs:
        graph: NetworkX directed graph representing the transit network.
        rankings: Dictionary of ranking DataFrames, keyed by method.
        removal_fractions: Fractions of nodes to remove (0.0 to 1.0).
        methods: Removal strategies, such as degree, betweenness,
                 pagerank, and random.
        trials: Number of random trials for random removal.
        seed: Random seed for reproducibility.

    Returns:
        DataFrame containing removal methods, percentages,
        removed node counts, largest SCC sizes, and SCC proportions.
    """

    ranking_columns = {
        "degree": "total_degree",
        "weighted_degree": "weighted_total_degree",
        "betweenness": "betweenness",
        "pagerank": "pagerank",
    }

    original_node_count = graph.number_of_nodes()

    if original_node_count == 0:
        return pd.DataFrame(
            columns=[
                "method",
                "removal_fraction",
                "removed_nodes",
                "largest_scc_size",
                "largest_scc_fraction",
                "trial",
            ]
        )

    if trials < 1:
        raise ValueError("trials must be at least 1.")

    fractions = sorted(set(removal_fractions))

    for fraction in fractions:
        if not 0 <= fraction <= 1:
            raise ValueError("Removal fractions must be between 0 and 1.")

    results = []
    rng = random.Random(seed)
    graph_nodes = list(graph.nodes())

    for method in methods:

        if method != "random" and method not in ranking_columns:
            raise ValueError(f"Unsupported removal method: {method}")

        if method != "random":
            if method not in rankings:
                raise ValueError(
                    f"Ranking DataFrame missing for method: {method}"
                )

            df_ranking = rankings[method]

            if "stop_id" not in df_ranking.columns:
                raise ValueError(
                    f"'stop_id' column missing from {method} ranking."
                )

            score_column = ranking_columns[method]

            if score_column not in df_ranking.columns:
                raise ValueError(
                    f"'{score_column}' column missing from {method} ranking."
                )

            ranked_nodes = df_ranking["stop_id"].tolist()

            # Only retain nodes that exist in the graph
            ranked_nodes = [
                node for node in ranked_nodes if node in graph
            ]

        number_of_trials = trials if method == "random" else 1

        for trial in range(number_of_trials):

            if method == "random":
                removal_order = graph_nodes.copy()
                rng.shuffle(removal_order)
            else:
                removal_order = ranked_nodes

            for fraction in fractions:

                number_to_remove = int(
                    original_node_count * fraction
                )

                removed_nodes = removal_order[:number_to_remove]

                remaining_graph = graph.copy()
                remaining_graph.remove_nodes_from(removed_nodes)

                largest_scc_size = calculate_largest_scc(
                    remaining_graph
                )

                results.append(
                    {
                        "method": method,
                        "removal_fraction": fraction,
                        "removed_nodes": number_to_remove,
                        "largest_scc_size": largest_scc_size,
                        "largest_scc_fraction": (
                            largest_scc_size / original_node_count
                        ),
                        "trial": trial + 1,
                    }
                )

    df_connectivity = pd.DataFrame(results)

    return df_connectivity