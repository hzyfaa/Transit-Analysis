"""
Defines and runs progressively larger dataset workloads.

Creates subsets of complete trips for scalability testing
across Calgary and OVapi.
"""

import random

import pandas as pd
import networkx as nx

from data_processing.build_connections import (
    build_nodes,
    build_trip_connections,
    aggregate_connections,
)
from graph.build_graph import build_transit_graph
from benchmarking.benchmark import measure_performance


def generate_workloads(df_stop_times, df_trips, trip_fractions, seed=None):
    """
    Generate reproducible subsets of GTFS trips and stop times.

    Returns:
        Dictionary mapping fraction labels to dictionaries containing
        selected trips and stop times.
    """
    required_trips = {"trip_id", "route_id"}
    required_stop_times = {"trip_id", "stop_id", "stop_sequence"}

    if not required_trips.issubset(df_trips.columns):
        raise ValueError(
            f"df_trips must contain columns: {required_trips}"
        )

    if not required_stop_times.issubset(df_stop_times.columns):
        raise ValueError(
            f"df_stop_times must contain columns: {required_stop_times}"
        )

    if not trip_fractions:
        raise ValueError("trip_fractions cannot be empty.")

    for fraction in trip_fractions:
        if not isinstance(fraction, (int, float)) or not 0 < fraction <= 1:
            raise ValueError(
                "Each trip fraction must be greater than 0 and at most 1."
            )

    unique_trips = df_trips["trip_id"].drop_duplicates().tolist()

    if not unique_trips:
        raise ValueError("df_trips contains no trips.")

    rng = random.Random(seed)
    shuffled_trips = unique_trips.copy()
    rng.shuffle(shuffled_trips)

    workloads = {}

    for fraction in sorted(set(trip_fractions)):
        sample_size = max(1, int(len(shuffled_trips) * fraction))
        selected_ids = set(shuffled_trips[:sample_size])

        selected_trips = df_trips[
            df_trips["trip_id"].isin(selected_ids)
        ].copy()

        selected_stop_times = df_stop_times[
            df_stop_times["trip_id"].isin(selected_ids)
        ].copy()

        workloads[fraction] = {
            "trips": selected_trips.reset_index(drop=True),
            "stop_times": selected_stop_times.reset_index(drop=True),
            "trip_count": len(selected_trips),
            "stop_time_count": len(selected_stop_times),
        }

    return workloads


def _build_graph_for_workload(stop_times, trips, df_stops):
    """Build a transit graph from a workload subset."""

    connections = build_trip_connections(stop_times, trips)
    aggregated_edges = aggregate_connections(connections)

    # Restrict nodes to stops used in this workload.
    used_stop_ids = set(stop_times["stop_id"].unique())

    active_stops = df_stops.loc[
        df_stops["stop_id"].isin(used_stop_ids)
    ].copy()

    df_nodes = build_nodes(
        active_stops,
        ["stop_id", "stop_name", "stop_lat", "stop_lon"],
    )

    graph = build_transit_graph(df_nodes, aggregated_edges)

    return graph


def run_scalability_experiments(workloads, df_stops):
    """
    Build graphs for progressively larger workloads and record
    runtime, memory, and graph statistics.

    Returns:
        DataFrame containing scalability experiment results.
    """
    if not workloads:
        raise ValueError("workloads cannot be empty.")

    results = []

    for workload_label, workload in workloads.items():
        required_keys = {"trips", "stop_times"}

        if not required_keys.issubset(workload):
            raise ValueError(
                f"Workload '{workload_label}' must contain trips and stop_times."
            )

        trips = workload["trips"]
        stop_times = workload["stop_times"]

        graph, performance = measure_performance(
            _build_graph_for_workload,
            stop_times,
            trips,
            df_stops,
            runs=1,
        )

        results.append(
            {
                "workload": workload_label,
                "trip_count": workload.get("trip_count", len(trips)),
                "stop_time_count": workload.get(
                    "stop_time_count", len(stop_times)
                ),
                "node_count": graph.number_of_nodes(),
                "edge_count": graph.number_of_edges(),
                "runtime_seconds": performance["runtime_seconds"],
                "runtime_min_seconds": performance["runtime_min_seconds"],
                "runtime_max_seconds": performance["runtime_max_seconds"],
                "peak_memory_mb": performance["peak_memory_mb"],
                "average_peak_memory_mb": performance[
                    "average_peak_memory_mb"
                ],
                "runs": performance["runs"],
                "density": nx.density(graph),
                "connected_components": (
                    nx.number_weakly_connected_components(graph)
                    if graph.number_of_nodes()
                    else 0
                ),
            }
        )

    return pd.DataFrame(results).sort_values(
        "trip_count"
    ).reset_index(drop=True)