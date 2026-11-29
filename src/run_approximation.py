"""Run approximation experiments using saved graph inputs and exact scores."""

import argparse
from pathlib import Path

import pandas as pd

from experiments.approximation import evaluate_approximation
from graph.build_graph import build_transit_graph


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Evaluate sampled betweenness against saved exact scores."
    )
    parser.add_argument("--graph-input-dir", type=Path, required=True)
    parser.add_argument("--exact-ranking", type=Path, required=True)
    parser.add_argument("--output-file", type=Path, required=True)
    parser.add_argument(
        "--sample-sizes",
        type=int,
        nargs="+",
        required=True,
        help="Numbers of source stops to sample."
    )
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=[0, 1, 2],
        help="Random seeds for each sample size (default: 0 1 2)."
    )
    parser.add_argument("--top-k", type=int, default=50)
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
    exact = pd.read_csv(
        args.exact_ranking,
        dtype={"stop_id": "string"},
        converters={"betweenness": float},
        keep_default_na=False,
        na_values=[""]
    )

    graph = build_transit_graph(nodes, edges)

    print(
        f"Graph: {graph.number_of_nodes():,} stops, "
        f"{graph.number_of_edges():,} directed connections"
    )
    print(f"Sample sizes: {args.sample_sizes}")
    print(f"Seeds: {args.seeds}")

    results = evaluate_approximation(
        graph,
        exact,
        sample_sizes=args.sample_sizes,
        k=args.top_k,
        seeds=args.seeds
    )

    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output_file, index=False, na_rep="NaN")

    print(results.to_string(index=False))
    print(f"Saved approximation results to: {args.output_file.resolve()}")


if __name__ == "__main__":
    main()