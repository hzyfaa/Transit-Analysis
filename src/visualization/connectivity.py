"""
Visualizes connectivity experiment results.

Plots largest strongly connected component
against the percentage of removed stops.
"""

import matplotlib.pyplot as plt
import pandas as pd


def plot_connectivity(df_connectivity, output_path=None):
    """
    Inputs:
        df_connectivity: DataFrame containing removal methods, removal percentages,
                        and largest SCC sizes.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure showing network connectivity under different
             removal strategies.
    """

    if df_connectivity.empty:
        raise ValueError("Connectivity results DataFrame is empty.")

    # Average results across trials (especially useful for random removal)
    df_plot = (
        df_connectivity.groupby(
            ["method", "removal_fraction"], as_index=False
        )["largest_scc_fraction"]
        .mean()
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    for method in df_plot["method"].unique():

        method_data = df_plot[df_plot["method"] == method]

        method_data = method_data.sort_values("removal_fraction")

        ax.plot(
            method_data["removal_fraction"] * 100,
            method_data["largest_scc_fraction"] * 100,
            marker="o",
            label=method.replace("_", " ").title(),
        )

    ax.set_title("Transit Network Connectivity Under Stop Removal")
    ax.set_xlabel("Percentage of Stops Removed (%)")
    ax.set_ylabel("Largest SCC of Original Network (%)")

    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()
    ax.set_ylim(0, 105)
    ax.set_xlim(0, 100)

    fig.tight_layout()

    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig