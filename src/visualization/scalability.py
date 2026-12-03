"""
Visualizes scalability benchmark results.

Plots runtime and memory usage against input records,
number of nodes, and number of edges.
"""

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

from visualization.style import STAGE_COLORS, apply_style, save_figure

STAGE_MARKERS = {
    "data_preparation": "o",
    "graph_construction": "s",
    "degree": "^",
    "weighted_degree": "v",
    "pagerank": "D",
    "approx_betweenness": "P",
    "exact_betweenness": "X",
}


def plot_scalability(df_benchmark, output_path=None, title=None):
    """
    Plot runtime and peak memory against workload size.

    Args:
        df_benchmark: DataFrame containing workload sizes, execution
            times, and memory usage.
        output_path: Optional path to save the figure.
        title: Optional title for the figure.

    Returns:
        fig: Matplotlib figure.

    Notes:
        df_benchmark is the table from run_scalability.py, with one row for
        each stage of each workload. The top row of panels is runtime, with
        the lowest and highest run as the error bars. The bottom row is the
        memory that Python allocated (traced_peak_mb). Both use a log scale
        so slow and fast stages fit in the same panel.
    """
    required_columns = {
        "stage", "status", "n_stop_times", "n_nodes", "n_edges",
        "median_seconds", "min_seconds", "max_seconds", "traced_peak_mb",
    }
    missing_columns = required_columns - set(df_benchmark.columns)

    if missing_columns:
        raise ValueError(
            f"Benchmark results are missing columns: {sorted(missing_columns)}"
        )

    # skipped stages have no timings
    df_done = df_benchmark[df_benchmark["status"] == "completed"]

    if df_done.empty:
        raise ValueError("Benchmark results contain no completed stages.")

    apply_style()

    x_columns = [
        ("n_stop_times", "Schedule records (stop times)"),
        ("n_nodes", "Nodes (stops)"),
        ("n_edges", "Edges (unique connections)"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(14, 8), sharey="row")

    for stage, color in STAGE_COLORS.items():
        df_stage = df_done[df_done["stage"] == stage].sort_values("n_stop_times")

        if df_stage.empty:
            continue

        style = {
            "color": color,
            "marker": STAGE_MARKERS[stage],
            "markersize": 6,
            "linewidth": 1.8,
            "linestyle": "--" if stage == "approx_betweenness" else "-",
            "label": stage.replace("_", " "),
        }

        lower = df_stage["median_seconds"] - df_stage["min_seconds"]
        upper = df_stage["max_seconds"] - df_stage["median_seconds"]

        for column, (x_column, _) in enumerate(x_columns):
            axes[0, column].errorbar(
                df_stage[x_column], df_stage["median_seconds"],
                yerr=[lower, upper], capsize=3, **style,
            )

            # exact betweenness is not traced, so it has no memory line
            if df_stage["traced_peak_mb"].notna().any():
                axes[1, column].plot(df_stage[x_column], df_stage["traced_peak_mb"], **style)

    for column, (_, x_label) in enumerate(x_columns):
        axes[1, column].set_xlabel(x_label)

    for ax in axes.flat:
        ax.set_yscale("log")
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, position: f"{value:,.0f}"))

    axes[0, 0].set_ylabel("Median seconds (bars: lowest to highest run)")
    axes[1, 0].set_ylabel("Peak memory allocated by Python (MB)")
    axes[0, 1].set_title("Runtime", loc="left")
    axes[1, 1].set_title("Memory", loc="left")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False)

    if title is not None:
        fig.suptitle(title, x=0.02, ha="left")

    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save_figure(fig, output_path)

    return fig
