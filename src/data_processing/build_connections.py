"""
Converts ordered trip stop sequences into directed connections.

Generates individual trip connections and aggregates
repeated connections into scheduled frequencies.
"""

import pandas as pd
from pathlib import Path
from load_gtfs import load_gtfs_file

def build_nodes (df_stops, cols):
    """
    Convert stops DataFrame to nodes DataFrame.

    Parameters:
    - df_stops: DataFrame containing stop information.

    Returns:
    - DataFrame with columns: node_id, lat, lon.
    """
    df_stops = df_stops[cols].copy()
    df_stops.rename(columns={cols[0]: 'stop_id', cols[1]: 'name', cols[2]: 'lat', cols[3]: 'lon'}, inplace=True)

    return df_stops

def build_connections(df_stop_times, df_trips):
    """
    Build connections DataFrame from stop_times, trips, and routes DataFrames.

    Parameters:
    - df_stop_times: DataFrame containing stop times information.
    - df_trips: DataFrame containing trip information.

    Returns:
    - DataFrame with columns: trip_id, route_id, from_node_id, to_node_id
    - DataFrame with columns: from_stop_id, to_stop_id, route_count
    - DataFrame with columns: route_id, direction_id, trip_id, stop_sequence
    """
    # Merge stop_times with trips to get route_id
    df_merged = pd.merge(df_stop_times, df_trips, on='trip_id', how='inner')

    # Sort by trip_id and stop_sequence to ensure correct order
    df_merged.sort_values(by=['trip_id', 'stop_sequence'], inplace=True)

    # Group stops into ordered sequences for each trip
    df_sequenced = (
        df_merged
        .groupby(
            ["route_id", "direction_id", "trip_id"],
            dropna=False
        )["stop_id"]
        .agg(tuple)
        .reset_index(name="stop_sequence")
    )

    df_unique_sequences = df_sequenced.drop_duplicates(
        subset=["route_id", "direction_id", "stop_sequence"]
    )

    # Generate consecutive stop connections
    connections = []

    for row in df_unique_sequences.itertuples(index=False):
        sequence = row.stop_sequence

        for from_stop, to_stop in zip(sequence, sequence[1:]):
            connections.append({
                "route_id": row.route_id,
                "direction_id": row.direction_id,
                "from_stop_id": from_stop,
                "to_stop_id": to_stop
            })

    df_connections = pd.DataFrame(connections)

    # Count each route only once per directed connection
    df_route_connections = df_connections.drop_duplicates(
        subset=["route_id", "from_stop_id", "to_stop_id"]
    )

    # Aggregate connections across routes
    df_aggregated = (
        df_route_connections
        .groupby(["from_stop_id", "to_stop_id"])
        .agg(route_count=("route_id", "nunique"))
        .reset_index()
    )

    return df_route_connections, df_aggregated, df_unique_sequences

if __name__ == "__main__":
    # Load GTFS 
    df_stop = load_gtfs_file("stops.txt")
    df_stop_times = load_gtfs_file("stop_times.txt")
    df_trips = load_gtfs_file("trips.txt")

    # Build nodes
    df_stops = build_nodes(df_stop, ["stop_id", "stop_name", "stop_lat", "stop_lon"])

    # Build connections
    df_route_connections, df_aggregated, df_unique_sequences = build_connections(df_stop_times, df_trips)

    # Save the resulting DataFrames to CSV files
    PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
    
    CSV_DIR = PROJECT_ROOT / "data" / "processed" / "ct_gtfs"

    # Create the output folder if it doesn't exist yet
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    df_stops.to_csv(CSV_DIR / "nodes.csv", index=False)

    df_route_connections.to_csv(CSV_DIR / "route_connections.csv", index=False)
    df_aggregated.to_csv(CSV_DIR / "aggregated_edges.csv", index=False)
    df_unique_sequences.to_csv(CSV_DIR / "unique_sequences.csv", index=False)
    
