"""
Tests how removing selected stops affects network connectivity.

Compares centrality-based removals against repeated
random removals using the largest strongly connected component.
"""

import networkx as nx
import numpy as np
import pandas as pd


def calculate_largest_scc(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        largest_scc_size: Number of nodes in the largest strongly connected component.
    """
    # in a strongly connected component every stop can reach every other stop
    components = nx.strongly_connected_components(graph)

    return max((len(component) for component in components), default=0)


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

    Notes:
        removal_fractions are between 0 and 1, so 0.05 removes 5% of the stops.
        Ranked methods remove the highest scores first. The score is the last
        column of the ranking table and ties are broken by stop_id.
        Rankings are made on the original graph and are not recalculated.
        Trial number t of the "random" method uses the seed (seed + t).
    """
    n_stops = graph.number_of_nodes()
    original_scc = calculate_largest_scc(graph)

    # check the experiment settings before running anything
    if n_stops == 0:
        raise ValueError("The graph must contain at least one stop.")

    if any(not 0 <= fraction <= 1 for fraction in removal_fractions):
        raise ValueError("Removal fractions must be between 0 and 1.")

    if trials < 1:
        raise ValueError("At least one trial is required.")

    for method in methods:
        if method == "random":
            continue

        if method not in rankings:
            raise ValueError(f"No ranking was given for method: {method}")

        if set(rankings[method]["stop_id"]) != set(graph.nodes):
            raise ValueError(f"Ranking '{method}' must contain the graph's stop IDs.")

    rows = []

    for method in methods:
        # a ranking always gives the same order, so it only needs one trial
        n_trials = trials if method == "random" else 1

        for trial in range(n_trials):
            trial_seed = None

            if method == "random":
                if seed is not None:
                    trial_seed = seed + trial

                removal_order = list(graph.nodes)
                np.random.default_rng(trial_seed).shuffle(removal_order)
            else:
                df_ranking = rankings[method]
                score_column = df_ranking.columns[-1]

                # highest score goes first, the lower stop_id wins a tie
                removal_order = df_ranking.sort_values(
                    [score_column, "stop_id"], ascending=[False, True]
                )["stop_id"].tolist()

            for fraction in removal_fractions:
                stops_removed = int(round(fraction * n_stops))
                removed = removal_order[:stops_removed]

                remaining = graph.subgraph(set(graph.nodes) - set(removed))
                largest_scc = calculate_largest_scc(remaining)

                rows.append({
                    "method": method,
                    "removal_fraction": fraction,
                    "stops_removed": stops_removed,
                    "trial": trial,
                    "seed": trial_seed,
                    "largest_scc_size": largest_scc,
                    "retained_fraction": largest_scc / original_scc,
                })

    return pd.DataFrame(rows)


def summarize_connectivity(df_connectivity):
    """
    Inputs:
        df_connectivity: DataFrame returned by simulate_stop_removals.

    Returns:
        df_summary: DataFrame with one row per method and removal fraction,
        containing the average, spread, minimum, and maximum retained fraction.
    """
    df_summary = (
        df_connectivity
        .groupby(["method", "removal_fraction"], sort=False)
        .agg(
            stops_removed=("stops_removed", "first"),
            trials=("trial", "nunique"),
            mean_retained_fraction=("retained_fraction", "mean"),
            std_retained_fraction=("retained_fraction", "std"),
            min_retained_fraction=("retained_fraction", "min"),
            max_retained_fraction=("retained_fraction", "max"),
        )
        .reset_index()
    )

    # the spread is NaN when there is only one trial
    df_summary["std_retained_fraction"] = df_summary["std_retained_fraction"].fillna(0)

    return df_summary
