"""
Calculates degree and weighted degree for each stop.

Measures incoming and outgoing connections, including
scheduled connection frequencies.
"""

import pandas as pd


def calculate_degree(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        df_degree: DataFrame containing stop IDs and in-degree, out-degree, and total-degree scores.
    """
    in_degree = dict(graph.in_degree())
    out_degree = dict(graph.out_degree())

    df_degree = pd.DataFrame({"stop_id": list(graph.nodes)})
    df_degree["in_degree"] = df_degree["stop_id"].map(in_degree)
    df_degree["out_degree"] = df_degree["stop_id"].map(out_degree)
    df_degree["total_degree"] = df_degree["in_degree"] + df_degree["out_degree"]

    # Highest scores first, with stop_id breaking ties so results are repeatable
    return df_degree.sort_values(
        ["total_degree", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)


def calculate_weighted_degree(graph):
    """
    Inputs:
        graph: NetworkX directed graph with scheduled frequency stored as edge weights.

    Returns:
        df_weighted_degree: DataFrame containing stop IDs and weighted in-degree, out-degree, and total-degree scores.
    """
    # The edge attribute "frequency" holds the scheduled traversal count
    in_degree = dict(graph.in_degree(weight="frequency"))
    out_degree = dict(graph.out_degree(weight="frequency"))

    df_weighted_degree = pd.DataFrame({"stop_id": list(graph.nodes)})
    df_weighted_degree["weighted_in_degree"] = df_weighted_degree["stop_id"].map(in_degree)
    df_weighted_degree["weighted_out_degree"] = df_weighted_degree["stop_id"].map(out_degree)
    df_weighted_degree["weighted_total_degree"] = (
        df_weighted_degree["weighted_in_degree"]
        + df_weighted_degree["weighted_out_degree"]
    )

    return df_weighted_degree.sort_values(
        ["weighted_total_degree", "stop_id"], ascending=[False, True]
    ).reset_index(drop=True)
