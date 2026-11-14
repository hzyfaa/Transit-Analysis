"""
Visualizes centrality rankings and ranking comparisons.

Displays the highest-ranked stops and differences
between centrality measures.
"""

def plot_top_stops(rankings, nodes, top_k=20, output_path=None):
    """
    Inputs:
        rankings: Dictionary containing stop rankings from different algorithms.
        nodes: DataFrame containing stop names and IDs.
        top_k: Number of top-ranked stops to display.
        output_path: Optional file path for saving the figure.

    Returns:
        fig: Matplotlib figure comparing the highest-ranked stops.
    """