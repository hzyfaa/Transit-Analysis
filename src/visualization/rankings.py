"""
Visualizes centrality rankings and ranking comparisons.

Displays the highest-ranked stops and differences
between centrality measures.
"""

import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from visualization.style import BLUES, apply_style, get_color, get_label, save_figure


def plot_top_stops(rankings, nodes, top_k=20, output_path=None):
    """
    Inputs:
        rankings: Dictionary containing stop rankings from different algorithms.
        nodes: DataFrame containing stop names and IDs.
        top_k: Number of top-ranked stops to display.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure comparing the highest-ranked stops.

    Notes:
        Each measure gets its own panel because the scores are on different
        scales. The score is the last column of each ranking table.
    """
    if not rankings:
        raise ValueError("At least one ranking is required.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    apply_style()

    # some stop names have extra spaces, so tidy them up
    names = nodes.set_index("node_id")["name"].map(lambda name: " ".join(str(name).split()))

    n_columns = 2 if len(rankings) > 1 else 1
    n_rows = math.ceil(len(rankings) / n_columns)

    fig, axes = plt.subplots(
        n_rows,
        n_columns,
        figsize=(7.5 * n_columns, (0.24 * top_k + 1.4) * n_rows),
        squeeze=False,
    )

    for ax, (measure, df_ranking) in zip(axes.flat, rankings.items()):
        score_column = df_ranking.columns[-1]
        top = df_ranking.sort_values(
            [score_column, "stop_id"], ascending=[False, True]
        ).head(top_k)

        labels = []

        for stop_id in top["stop_id"]:
            name = names.get(stop_id, "unknown stop")

            if len(name) > 36:
                name = name[:35] + "…"

            labels.append(f"{name} ({stop_id})")

        ax.barh(range(len(top)), top[score_column], color=get_color(measure))
        ax.set_yticks(range(len(top)))
        ax.set_yticklabels(labels, fontsize=8)
        ax.invert_yaxis()
        ax.set_title(f"{get_label(measure)} (top {len(top)})", loc="left")
        ax.set_xlabel(score_column.replace("_", " "))
        ax.grid(axis="y", visible=False)

    # hide the unused panels
    for ax in axes.flat[len(rankings):]:
        ax.set_visible(False)

    fig.tight_layout()
    save_figure(fig, output_path)

    return fig


def plot_ranking_comparison(df_comparisons, output_path=None):
    """
    Inputs:
        df_comparisons: DataFrame from ranking_comparisons.csv, with one row for each pair of measures.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure with two heat maps, Kendall's tau-b and top-k overlap.
    """
    if df_comparisons.empty:
        raise ValueError("The ranking comparison table is empty.")

    apply_style()

    measures = []

    for column in ["measure_1", "measure_2"]:
        for measure in df_comparisons[column]:
            if measure not in measures:
                measures.append(measure)

    k = int(df_comparisons["k"].iloc[0])
    cmap = LinearSegmentedColormap.from_list("blues", ["#ffffff"] + BLUES)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))

    panels = [
        ("kendall_tau_b", "Kendall's tau-b (all stops)"),
        ("top_k_overlap", f"Top-{k} overlap"),
    ]

    for ax, (column, title) in zip(axes, panels):
        # a measure agrees perfectly with itself
        matrix = np.eye(len(measures))

        for row in df_comparisons.itertuples(index=False):
            i = measures.index(row.measure_1)
            j = measures.index(row.measure_2)
            matrix[i, j] = getattr(row, column)
            matrix[j, i] = getattr(row, column)

        image = ax.imshow(matrix, cmap=cmap, vmin=0, vmax=1)

        for i in range(len(measures)):
            for j in range(len(measures)):
                value = matrix[i, j]
                color = "white" if value > 0.6 else "#191919"
                ax.text(j, i, f"{value:.2f}", ha="center", va="center", color=color)

        labels = [get_label(measure) for measure in measures]
        ax.set_xticks(range(len(measures)))
        ax.set_xticklabels(labels, rotation=30, ha="right")
        ax.set_yticks(range(len(measures)))
        ax.set_yticklabels(labels)
        ax.set_title(title, loc="left")
        ax.grid(False)
        fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)

    fig.tight_layout()
    save_figure(fig, output_path)

    return fig
