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
from algorithms.degree import calculate_degree, calculate_weighted_degree
from algorithms.betweenness import calculate_betweenness
from algorithms.pagerank import calculate_pagerank
from evaluation.ranking_comparison import compare_all_rankings

from experiments.connectivity import simulate_stop_removals
from visualization.connectivity import plot_connectivity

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

    rankings = {
        "degree": calculate_degree(graph),
        "weighted_degree": calculate_weighted_degree(graph),
        "betweenness": calculate_betweenness(graph),
        "pagerank": calculate_pagerank(graph),
    }

    return graph, rankings


def run_experiments(graph, rankings):
    """
    Runs the stop-removal connectivity experiment.

    Returns:
        DataFrame containing connectivity results.
    """
    removal_fractions = [
        0.0, 0.05, 0.10, 0.20, 0.30, 0.40,
        0.50, 0.60, 0.70, 0.80, 0.90, 1.0,
    ]

    methods = ["degree", "betweenness", "pagerank", "random"]

    df_connectivity = simulate_stop_removals(
        graph=graph,
        rankings=rankings,
        removal_fractions=removal_fractions,
        methods=methods,
        trials=10,
        seed=42,
    )

    return df_connectivity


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
        help="Optional output base folder. A service-date subfolder is added.",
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

    if args.skip_analysis:
        return

    if not 1 <= args.top_k <= len(nodes):
        parser.error(
            f"--top-k must be between 1 and the number of active stops "
            f"({len(nodes)})."
        )

    print("Building the graph and calculating rankings...")
    print("exact betweenness takes about a minute for Calgary")
    graph, rankings = run_graph_analysis(nodes, edges)

    comparisons = compare_all_rankings(
        rankings,
        score_columns=RANKING_SCORE_COLUMNS,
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

    print("\nRunning connectivity experiment...")
    df_connectivity = run_experiments(graph, rankings)

    print("\nConnectivity experiment summary:")
    print(df_connectivity.head(20).to_string(index=False))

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

        # Save connectivity experiment results
        df_connectivity.to_csv(
            results_dir / "connectivity_results.csv",
            index=False,
        )

        # Save connectivity visualization
        connectivity_plot_path = (
            results_dir / "connectivity_plot.png"
        )

        fig = plot_connectivity(
            df_connectivity,
            output_path=connectivity_plot_path,
        )

        import matplotlib.pyplot as plt
        plt.close(fig)

        print(
            f"Saved connectivity results to: "
            f"{(results_dir / 'connectivity_results.csv').resolve()}"
        )
        print(
            f"Saved connectivity plot to: "
            f"{connectivity_plot_path.resolve()}"
        )

        print(f"Saved rankings and comparisons to: {results_dir.resolve()}")

if __name__ == "__main__":
    main()