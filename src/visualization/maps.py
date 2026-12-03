"""
Visualizes the network on a map of stop coordinates.

Colours stops by their centrality scores and shows which stops stay
connected after targeted and random removals.
"""

import math

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

from visualization.style import apply_style, get_label, save_figure

CONNECTED_COLOR = "#257de0"
CUT_OFF_COLOR = "#c4c4c4"
REMOVED_COLOR = "#f47230"

# percentile rank on the left, colour on the right
# the lower half stays pale grey so only the better stops stand out
STOP_COLORS = [
    (0.0, "#dcdcdc"),
    (0.5, "#dcd7ee"),
    (0.75, "#a99aee"),
    (0.9, "#6a4ce2"),
    (1.0, "#24156b"),
]


def _set_map_axes(ax, nodes):
    # a stop with bad coordinates (such as 0, 0) would stretch the whole map,
    # so the view only uses the stops within 5 degrees (about 500 km) of the middle
    lat_middle = nodes["lat"].median()
    lon_middle = nodes["lon"].median()

    near = nodes[
        ((nodes["lat"] - lat_middle).abs() < 5)
        & ((nodes["lon"] - lon_middle).abs() < 5)
    ]

    lat_padding = 0.02 * (near["lat"].max() - near["lat"].min())
    lon_padding = 0.02 * (near["lon"].max() - near["lon"].min())

    ax.set_xlim(near["lon"].min() - lon_padding, near["lon"].max() + lon_padding)
    ax.set_ylim(near["lat"].min() - lat_padding, near["lat"].max() + lat_padding)

    # one degree of longitude is shorter than one degree of latitude,
    # so squeeze the x axis to stop the map looking stretched
    ax.set_aspect(1 / math.cos(math.radians(lat_middle)))
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)

    for side in ax.spines.values():
        side.set_visible(False)


