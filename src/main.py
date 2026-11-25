"""
Coordinates the project pipeline and experiments.

Loads processed datasets, builds the graph, runs algorithms,
executes experiments, and saves the resulting outputs.
"""

from pathlib import Path

from data_processing.load_gtfs import DATA_DIR, load_gtfs_file
from data_processing.service_calendar import (
    get_active_service_ids,
    filter_active_trips,
    get_service_date_range,
)
from data_processing.build_connections import (
    build_nodes,
    build_trip_connections,
    aggregate_connections,
)
from graph.build_graph import build_transit_graph


def run_data_pipeline(data_dir, service_date):
    """
    Build graph input tables for one date from a validated GTFS dataset.

    Returns:
        nodes: Stops visited by active trips.
        trip_connections: Individual scheduled directed traversals.
        aggregated_edges: Directed edges with frequency and route_count.
    """
    data_dir = Path(data_dir)

    calendar = (
        load_gtfs_file("calendar.txt", data_dir=data_dir)
        if (data_dir / "calendar.txt").is_file()
        else None
    )
    exceptions = (
        load_gtfs_file("calendar_dates.txt", data_dir=data_dir)
        if (data_dir / "calendar_dates.txt").is_file()
        else None
    )

    active_ids = get_active_service_ids(
        calendar, exceptions, service_date
    )

    trips = load_gtfs_file("trips.txt", data_dir=data_dir)
    active_trips = filter_active_trips(trips, active_ids)

    if active_trips.empty:
        first_date, last_date = get_service_date_range(calendar, exceptions)
        raise ValueError(
            f"No active trips found on {service_date}. "
            f"This dataset has service from {first_date} to {last_date}."
        )
    
    stop_times = load_gtfs_file("stop_times.txt", data_dir=data_dir)
    active_stop_times = stop_times.loc[
        stop_times["trip_id"].isin(active_trips["trip_id"])
    ]

    stops = load_gtfs_file("stops.txt", data_dir=data_dir)
    active_stops = stops.loc[
        stops["stop_id"].isin(active_stop_times["stop_id"])
    ]

    nodes = build_nodes(
        active_stops,
        ["stop_id", "stop_name", "stop_lat", "stop_lon"],
    )
    trip_connections = build_trip_connections(
        active_stop_times, active_trips
    )
    aggregated_edges = aggregate_connections(trip_connections)

    return nodes, trip_connections, aggregated_edges


def run_graph_analysis(df_nodes, df_aggregated_edges):
    """
    Inputs:
        df_nodes: DataFrame containing processed stop information.
        df_aggregated_edges: DataFrame containing aggregated directed connections.

    Returns:
        graph: NetworkX directed transit graph.
        rankings: Dictionary containing the degree, betweenness, and PageRank results.
    """
    graph = build_transit_graph(df_nodes, df_aggregated_edges)

    # The centrality algorithms are not implemented yet, so there are no rankings
    rankings = {}

    return graph, rankings


def run_experiments(graph, rankings):
    """
    Inputs:
        graph: NetworkX directed transit graph.
        rankings: Dictionary containing the centrality rankings.

    Returns:
        experiment_results: Dictionary containing connectivity, approximation,
        and benchmarking results.
    """


def main():
    """
    Runs the complete transit network processing, analysis, experiments, and
    visualization pipeline.

    Currently, it runs data preparation, optionally saves graph input
    tables, and builds the directed graph.
    """
    import argparse
    import sys
    from datetime import date

    parser = argparse.ArgumentParser(
        description="Build graph inputs from a validated GTFS dataset."
    )
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Optional output base folder. A service-date subfolder is added.",
    )
    cli_args = ["--date", input("Enter service date (YYYY-MM-DD): ")] if "ipykernel" in sys.modules else None
    args = parser.parse_args(cli_args)

    service_date = args.date.isoformat()
    nodes, connections, edges = run_data_pipeline(
        args.data_dir, service_date
    )

    print(f"Dataset: {args.data_dir.resolve()}")
    print(f"Service date: {service_date}")
    print(f"Nodes: {len(nodes):,}")
    print(f"Scheduled traversals: {len(connections):,}")
    print(f"Unique directed connections: {len(edges):,}")
    print(f"Total edge frequency: {int(edges['frequency'].sum()):,}")

    if args.output_dir is not None:
        output_dir = args.output_dir / service_date
        output_dir.mkdir(parents=True, exist_ok=True)

        nodes.to_csv(output_dir / "nodes.csv", index=False)
        connections.to_csv(
            output_dir / "trip_connections.csv", index=False
        )
        edges.to_csv(output_dir / "aggregated_edges.csv", index=False)

        print(f"Saved outputs to: {output_dir.resolve()}")

    graph, rankings = run_graph_analysis(nodes, edges)

    print(f"Graph nodes: {graph.number_of_nodes():,}")
    print(f"Graph edges: {graph.number_of_edges():,}")

if __name__ == "__main__":
    main()