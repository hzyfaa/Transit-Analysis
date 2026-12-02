"""Run connectivity experiments using saved graph inputs and rankings."""

import argparse
from pathlib import Path

import pandas as pd

from experiments.connectivity import (
    calculate_largest_scc,
    simulate_stop_removals,
    summarize_connectivity,
)
from graph.build_graph import build_transit_graph


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compare targeted and random stop removals using saved rankings."
    )
    parser.add_argument("--graph-input-dir", type=Path, required=True)
    parser.add_argument("--rankings-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--measures",
        nargs="+",
        default=["degree", "weighted_degree", "betweenness", "pagerank"],
        help="Rankings to remove stops by. Each needs a <name>.csv file."
    )
    parser.add_argument(
        "--removal-percentages",
        type=float,
        nargs="+",
        default=[0, 1, 2, 5, 10, 20],
        help="Percentages of stops to remove (default: 0 1 2 5 10 20)."
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=20,
        help="Number of random removal trials (default: 20)."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Seed of the first random trial, the next trials add 1 each (default: 0)."
    )
    args = parser.parse_args(argv)

    # preserve identifiers as text, including leading zeros and literal NA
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
            args.rankings_dir / f"{measure}.csv",
            dtype={"stop_id": "string"},
            keep_default_na=False,
            na_values=[""]
        )

    # other rankings, such as approx_betweenness, use their own name as the score column
    score_columns = {
        "degree": "total_degree",
        "weighted_degree": "weighted_total_degree",
    }

    for measure in args.measures:
        score_columns.setdefault(measure, measure)

    graph = build_transit_graph(nodes, edges)

    print(
        f"Graph: {graph.number_of_nodes():,} stops, "
        f"{graph.number_of_edges():,} directed connections"
    )
    print(f"Largest SCC before removals: {calculate_largest_scc(graph):,} stops")
    print(f"Removal methods: {args.measures} and random")
    print(f"Random trials: {args.trials}")

    # the command line takes percentages but the experiment uses fractions
    removal_fractions = [percent / 100 for percent in args.removal_percentages]

    df_connectivity = simulate_stop_removals(
        graph,
        rankings,
        removal_fractions=removal_fractions,
        methods=args.measures + ["random"],
        trials=args.trials,
        seed=args.seed,
        score_columns=score_columns
    )
    df_summary = summarize_connectivity(df_connectivity)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    df_connectivity.to_csv(args.output_dir / "connectivity.csv", index=False, na_rep="NaN")
    df_summary.to_csv(args.output_dir / "connectivity_summary.csv", index=False)

    print(df_summary.round(4).to_string(index=False))
    print(f"Saved connectivity results to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
