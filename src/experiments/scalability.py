"""
Defines and runs progressively larger dataset workloads.

Creates subsets of complete trips for scalability testing
across Calgary and OVapi.
"""

from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from algorithms.betweenness import calculate_approx_betweenness, calculate_betweenness
from algorithms.degree import calculate_degree, calculate_weighted_degree
from algorithms.pagerank import calculate_pagerank
from benchmarking.benchmark import benchmark_pipeline, measure_performance
from data_processing.build_connections import (
    aggregate_connections,
    build_nodes,
    build_trip_connections,
)
from data_processing.load_gtfs import load_gtfs_file
from data_processing.service_calendar import (
    filter_active_trips,
    get_active_service_ids,
    get_service_date_range,
)
from graph.build_graph import build_transit_graph


def load_active_schedule(data_dir, service_date):
    """
    Inputs:
        data_dir: Directory containing a validated GTFS dataset.
        service_date: Service date in [YYYY-MM-DD] format.

    Returns:
        trips: Trips running on the service date.
        stop_times: Stop times of those trips (trip_id, stop_id and stop_sequence only).
        stops: All stops in the dataset.
    """
    data_dir = Path(data_dir)

    # a feed can have calendar.txt, calendar_dates.txt, or both
    calendar = None
    exceptions = None

    if (data_dir / "calendar.txt").is_file():
        calendar = load_gtfs_file("calendar.txt", data_dir=data_dir)

    if (data_dir / "calendar_dates.txt").is_file():
        exceptions = load_gtfs_file("calendar_dates.txt", data_dir=data_dir)

    active_ids = get_active_service_ids(calendar, exceptions, service_date)
    trips = load_gtfs_file("trips.txt", data_dir=data_dir)
    trips = filter_active_trips(trips, active_ids)

    if trips.empty:
        first_date, last_date = get_service_date_range(calendar, exceptions)
        raise ValueError(
            f"No active trips found on {service_date}. "
            f"This dataset has service from {first_date} to {last_date}."
        )

    stop_times = load_gtfs_file("stop_times.txt", data_dir=data_dir)
    stop_times = stop_times.loc[
        stop_times["trip_id"].isin(trips["trip_id"]),
        ["trip_id", "stop_id", "stop_sequence"],
    ]

    stops = load_gtfs_file("stops.txt", data_dir=data_dir)

    return trips, stop_times, stops


def generate_workloads(df_stop_times, df_trips, trip_fractions, seed=None, select_by="trips"):
    """
    Inputs:
        df_stop_times: DataFrame containing scheduled stop times.
        df_trips: DataFrame containing trip information.
        trip_fractions: Fractions of the dataset to use for each workload.
        seed: Random seed used for reproducible trip selection.

    Returns:
        workloads: Dictionary mapping workload sizes to their selected trip and stop-time DataFrames.

    Notes:
        select_by is "trips" or "routes". Using "trips" keeps a fraction of the
        trips, which adds schedule records but few new stops. Using "routes"
        keeps a fraction of the routes with all of their trips, so the number
        of stops grows too.
        The trips (or routes) are shuffled once, so each workload contains all
        of the smaller ones.
    """
    if select_by not in ("trips", "routes"):
        raise ValueError("select_by must be 'trips' or 'routes'.")

    if not trip_fractions:
        raise ValueError("At least one workload fraction is required.")

    if any(not 0 < fraction <= 1 for fraction in trip_fractions):
        raise ValueError("Workload fractions must be greater than 0 and at most 1.")

    if len(set(trip_fractions)) != len(trip_fractions):
        raise ValueError("Workload fractions must be unique.")

    id_column = "trip_id" if select_by == "trips" else "route_id"

    selection_order = df_trips[id_column].drop_duplicates().tolist()
    np.random.default_rng(seed).shuffle(selection_order)

    workloads = {}

    for fraction in sorted(trip_fractions):
        count = max(1, round(fraction * len(selection_order)))
        selected_ids = selection_order[:count]

        trips = df_trips.loc[df_trips[id_column].isin(selected_ids)]
        stop_times = df_stop_times.loc[df_stop_times["trip_id"].isin(trips["trip_id"])]

        workloads[fraction] = {"trips": trips, "stop_times": stop_times}

    return workloads


def _prepare_graph_inputs(df_stop_times, df_trips, df_stops):
    # same steps as run_data_pipeline in main.py
    active_stops = df_stops.loc[df_stops["stop_id"].isin(df_stop_times["stop_id"])]

    nodes = build_nodes(active_stops, ["stop_id", "stop_name", "stop_lat", "stop_lon"])
    trip_connections = build_trip_connections(df_stop_times, df_trips)
    edges = aggregate_connections(trip_connections)

    return nodes, edges


