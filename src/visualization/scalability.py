"""
Visualizes scalability benchmark results.

Plots runtime and memory usage against input records,
number of nodes, and number of edges.
"""

def plot_scalability(df_benchmark, output_path=None):
    """
    Inputs:
        df_benchmark: DataFrame containing workload sizes, execution times, and memory usage.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure showing runtime and memory usage as workload size increases.
    """