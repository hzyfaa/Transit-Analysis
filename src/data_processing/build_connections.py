"""
Converts ordered trip stop sequences into directed connections.

Generates individual trip connections and aggregates
repeated connections into scheduled frequencies.
"""

import numpy as np
import pandas as pd

# average radius of the Earth in kilometres
EARTH_RADIUS_KM = 6371.0088

def build_nodes (df_stops, cols):
    """
    Convert stops DataFrame to nodes DataFrame.

    Parameters:
    - df_stops: DataFrame containing stop information.

    Returns:
    - DataFrame with columns: node_id, lat, lon.
    """

    df_nodes = df_stops[cols].copy()
    df_nodes.rename(columns={cols[0]: 'node_id', cols[1]: 'name', cols[2]: 'lat', cols[3]: 'lon'}, inplace=True)

    return df_nodes

def build_trip_connections(df_stop_times, df_active_trips):
    """Build consecutive stop traversals for validated, active trips."""

    selected = df_stop_times.loc[
        df_stop_times["trip_id"].isin(df_active_trips["trip_id"]),
        ["trip_id", "stop_id", "stop_sequence"],
    ].copy()

    ordered = selected.merge(
        df_active_trips[["trip_id", "route_id"]],
        on="trip_id",
        how="inner",
        validate="many_to_one",
    )

    ordered["stop_sequence"] = pd.to_numeric(
        ordered["stop_sequence"], errors="raise"
    )

    ordered = ordered.sort_values(["trip_id", "stop_sequence"])

    # find the next stop within each trip, never across trip boundaries
    ordered["to_stop_id"] = (
        ordered.groupby("trip_id")["stop_id"].shift(-1)
    )

    connections = (
        ordered.dropna(subset=["to_stop_id"])
        .rename(columns={"stop_id": "from_stop_id"})
    )

    return connections[
        ["trip_id", "route_id", "from_stop_id", "to_stop_id"]
    ].reset_index(drop=True)

def aggregate_connections(df_trip_connections):
    """Count scheduled traversals and distinct routes per directed edge."""

    # "size" counts every row, so repeated trips and loops all add to frequency
    # "nunique" counts each route once, however many trips of it use the edge
    return (
        df_trip_connections
        .groupby(["from_stop_id", "to_stop_id"])
        .agg(
            frequency=("trip_id", "size"),
            route_count=("route_id", "nunique"),
        )
        .reset_index()
    )

def add_connection_distances(df_aggregated_edges, df_nodes):
    """
    Add distance_km, the straight-line distance between the two stops of each edge.

    Subtracting latitudes and longitudes directly does not work because a
    degree of longitude is shorter than a degree of latitude. The haversine
    formula gives the distance between two points on the Earth instead.
    """

    coordinates = df_nodes.set_index("node_id")[["lat", "lon"]].astype(float)

    start = coordinates.loc[df_aggregated_edges["from_stop_id"]].to_numpy()
    end = coordinates.loc[df_aggregated_edges["to_stop_id"]].to_numpy()

    lat_1, lon_1 = np.radians(start[:, 0]), np.radians(start[:, 1])
    lat_2, lon_2 = np.radians(end[:, 0]), np.radians(end[:, 1])

    a = (
        np.sin((lat_2 - lat_1) / 2) ** 2
        + np.cos(lat_1) * np.cos(lat_2) * np.sin((lon_2 - lon_1) / 2) ** 2
    )

    df_edges = df_aggregated_edges.copy()
    df_edges["distance_km"] = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))

    return df_edges

def add_route_distances(df_aggregated_edges, df_stop_times, df_active_trips):
    """
    Add route_distance_km, the distance along the route between the two stops of each edge.

    stop_times has a shape_dist_traveled value for each stop, which is how far
    along the trip the stop is. Subtracting it for two stops in a row gives the
    distance between them. The values must be in kilometres, which is checked
    against distance_km. If an edge has no usable value it uses distance_km.
    """

    selected = df_stop_times.loc[
        df_stop_times["trip_id"].isin(df_active_trips["trip_id"]),
        ["trip_id", "stop_id", "stop_sequence", "shape_dist_traveled"],
    ].copy()

    selected["stop_sequence"] = pd.to_numeric(
        selected["stop_sequence"], errors="raise"
    )
    selected["shape_dist_traveled"] = pd.to_numeric(
        selected["shape_dist_traveled"], errors="raise"
    )

    selected = selected.sort_values(["trip_id", "stop_sequence"])

    # next stop in each trip, same idea as build_trip_connections
    by_trip = selected.groupby("trip_id")
    selected["to_stop_id"] = by_trip["stop_id"].shift(-1)
    selected["to_shape_dist"] = by_trip["shape_dist_traveled"].shift(-1)

    pairs = (
        selected.dropna(subset=["to_stop_id"])
        .rename(columns={"stop_id": "from_stop_id"})
    )
    pairs["route_distance_km"] = (
        pairs["to_shape_dist"] - pairs["shape_dist_traveled"]
    )

    # zero or negative distances are bad data so they are treated as missing
    pairs.loc[pairs["route_distance_km"] <= 0, "route_distance_km"] = np.nan

    # many trips share an edge, so take the median of their distances
    edge_distances = (
        pairs
        .groupby(["from_stop_id", "to_stop_id"])["route_distance_km"]
        .median()
        .reset_index()
    )

    df_edges = df_aggregated_edges.merge(
        edge_distances,
        on=["from_stop_id", "to_stop_id"],
        how="left",
        validate="one_to_one",
    )

    # route distances should be close to the straight-line ones
    if "distance_km" in df_edges.columns:
        ratio = (
            (df_edges["route_distance_km"] / df_edges["distance_km"])
            .replace([np.inf, -np.inf], np.nan)
            .median()
        )

        if pd.notna(ratio) and not 0.5 <= ratio <= 2:
            raise ValueError(
                "shape_dist_traveled does not look like kilometres: the typical "
                f"route distance is {ratio:.3g} times the straight-line distance."
            )

        df_edges["route_distance_km"] = df_edges["route_distance_km"].fillna(
            df_edges["distance_km"]
        )

    return df_edges
