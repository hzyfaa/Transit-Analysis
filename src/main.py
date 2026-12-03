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
    add_connection_distances,
    add_route_distances,
)
from graph.build_graph import build_transit_graph
from algorithms.degree import calculate_degree, calculate_weighted_degree
from algorithms.betweenness import calculate_betweenness, calculate_approx_betweenness
from algorithms.pagerank import calculate_pagerank
from evaluation.ranking_comparison import compare_all_rankings

RANKING_SCORE_COLUMNS = {
    "degree": "total_degree",
    "weighted_degree": "weighted_total_degree",
    "betweenness": "betweenness",
    "pagerank": "pagerank",
}


def run_data_pipeline(data_dir, service_date):
    """
    Build graph input tables for one date from a validated GTFS dataset.

    Returns:
        nodes: Stops visited by active trips.
        trip_connections: Individual scheduled directed traversals.
        aggregated_edges: Directed edges with frequency, route_count, and distances.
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
    aggregated_edges = add_connection_distances(aggregated_edges, nodes)

    # route distances need the shape_dist_traveled column, which is optional in GTFS
    if "shape_dist_traveled" in active_stop_times.columns:
        try:
            aggregated_edges = add_route_distances(
                aggregated_edges, active_stop_times, active_trips
            )
        except ValueError as error:
            print(f"Route distances skipped: {error}")

    return nodes, trip_connections, aggregated_edges


def run_graph_analysis(df_nodes, df_aggregated_edges, betweenness_sample_size=None, betweenness_seed=0, distance_weight=None):
    """
    Inputs:
        df_nodes: DataFrame containing processed stop information.
        df_aggregated_edges: DataFrame containing aggregated directed connections.

    Returns:
        graph: NetworkX directed transit graph.
        rankings: Dictionary containing the degree, betweenness, and PageRank results.

    Notes:
        Exact betweenness is calculated unless betweenness_sample_size is given.
        Then sampled betweenness is used instead, saved as "approx_betweenness"
        so it is not confused with the exact scores.

        If distance_weight is given (distance_km or route_distance_km), betweenness
        is also calculated with shortest paths measured in kilometres. It is saved as
        "distance_betweenness" or "route_distance_betweenness", with "approx_" in
        front when sampled.
    """
    graph = build_transit_graph(df_nodes, df_aggregated_edges)

    rankings = {
        "degree": calculate_degree(graph),
        "weighted_degree": calculate_weighted_degree(graph),
    }

    if betweenness_sample_size is None:
        rankings["betweenness"] = calculate_betweenness(graph)
    else:
        rankings["approx_betweenness"] = calculate_approx_betweenness(
            graph, betweenness_sample_size, betweenness_seed
        )

    rankings["pagerank"] = calculate_pagerank(graph)

    if distance_weight is not None:
        # distance_km becomes "distance" and route_distance_km becomes "route_distance"
        label = distance_weight.removesuffix("_km")

        if betweenness_sample_size is None:
            measure, column = f"{label}_betweenness", "betweenness"
            df_distance = calculate_betweenness(graph, distance_weight)
        else:
            measure, column = f"approx_{label}_betweenness", "approx_betweenness"
            df_distance = calculate_approx_betweenness(
                graph, betweenness_sample_size, betweenness_seed, distance_weight
            )

        # saved under its own name so it is not confused with the normal betweenness
        rankings[measure] = df_distance.rename(columns={column: measure})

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
    tables, builds the directed graph, and calculates the stop rankings.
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
        help="Output base folder. A service-date subfolder is added. "
             "If only --results-dir is given, this is data/processed/<name of the results folder>.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Optional folder for saving the rankings. A service-date subfolder is added.",
    )
    parser.add_argument(
        "--skip-analysis",
        action="store_true",
        help="Only prepare the graph input tables (for very large datasets).",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=50,
        help="Number of top-ranked stops to compare (default: 50).",
    )

    parser.add_argument(
        "--betweenness-sample-size",
        type=int,
        help="Use sampled betweenness from this many source stops instead of exact "
             "betweenness (for very large datasets).",
    )
    parser.add_argument(
        "--betweenness-seed",
        type=int,
        default=0,
        help="Random seed for sampled betweenness (default: 0).",
    )

    parser.add_argument(
        "--distance-weight",
        choices=["distance_km", "route_distance_km"],
        help="Also calculate betweenness with shortest paths measured in kilometres, "
             "using straight-line (distance_km) or along-route (route_distance_km) distances.",
    )

    cli_args = ["--date", input("Enter service date (YYYY-MM-DD): ")] if "ipykernel" in sys.modules else None
    args = parser.parse_args(cli_args)

    # the experiment scripts read the graph tables, so save them whenever results are saved
    if args.output_dir is None and args.results_dir is not None:
        args.output_dir = Path("data/processed") / args.results_dir.name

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

    if args.skip_analysis:
        return

    if not 1 <= args.top_k <= len(nodes):
        parser.error(
            f"--top-k must be between 1 and the number of active stops "
            f"({len(nodes)})."
        )

    if args.betweenness_sample_size is not None and args.betweenness_sample_size < 1:
        parser.error("--betweenness-sample-size must be at least 1.")

    print("Building the graph and calculating rankings...")

    if args.betweenness_sample_size is None:
        print("exact betweenness takes about a minute for Calgary")
    else:
        print(
            f"Using sampled betweenness from {args.betweenness_sample_size} source stops "
            f"(seed {args.betweenness_seed})"
        )

    graph, rankings = run_graph_analysis(
        nodes,
        edges,
        args.betweenness_sample_size,
        args.betweenness_seed,
        args.distance_weight,
    )

    # the sampled scores use the name approx_betweenness
    score_columns = dict(RANKING_SCORE_COLUMNS)

    if args.betweenness_sample_size is not None:
        del score_columns["betweenness"]
        score_columns["approx_betweenness"] = "approx_betweenness"

    # the distance rankings use their own name as the score column
    for measure in rankings:
        score_columns.setdefault(measure, measure)

    comparisons = compare_all_rankings(
        rankings,
        score_columns=score_columns,
        k=args.top_k,
    )

    print(f"Graph nodes: {graph.number_of_nodes():,}")
    print(f"Graph edges: {graph.number_of_edges():,}")

    # Look up each stop's name from its ID so the results are readable
    names = nodes.set_index("node_id")["name"]

    # The last column of each ranking table holds the score used for ranking
    for measure, df_ranking in rankings.items():
        print(f"\nTop 5 stops by {measure}:")

        for row in df_ranking.head(5).itertuples(index=False):
            print(f"  {row.stop_id} ({names[row.stop_id]}): {row[-1]:.4g}")

    print(f"\nRanking comparisons (top {args.top_k} stops):")
    print(comparisons.to_string(index=False))

    if args.results_dir is not None:
        results_dir = args.results_dir / service_date
        results_dir.mkdir(parents=True, exist_ok=True)

        for measure, df_ranking in rankings.items():
            ranking_table = df_ranking.copy()
            ranking_table.insert(
                1, "name", ranking_table["stop_id"].map(names)
            )
            ranking_table.to_csv(results_dir / f"{measure}.csv", index=False)

        comparisons.to_csv(
            results_dir / "ranking_comparisons.csv",
            index=False,
            na_rep="NaN",
        )

        print(f"Saved rankings and comparisons to: {results_dir.resolve()}")

if __name__ == "__main__":
    main()