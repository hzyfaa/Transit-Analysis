"""Make the figures from saved graph inputs and experiment results."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from graph.build_graph import build_transit_graph
from visualization.approximation import plot_approximation
from visualization.connectivity import plot_connectivity
from visualization.maps import plot_removal_maps, plot_stop_maps
from visualization.rankings import plot_ranking_comparison, plot_top_stops
from visualization.scalability import plot_scalability


def read_results(results_dir, file_name):
    # some experiments may not have been run yet, so a missing file is skipped
    path = results_dir / file_name

    if not path.exists():
        print(f"Skipping, {path} was not found")
        return None

    return pd.read_csv(path, keep_default_na=False, na_values=[""])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Plot rankings, maps and experiment results from saved files."
    )
    parser.add_argument("--graph-input-dir", type=Path, required=True)
    parser.add_argument("--results-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--measures",
        nargs="+",
        default=["degree", "weighted_degree", "betweenness", "pagerank"],
        help="Rankings to plot. Each needs a <name>.csv file in the results folder."
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=20,
        help="Number of top stops to show in the bar charts and circle on the maps (default: 20)."
    )
    parser.add_argument(
        "--removal-percent",
        type=float,
        default=5,
        help="Percentage of stops removed in the removal maps (default: 5)."
    )
    args = parser.parse_args(argv)

    nodes = pd.read_csv(
        args.graph_input_dir / "nodes.csv",
        dtype={"node_id": "string"},
        keep_default_na=False,
        na_values=[""]
    )
    edges = pd.read_csv(
        args.graph_input_dir / "aggregated_edges.csv",
        dtype={
            "from_stop_id": "string",
            "to_stop_id": "string",
        },
        keep_default_na=False,
        na_values=[""]
    )

    rankings = {}

    for measure in args.measures:
        rankings[measure] = pd.read_csv(
            args.results_dir / f"{measure}.csv",
            dtype={"stop_id": "string"},
            keep_default_na=False,
            na_values=[""]
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)

    plot_top_stops(rankings, nodes, top_k=args.top_k, output_path=args.output_dir / "top_stops.png")
    plot_stop_maps(rankings, nodes, top_k=args.top_k, output_path=args.output_dir / "stop_maps.png")

    graph = build_transit_graph(nodes, edges)
    plot_removal_maps(
        graph,
        rankings,
        nodes,
        measures=args.measures,
        fraction=args.removal_percent / 100,
        output_path=args.output_dir / "removal_maps.png"
    )

    df_comparisons = read_results(args.results_dir, "ranking_comparisons.csv")
    if df_comparisons is not None:
        plot_ranking_comparison(df_comparisons, output_path=args.output_dir / "ranking_comparison.png")

    df_approximation = read_results(args.results_dir, "approximation.csv")
    if df_approximation is not None:
        plot_approximation(df_approximation, output_path=args.output_dir / "approximation.png")

    df_connectivity = read_results(args.results_dir, "connectivity.csv")
    if df_connectivity is not None:
        plot_connectivity(df_connectivity, output_path=args.output_dir / "connectivity.png")

    for name in ["trips", "routes"]:
        df_benchmark = read_results(args.results_dir, f"scalability_{name}.csv")
        if df_benchmark is not None:
            plot_scalability(
                df_benchmark,
                output_path=args.output_dir / f"scalability_{name}.png",
                title=f"Scalability, sampling {name}"
            )

    plt.close("all")
    print(f"Saved figures to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
