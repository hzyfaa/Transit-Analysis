"""
Visualizes connectivity experiment results.

Plots largest strongly connected component
against the percentage of removed stops.
"""

import matplotlib.pyplot as plt
import pandas as pd

from visualization.style import apply_style, get_color, get_label, save_figure

MARKERS = ["o", "s", "^", "D", "v", "P"]


def plot_connectivity(df_connectivity, output_path=None):
    """
    Inputs:
        df_connectivity: DataFrame containing removal methods, removal percentages,
                        and largest SCC sizes.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure showing network connectivity under different
             removal strategies.

    Notes:
        Methods with several trials (random) are drawn as the average, with a
        shaded area from the lowest to the highest trial.
    """

    if df_connectivity.empty:
        raise ValueError("Connectivity results DataFrame is empty.")

    apply_style()

    # average the trials of each method at each removal percentage
    df_plot = df_connectivity.groupby(["method", "removal_fraction"], sort=False).agg(
        mean=("retained_fraction", "mean"),
        low=("retained_fraction", "min"),
        high=("retained_fraction", "max"),
    ).reset_index()

    fig, ax = plt.subplots(figsize=(8, 5))

    # the targeted methods first, then random behind them as the baseline
    methods = list(df_plot["method"].unique())
    methods.sort(key=lambda method: method == "random")

    for number, method in enumerate(methods):
        df_method = df_plot[df_plot["method"] == method]
        x = df_method["removal_fraction"] * 100
        color = get_color(method)

        if method == "random":
            ax.fill_between(x, df_method["low"], df_method["high"], color=color, alpha=0.2, linewidth=0)
            ax.plot(x, df_method["mean"], color=color, linewidth=2, linestyle="--", label="Random (average)")
        else:
            ax.plot(
                x, df_method["mean"], color=color, linewidth=2,
                marker=MARKERS[number % len(MARKERS)], markersize=6, label=get_label(method),
            )

    ax.set_xlabel("Stops removed (%)")
    ax.set_ylabel("Largest strongly connected component\n(share of the original)")
    ax.set_ylim(0, 1.02)
    ax.set_title("Network connectivity as stops are removed", loc="left")
    ax.legend()

    fig.tight_layout()
    save_figure(fig, output_path)

    return fig
