"""
Visualizes connectivity experiment results.

Plots largest strongly connected component size
against the percentage of removed stops.
"""

def plot_connectivity(df_connectivity, output_path=None):
    """
    Inputs:
        df_connectivity: DataFrame containing removal methods, removal percentages, and largest SCC sizes.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure showing network connectivity under different removal strategies.
    """