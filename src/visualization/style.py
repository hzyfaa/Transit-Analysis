"""
Shared colours and plot settings for the figures.

Each measure and each pipeline stage keeps the same colour in every figure.
"""

from pathlib import Path

import matplotlib.pyplot as plt

TEXT_COLOR = "#191919"
LIGHT_TEXT_COLOR = "#666666"
GRID_COLOR = "#e6e6e6"

MEASURE_COLORS = {
    "degree": "#257de0",
    "weighted_degree": "#f47230",
    "betweenness": "#00b894",
    "approx_betweenness": "#00b894",
    "pagerank": "#f2a600",
    "distance_betweenness": "#ee7fac",
    "approx_distance_betweenness": "#ee7fac",
    "route_distance_betweenness": "#6a4ce2",
    "approx_route_distance_betweenness": "#6a4ce2",
    "random": "#666666",
}

MEASURE_LABELS = {
    "degree": "Degree",
    "weighted_degree": "Weighted degree",
    "betweenness": "Betweenness",
    "approx_betweenness": "Approximate betweenness",
    "pagerank": "PageRank",
    "distance_betweenness": "Distance betweenness",
    "approx_distance_betweenness": "Approximate distance betweenness",
    "route_distance_betweenness": "Route distance betweenness",
    "approx_route_distance_betweenness": "Approximate route distance betweenness",
    "random": "Random",
}

# the centrality stages use the colour of their measure
STAGE_COLORS = {
    "data_preparation": "#6a4ce2",
    "graph_construction": "#ee7fac",
    "degree": "#257de0",
    "weighted_degree": "#f47230",
    "pagerank": "#f2a600",
    "approx_betweenness": "#00b894",
    "exact_betweenness": "#00b894",
}

# light blue to dark blue, used when a number is shown as a colour
BLUES = ["#b6d5f8", "#84b9f3", "#519ced", "#2370cd", "#1757ac", "#0e3d7e"]


def apply_style():
    plt.rcParams.update({
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "axes.edgecolor": LIGHT_TEXT_COLOR,
        "axes.labelcolor": LIGHT_TEXT_COLOR,
        "axes.titlecolor": TEXT_COLOR,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID_COLOR,
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "xtick.color": LIGHT_TEXT_COLOR,
        "ytick.color": LIGHT_TEXT_COLOR,
        "text.color": TEXT_COLOR,
        "legend.frameon": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def get_label(measure):
    return MEASURE_LABELS.get(measure, measure)


def get_color(measure):
    return MEASURE_COLORS.get(measure, LIGHT_TEXT_COLOR)


def save_figure(fig, output_path):
    if output_path is None:
        return

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
