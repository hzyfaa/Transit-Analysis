"""
Compares stop rankings produced by different algorithms.

Calculates Kendall's tau-b and top-k overlap to measure
agreement between rankings.
"""

def calculate_kendall_tau(df_ranking_1, df_ranking_2):
    """
    Inputs:
        df_ranking_1: DataFrame containing stop IDs and scores from the first ranking.
        df_ranking_2: DataFrame containing stop IDs and scores from the second ranking.

    Returns:
        kendall_tau: Kendall's tau-b correlation measuring agreement between the two rankings.
    """


def calculate_top_k_overlap(df_ranking_1, df_ranking_2, k):
    """
    Inputs:
        df_ranking_1: DataFrame containing stop IDs and scores from the first ranking.
        df_ranking_2: DataFrame containing stop IDs and scores from the second ranking.
        k: Number of top-ranked stops to compare.

    Returns:
        overlap: Number or proportion of shared stops in the two top-k rankings.
    """


def compare_rankings(df_ranking_1, df_ranking_2, k=100):
    """
    Inputs:
        df_ranking_1: DataFrame containing stop IDs and scores from the first ranking.
        df_ranking_2: DataFrame containing stop IDs and scores from the second ranking.
        k: Number of top-ranked stops to compare.

    Returns:
        comparison: Dictionary containing Kendall's tau-b and top-k overlap results.
    """