def plot_stop_maps(rankings, nodes, top_k=20, output_path=None):
    """
    Inputs:
        rankings: Dictionary containing stop rankings from different algorithms.
        nodes: DataFrame containing stop IDs and coordinates (node_id, name, lat, lon).
        top_k: Number of top-ranked stops to circle on each map.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure with one map for each ranking.

    Notes:
        Stops are coloured by percentile rank (100 is the highest score), so
        measures with very different scales can be compared. Higher-ranked stops
        are drawn larger and on top. Tied stops share the same percentile.
    """
    if not rankings:
        raise ValueError("At least one ranking is required.")

    apply_style()

    cmap = LinearSegmentedColormap.from_list("stops", STOP_COLORS)
    coordinates = nodes.set_index("node_id")[["lat", "lon"]]

    n_columns = 2 if len(rankings) > 1 else 1
    n_rows = math.ceil(len(rankings) / n_columns)

    fig, axes = plt.subplots(
        n_rows, n_columns, figsize=(6.5 * n_columns, 6.8 * n_rows), squeeze=False
    )

    for ax, (measure, df_ranking) in zip(axes.flat, rankings.items()):
        score_column = df_ranking.columns[-1]

        df_map = df_ranking[["stop_id", score_column]].copy()
        df_map["percentile"] = df_map[score_column].rank(pct=True) * 100
        df_map = df_map.join(coordinates, on="stop_id").dropna(subset=["lat", "lon"])

        # draw the low scores first so the important stops are not hidden
        df_map = df_map.sort_values("percentile")

        points = ax.scatter(
            df_map["lon"],
            df_map["lat"],
            c=df_map["percentile"],
            s=2 + 40 * (df_map["percentile"] / 100) ** 6,
            cmap=cmap,
            vmin=0,
            vmax=100,
            linewidths=0,
        )

        top = df_ranking.sort_values(
            [score_column, "stop_id"], ascending=[False, True]
        ).head(top_k)
        top = coordinates.loc[coordinates.index.intersection(top["stop_id"])]

        ax.scatter(
            top["lon"], top["lat"], s=60, facecolors="none",
            edgecolors="#FF0000", linewidths=0.8,
        )

        ax.set_title(f"{get_label(measure)}", loc="left")
        _set_map_axes(ax, nodes)
        fig.colorbar(points, ax=ax, fraction=0.04, pad=0.02, label="Percentile rank")

    for ax in axes.flat[len(rankings):]:
        ax.set_visible(False)

    fig.suptitle(f"Stops coloured by percentile rank, top {top_k} stops circled", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save_figure(fig, output_path)

    return fig


def _largest_scc_after_removal(graph, removed):
    remaining = graph.subgraph(set(graph.nodes) - set(removed))
    components = list(nx.strongly_connected_components(remaining))

    if not components:
        return set()

    return max(components, key=len)


def plot_removal_maps(graph, rankings, nodes, measures, fraction=0.05, seed=0, output_path=None):
    """
    Inputs:
        graph: NetworkX directed graph representing the transit network.
        rankings: Dictionary containing stop rankings from different algorithms.
        nodes: DataFrame containing stop IDs and coordinates (node_id, name, lat, lon).
        measures: Rankings to remove stops by, one map for each.
        fraction: Fraction of stops to remove (0.05 removes 5%).
        seed: Random seed for the random removal map.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure with a map before any removal, one for each
        measure, and one for random removal.

    Notes:
        The stops removed are the highest-ranked ones, with ties broken by
        stop_id, the same order that connectivity.py uses.
    """
    if not 0 <= fraction <= 1:
        raise ValueError("fraction must be between 0 and 1.")

    apply_style()

    n_stops = graph.number_of_nodes()
    n_removed = int(round(fraction * n_stops))
    original_size = len(_largest_scc_after_removal(graph, []))

    # each panel is a title plus the stops that were removed
    panels = [("No stops removed", [])]

    for measure in measures:
        df_ranking = rankings[measure]
        score_column = df_ranking.columns[-1]
        order = df_ranking.sort_values(
            [score_column, "stop_id"], ascending=[False, True]
        )["stop_id"].tolist()
        panels.append((f"Highest {get_label(measure).lower()}", order[:n_removed]))

    random_order = list(graph.nodes)
    np.random.default_rng(seed).shuffle(random_order)
    panels.append(("Random", random_order[:n_removed]))

    coordinates = nodes.set_index("node_id")[["lat", "lon"]]
    coordinates = coordinates.loc[coordinates.index.intersection(list(graph.nodes))]

    n_columns = 3 if len(panels) > 4 else 2
    n_rows = math.ceil(len(panels) / n_columns)

    fig, axes = plt.subplots(
        n_rows, n_columns, figsize=(5.6 * n_columns, 6 * n_rows), squeeze=False
    )

    for ax, (title, removed) in zip(axes.flat, panels):
        largest = _largest_scc_after_removal(graph, removed)
        removed = set(removed)

        connected = coordinates.loc[coordinates.index.isin(largest)]
        removed_stops = coordinates.loc[coordinates.index.isin(removed)]
        cut_off = coordinates.loc[~coordinates.index.isin(largest | removed)]

        ax.scatter(cut_off["lon"], cut_off["lat"], s=4, color=CUT_OFF_COLOR, linewidths=0)
        ax.scatter(connected["lon"], connected["lat"], s=4, color=CONNECTED_COLOR, linewidths=0)
        ax.scatter(
            removed_stops["lon"], removed_stops["lat"], s=22, marker="x",
            color=REMOVED_COLOR, linewidths=0.9,
        )

        share = len(largest) / original_size
        ax.set_title(f"{title}\nlargest component: {len(largest):,} stops ({share:.0%} of original)", loc="left")
        _set_map_axes(ax, nodes)

    for ax in axes.flat[len(panels):]:
        ax.set_visible(False)

    handles = [
        Line2D([], [], marker="o", linestyle="", color=CONNECTED_COLOR, label="In the largest strongly connected component"),
        Line2D([], [], marker="o", linestyle="", color=CUT_OFF_COLOR, label="Cut off from it"),
        Line2D([], [], marker="x", linestyle="", color=REMOVED_COLOR, label="Removed"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False)
    fig.suptitle(f"Removing {fraction:.0%} of stops ({n_removed:,} stops)", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    save_figure(fig, output_path)

    return fig
