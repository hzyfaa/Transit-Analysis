import pandas as pd
from traitlets import Path
from load_gtfs import load_gtfs_file

def stops_to_nodes (df_stops, cols, name):
    """
    Convert stops DataFrame to nodes DataFrame.

    Parameters:
    - df_stops: DataFrame containing stop information.

    Returns:
    - DataFrame with columns: node_id, lat, lon.
    """
    df_nodes = df_stops[cols].copy()
    df_nodes.rename(columns={cols[0]: 'node_id', cols[1]: 'name', cols[2]: 'lat', cols[3]: 'lon'}, inplace=True)

    PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
    
    CSV_DIR = PROJECT_ROOT / "data" / "processed" / f"{name}"

    # Create the output folder if it doesn't exist yet
    CSV_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = CSV_DIR / f"{name}_nodes.csv"
    df_nodes.to_csv(csv_path, index=False)
    print(f"Saved: {csv_path.name}")

def build_connections(df_stops, df_stop_times, df_trips, df_routes):
    """
    Build connections DataFrame from stops, stop_times, trips, and routes DataFrames.

    Parameters:
    - df_stops: DataFrame containing stop information.
    - df_stop_times: DataFrame containing stop times information.
    - df_trips: DataFrame containing trip information.
    - df_routes: DataFrame containing route information.

    Returns:
    - DataFrame with columns: from_node_id, to_node_id, trip_id, route_id, departure_time, arrival_time.
    """
    # Merge stop_times with trips to get route_id
    df_merged = pd.merge(df_stop_times, df_trips[['trip_id', 'route_id']], on='trip_id', how='left')

    # Sort by trip_id and stop_sequence to ensure correct order
    df_merged.sort_values(by=['trip_id', 'stop_sequence'], inplace=True)

    # Create connections by shifting the DataFrame
    df_merged['next_stop_id'] = df_merged.groupby('trip_id')['stop_id'].shift(-1)
    df_merged['next_departure_time'] = df_merged.groupby('trip_id')['departure_time'].shift(-1)
    
    # Filter out rows where next_stop_id is NaN (i.e., last stop of the trip)
    df_connections = df_merged.dropna(subset=['next_stop_id'])

    # Rename columns for clarity
    df_connections.rename(columns={
        'stop_id': 'from_node_id',
        'next_stop_id': 'to_node_id',
        'departure_time': 'departure_time',
        'next_departure_time': 'arrival_time'
    }, inplace=True)

    # Select relevant columns
    df_connections = df_connections[['from_node_id', 'to_node_id', 'trip_id', 'route_id', 'departure_time', 'arrival_time']]

    return df_connections