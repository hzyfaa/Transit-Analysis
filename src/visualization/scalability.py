"""
Visualizes scalability benchmark results.

Plots runtime and memory usage against input records,
number of nodes, and number of edges.
"""

from pathlib import Path

import matplotlib.pyplot as plt


def plot_scalability(df_benchmark, output_path=None):
    """
    Plot runtime and peak memory against workload size.

    Args:
        df_benchmark: DataFrame containing workload sizes, execution
            times, and memory usage.
        output_path: Optional path to save the figure.

    Returns:
        fig: Matplotlib figure.
    """
    required_columns = {"runtime_seconds", "peak_memory_mb"}

    missing_columns = required_columns - set(df_benchmark.columns)

    if missing_columns:
        raise ValueError(
            f"DataFrame is missing required columns: {missing_columns}"
        )

    if df_benchmark.empty:
        raise ValueError("df_benchmark cannot be empty.")

    df = df_benchmark.copy()

    # Prefer actual input trip counts; fall back to workload labels.
    if "trip_count" in df.columns:
        x_column = "trip_count"
        x_label = "Number of Trips"
    elif "stop_time_count" in df.columns:
        x_column = "stop_time_count"
        x_label = "Number of Stop-Time Records"
    elif "node_count" in df.columns:
        x_column = "node_count"
        x_label = "Number of Nodes"
    else:
        x_column = "workload"
        x_label = "Workload Size"

    df = df.sort_values(x_column)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    axes[0].plot(
        df[x_column],
        df["runtime_seconds"],
        marker="o",
    )
    axes[0].set_title("Runtime Scalability")
    axes[0].set_xlabel(x_label)
    axes[0].set_ylabel("Runtime (seconds)")
    axes[0].grid(True)

    axes[1].plot(
        df[x_column],
        df["peak_memory_mb"],
        marker="o",
    )
    axes[1].set_title("Memory Scalability")
    axes[1].set_xlabel(x_label)
    axes[1].set_ylabel("Peak Memory (MB)")
    axes[1].grid(True)

    fig.tight_layout()

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig