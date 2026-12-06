"""
Constructs a NetworkX directed graph from processed GTFS data.

Adds stops as nodes and consecutive stop connections as directed
edges with scheduled frequency and route-count attributes.
"""

import networkx as nx
import pandas as pd

from data_processing.validate_gtfs import (
    validate_required_columns,
    validate_unique_keys,
)


def _validate_positive_integer(value, column_name):
    """Convert a value to an integer after validating it."""

    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        raise ValueError(
        f"{column_name} must contain positive integers."
        )

    if (
        not numeric_value.is_integer()
        or numeric_value <= 0
        ):
        raise ValueError(
        f"{column_name} must contain positive integers."
        )

    return int(numeric_value)

def build_transit_graph(df_nodes, df_aggregated_edges):
    """
    Construct a directed transit graph from processed GTFS DataFrames.

    Inputs:
    df_nodes: DataFrame containing node_id, name, lat, and lon.
    df_aggregated_edges: DataFrame containing from_stop_id,
    to_stop_id, frequency, and route_count.

    Returns:
    graph: NetworkX DiGraph containing:
    - Nodes identified by GTFS stop IDs.
    - Node attributes: name, lat, and lon.
    - Directed edges with frequency and route_count attributes.

    Raises:
    ValueError: If required columns, identifiers, coordinates,
    edge references, or edge attributes are invalid.
    """

    validate_required_columns(
        df_nodes,
        "df_nodes",
        ["node_id", "name", "lat", "lon"],
    )

    validate_required_columns(
        df_aggregated_edges,
        "df_aggregated_edges",
        [
        "from_stop_id",
        "to_stop_id",
        "frequency",
        "route_count",
        ],
    )

    # Work on copies so the input DataFrames are not modified.
    nodes = df_nodes.copy()
    edges = df_aggregated_edges.copy()

    # Node IDs must be present and unique, using the validation functions.
    validate_unique_keys(nodes, "df_nodes", ["node_id"])

    nodes["node_id"] = nodes["node_id"].astype(str)

    # Aggregated input should contain one row per directed connection.
    validate_unique_keys(
        edges, "df_aggregated_edges", ["from_stop_id", "to_stop_id"]
    )

    edges["from_stop_id"] = edges["from_stop_id"].astype(str)
    edges["to_stop_id"] = edges["to_stop_id"].astype(str)

    # Every edge endpoint must correspond to an existing node.
    node_ids = set(nodes["node_id"])

    edge_endpoints = (
    set(edges["from_stop_id"])
    | set(edges["to_stop_id"])
    )

    missing_nodes = edge_endpoints - node_ids

    if missing_nodes:
        raise ValueError(
            "Edges reference stop IDs that do not exist in df_nodes: "
            f"{sorted(missing_nodes)[:10]}"
        )

    # Create the directed graph.
    graph = nx.DiGraph()

    # Add all stops, including any that have no connections.
    for row in nodes.itertuples(index=False):
        lat = pd.to_numeric(row.lat, errors="coerce")
        lon = pd.to_numeric(row.lon, errors="coerce")

        if pd.notna(row.lat) and pd.isna(lat):
            raise ValueError(f"Invalid latitude for stop {row.node_id}.")

        if pd.notna(row.lon) and pd.isna(lon):
            raise ValueError(f"Invalid longitude for stop {row.node_id}.")

        if pd.notna(lat) and not -90 <= lat <= 90:
            raise ValueError(f"Latitude out of range for stop {row.node_id}.")

        if pd.notna(lon) and not -180 <= lon <= 180:
            raise ValueError(f"Longitude out of range for stop {row.node_id}.")

        graph.add_node(
            row.node_id,
            name=None if pd.isna(row.name) else row.name,
            lat=None if pd.isna(lat) else float(lat),
            lon=None if pd.isna(lon) else float(lon),
        )

    # the distance columns are optional
    distance_columns = [
        column
        for column in ["distance_km", "route_distance_km"]
        if column in edges.columns
    ]

    # Add directed connections and their scheduled attributes.
    for row in edges.itertuples(index=False):
        frequency = _validate_positive_integer(
            row.frequency,
            "frequency",
        )

        route_count = _validate_positive_integer(
            row.route_count,
            "route_count",
        )

        # skip any distance that is missing
        distances = {
            column: float(getattr(row, column))
            for column in distance_columns
            if pd.notna(getattr(row, column))
        }

        graph.add_edge(
            row.from_stop_id,
            row.to_stop_id,
            frequency=frequency,
            route_count=route_count,
            **distances,
        )

    return graph