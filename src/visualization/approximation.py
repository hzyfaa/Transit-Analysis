"""
Visualizes approximate betweenness results.

Compares sampled rankings with the exact ranking
and shows how long each sample size takes.
"""

import matplotlib.pyplot as plt

from visualization.style import apply_style, get_color, save_figure


def plot_approximation(df_approximation, output_path=None):
    """
    Inputs:
        df_approximation: DataFrame from approximation.csv, with one row for each sample size and seed.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure with the ranking agreement and the time
        for each sample size.

    Notes:
        The line is the average of the seeds, the shaded area is the lowest
        to the highest seed, and the dots are the individual seeds.
    """
    if df_approximation.empty:
        raise ValueError("The approximation results are empty.")

    apply_style()

    color = get_color("approx_betweenness")
    k = int(df_approximation["k"].iloc[0])
    n_stops = int(df_approximation["n_stops"].iloc[0])

    panels = [
        ("kendall_tau_b", "Kendall's tau-b with the exact ranking", (0, 1)),
        ("top_k_overlap", f"Share of the exact top {k} stops found", (0, 1)),
        ("approximation_seconds", "Seconds to calculate", None),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))

    sizes = sorted(df_approximation["sample_size"].unique())

    for ax, (column, title, y_limits) in zip(axes, panels):
        grouped = df_approximation.groupby("sample_size")[column]

        ax.fill_between(
            sizes, grouped.min().loc[sizes], grouped.max().loc[sizes],
            color=color, alpha=0.2, linewidth=0,
        )
        ax.scatter(
            df_approximation["sample_size"], df_approximation[column],
            color=color, s=14, alpha=0.6,
        )
        ax.plot(sizes, grouped.mean().loc[sizes], color=color, linewidth=2, marker="o")

        ax.set_xscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels([f"{size}\n({size / n_stops:.1%})" for size in sizes])
        ax.minorticks_off()
        ax.set_xlabel("Source stops sampled (share of all stops)")
        ax.set_title(title, loc="left")

        if y_limits is not None:
            ax.set_ylim(*y_limits)
        else:
            ax.set_ylim(bottom=0)

    fig.tight_layout()
    save_figure(fig, output_path)

    return fig
