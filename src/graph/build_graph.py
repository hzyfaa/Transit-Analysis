"""
Constructs a NetworkX directed graph from processed GTFS data.

Adds stops as nodes and consecutive stop connections
as directed edges with scheduled frequency weights.
"""

def build_transit_graph(df_nodes, df_aggregated_edges):
    """
    Inputs:
        df_nodes: DataFrame containing stop IDs, names, and coordinates.
        df_aggregated_edges: DataFrame containing directed connections and scheduled frequencies.

    Returns:
        graph: NetworkX directed graph containing stops as nodes and connections as weighted edges.
    """