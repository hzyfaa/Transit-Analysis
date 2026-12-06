"""
Compares stop rankings produced by different algorithms.

Calculates Kendall's tau-b and top-k overlap to measure
agreement between rankings.
"""
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import kendalltau


def _prepare_scores(df_ranking, score_column):
    """Return validated numeric scores indexed by string stop IDs."""
    required = {"stop_id", score_column}
    missing = required - set(df_ranking.columns)

    if missing:
        raise ValueError(f"Ranking is missing columns: {sorted(missing)}")

    if score_column == "stop_id":
        raise ValueError("The score column must differ from stop_id.")

    if df_ranking.empty:
        raise ValueError("Ranking must contain at least one stop.")

    stop_ids = df_ranking["stop_id"]

    valid_ids = stop_ids.map(
        lambda value: isinstance(value, str) and bool(value.strip())
    )
    if not valid_ids.all():
        raise ValueError("stop_id must contain non-empty strings.")

    if not stop_ids.is_unique:
        raise ValueError("Ranking contains duplicate stop IDs.")

    scores = pd.to_numeric(df_ranking[score_column], errors="coerce")
    values = scores.to_numpy(dtype=float, na_value=np.nan)

    if not np.isfinite(values).all():
        raise ValueError("Scores must contain finite numeric values.")

    return pd.Series(
        values,
        index=pd.Index(stop_ids.to_numpy(), name="stop_id"),
        name=score_column,
    )


def calculate_kendall_tau(
        df_ranking_1,
        df_ranking_2,
        *,
        score_column_1,
        score_column_2,
):
    """
    Calculate Kendall's tau-b for rankings of the same stops.

    Score columns are specified explicitly, with larger scores indicating
    greater importance. Rows are aligned by stop_id before comparison.
    Equal scores remain ties, regardless of their displayed row order.

    References: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kendalltau.html

    Returns:
        float: Correlation between -1 and 1. Returns NaN when fewer than
        two stops are available or either ranking has only one unique
        score, because correlation is undefined in those cases.

    Raises:
        ValueError: on invalid ranking inputs or inputs covering different stops.
    """
    scores_1 = _prepare_scores(df_ranking_1, score_column_1)
    scores_2 = _prepare_scores(df_ranking_2, score_column_2)

    if set(scores_1.index) != set(scores_2.index):
        raise ValueError("Rankings must contain the same stop IDs.")

    scores_2 = scores_2.reindex(scores_1.index)

    if scores_1.nunique() < 2 or scores_2.nunique() < 2:
        return float("nan")

    result = kendalltau(
        scores_1.to_numpy(),
        scores_2.to_numpy(),
        variant="b",
        nan_policy="raise",
    )
    return float(result.statistic)


def calculate_top_k_overlap(df_ranking_1,
                            df_ranking_2,
                            k,
                            *,
                            score_column_1,
                            score_column_2, ):
    """
    Return the proportion of shared stops in two top-k selections.

    Both rankings must contain the same stops. Selection uses descending
    scores, breaking ties by ascending string stop ID to select exactly k
    stops. Input row order does not affect the result.

    Raises:
        ValueError: If inputs are invalid, stop sets differ, or k is not
        an integer between 1 and the number of stops.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)):
        # ValueError (not TypeError) because tests promise it for any invalid k
        raise ValueError("k must be an integer between 1 and the number of stops.")  # noqa: TRY004

    scores_1 = _prepare_scores(df_ranking_1, score_column_1)
    scores_2 = _prepare_scores(df_ranking_2, score_column_2)

    if set(scores_1.index) != set(scores_2.index):
        raise ValueError("Rankings must contain the same stop IDs.")

    if not 1 <= k <= len(scores_1):
        raise ValueError("k must be an integer between 1 and the number of stops.")

    def select_top_stops(scores):
        """
        Select k stop IDs from a score Series.

        Sort by descending score, then ascending string stop ID.
        """
        ordered = sorted(
            scores.items(),
            key=lambda item: (-item[1], item[0]),
        )
        return {stop_id for stop_id, score in ordered[:k]}

    top_1 = select_top_stops(scores_1)
    top_2 = select_top_stops(scores_2)

    return len(top_1 & top_2) / int(k)


def compare_rankings(df_ranking_1,
                     df_ranking_2,
                     k=100,
                     *,
                     score_column_1,
                     score_column_2, ):
    """
    Return overall rank agreement and top-k overlap.

    k must not exceed the number of stops (it is never silently reduced).
    Undefined Kendall correlation is retained as NaN.
    """
    overlap = calculate_top_k_overlap(
        df_ranking_1,
        df_ranking_2,
        k,
        score_column_1=score_column_1,
        score_column_2=score_column_2,
    )
    tau = calculate_kendall_tau(
        df_ranking_1,
        df_ranking_2,
        score_column_1=score_column_1,
        score_column_2=score_column_2,
    )

    return {
        "n_stops": len(df_ranking_1),
        "k": int(k),
        "kendall_tau_b": tau,
        "top_k_overlap": overlap,
    }


def compare_all_rankings(rankings, *, score_columns, k=50):
    """
    Compare every distinct pair of ranking measures.

    rankings maps measure names to ranking DataFrames.
    score_columns maps those same names to their score columns.
    """
    if set(rankings) != set(score_columns):
        raise ValueError("Ranking names must match the score-column mapping.")

    if len(rankings) < 2:
        raise ValueError("At least two rankings are required.")

    rows = []

    for measure_1, measure_2 in combinations(score_columns, 2):
        comparison = compare_rankings(
            rankings[measure_1],
            rankings[measure_2],
            k=k,
            score_column_1=score_columns[measure_1],
            score_column_2=score_columns[measure_2],
        )
        rows.append({
            "measure_1": measure_1,
            "measure_2": measure_2,
            **comparison,
        })

    return pd.DataFrame(rows)