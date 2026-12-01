"""
Defines and runs progressively larger dataset workloads.

Creates subsets of complete trips for scalability testing
across Calgary and OVapi.
"""

def generate_workloads(df_stop_times, df_trips, trip_fractions, seed=None):
    """
    Inputs:
        df_stop_times: DataFrame containing scheduled stop times.
        df_trips: DataFrame containing trip information.
        trip_fractions: Fractions of the dataset to use for each workload.
        seed: Random seed used for reproducible trip selection.

    Returns:
        workloads: Dictionary mapping workload sizes to their selected trip and stop-time DataFrames.
    """


def run_scalability_experiments(workloads, df_stops):
    """
    Inputs:
        workloads: Dictionary containing progressively larger GTFS workloads.
        df_stops: DataFrame containing GTFS stop information.

    Returns:
        df_scalability: DataFrame containing workload sizes and corresponding graph statistics.
    """