def run_scalability_experiments(
        workloads,
        df_stops,
        dataset_name="dataset",
        runs=1,
        betweenness_sample_size=100,
        seed=0,
        exact_betweenness_max_nodes=10000,
        max_seconds=None,
        max_memory_mb=None,
        show_progress=False,
        exact_runs=1,
):
    """
    Inputs:
        workloads: Dictionary containing progressively larger GTFS workloads.
        df_stops: DataFrame containing GTFS stop information.

    Returns:
        df_scalability: DataFrame containing workload sizes and corresponding graph statistics.

    Notes:
        Every workload goes through these stages: data_preparation,
        graph_construction, degree, weighted_degree, pagerank,
        approx_betweenness and exact_betweenness. Each stage is repeated "runs" times,
        except exact betweenness, which is repeated exact_runs times because
        it is far slower than the other stages.
        Exact betweenness is skipped when the graph has more than
        exact_betweenness_max_nodes stops, and the row says it was skipped.
        exceeded_limit is True for a stage slower than max_seconds or using
        more peak memory than max_memory_mb.
    """
    tables = []

    for workload_size, workload in workloads.items():
        trips = workload["trips"]
        stop_times = workload["stop_times"]

        # these two stages pass their results on, so they are measured one by one
        if show_progress:
            print(f"  data_preparation ({runs} runs)...", end=" ", flush=True)

        (nodes, edges), preparation = measure_performance(
            _prepare_graph_inputs, stop_times, trips, df_stops, runs=runs, trace_memory=True
        )

        if show_progress:
            print(f"done, median {preparation['median_seconds']:.1f} s")
            print(f"  graph_construction ({runs} runs)...", end=" ", flush=True)

        graph, construction = measure_performance(
            build_transit_graph, nodes, edges, runs=runs, trace_memory=True
        )

        if show_progress:
            print(f"done, median {construction['median_seconds']:.1f} s")

        df_first_stages = pd.DataFrame([
            {"stage": "data_preparation", **preparation},
            {"stage": "graph_construction", **construction},
        ])

        stages = {
            "degree": (calculate_degree, (graph,)),
            "weighted_degree": (calculate_weighted_degree, (graph,)),
            "pagerank": (calculate_pagerank, (graph,)),
            "approx_betweenness": (
                calculate_approx_betweenness,
                (graph, betweenness_sample_size, seed),
            ),
        }

        n_nodes = graph.number_of_nodes()
        run_exact = n_nodes <= exact_betweenness_max_nodes

        df_other_stages = benchmark_pipeline(
            stages, dataset_name, workload_size, runs=runs,
            show_progress=show_progress, trace_memory=True
        )

        if run_exact:
            # exact betweenness is too slow to trace, so it has no traced_peak_mb
            df_exact = benchmark_pipeline(
                {"exact_betweenness": (calculate_betweenness, (graph,))},
                dataset_name, workload_size, runs=exact_runs, show_progress=show_progress
            )
            df_other_stages = pd.concat([df_other_stages, df_exact], ignore_index=True)

        df_workload = pd.concat([df_first_stages, df_other_stages], ignore_index=True)
        df_workload["status"] = "completed"

        if not run_exact:
            # a limit of 0 means exact betweenness was turned off
            if exact_betweenness_max_nodes <= 0:
                reason = "skipped: exact betweenness turned off"
            else:
                reason = f"skipped: more than {exact_betweenness_max_nodes:,} stops"

            df_skipped = pd.DataFrame([{
                "stage": "exact_betweenness",
                "status": reason,
            }])
            df_workload = pd.concat([df_workload, df_skipped], ignore_index=True)

        # details of this workload, so results can be plotted against its size
        df_workload["dataset"] = dataset_name
        df_workload["workload_size"] = workload_size
        df_workload["n_trips"] = len(trips)
        df_workload["n_stop_times"] = len(stop_times)
        df_workload["n_traversals"] = int(edges["frequency"].sum())
        df_workload["n_nodes"] = n_nodes
        df_workload["n_edges"] = graph.number_of_edges()
        df_workload["largest_scc_size"] = max(
            len(component) for component in nx.strongly_connected_components(graph)
        )
        df_workload["betweenness_sample_size"] = min(betweenness_sample_size, n_nodes)
        df_workload["seed"] = seed

        # mark the stages that went over the limits
        df_workload["exceeded_limit"] = False

        if max_seconds is not None:
            df_workload.loc[df_workload["median_seconds"] > max_seconds, "exceeded_limit"] = True

        if max_memory_mb is not None:
            df_workload.loc[df_workload["peak_memory_mb"] > max_memory_mb, "exceeded_limit"] = True

        tables.append(df_workload)

    columns = [
        "dataset",
        "workload_size",
        "n_trips",
        "n_stop_times",
        "n_traversals",
        "n_nodes",
        "n_edges",
        "largest_scc_size",
        "stage",
        "status",
        "betweenness_sample_size",
        "seed",
        "runs",
        "median_seconds",
        "min_seconds",
        "max_seconds",
        "peak_memory_mb",
        "memory_increase_mb",
        "traced_peak_mb",
        "exceeded_limit",
    ]

    return pd.concat(tables, ignore_index=True)[columns]
