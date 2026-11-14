"""
Calculates degree and weighted degree for each stop.

Measures incoming and outgoing connections, including
scheduled connection frequencies.
"""

def calculate_degree(graph):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.

    Returns:
        df_degree: DataFrame containing stop IDs and in-degree, out-degree, and total-degree scores.
    """


def calculate_weighted_degree(graph):
    """
    Inputs:
        graph: NetworkX directed graph with scheduled frequency stored as edge weights.

    Returns:
        df_weighted_degree: DataFrame containing stop IDs and weighted in-degree, out-degree, and total-degree scores.
    """