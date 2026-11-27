import math

import pandas as pd
import pytest

from evaluation.ranking_comparison import (
    calculate_kendall_tau,
    calculate_top_k_overlap,
    compare_rankings,
)


@pytest.mark.parametrize(
    "second_scores, expected",
    [
        ([30, 20, 10], 1.0),
        ([10, 20, 30], -1.0),
        ([3, 3, 1], math.sqrt(2 / 3)),
        ([1, 1, 1], None),
    ],
)
def test_kendall_aligns_stops_and_handles_ties(second_scores, expected):
    first = pd.DataFrame({
        "stop_id": ["A", "B", "C"],
        "total_degree": [3, 2, 1],
    })
    second = pd.DataFrame({
        "stop_id": ["A", "B", "C"],
        "betweenness": second_scores,
    })

    # reorder rows without changing which score belongs to each stop
    second = second.iloc[[2, 0, 1]]

    result = calculate_kendall_tau(
        first,
        second,
        score_column_1="total_degree",
        score_column_2="betweenness",
    )

    if expected is None:
        assert math.isnan(result)
    else:
        assert result == pytest.approx(expected)


def test_kendall_rejects_different_stop_sets():
    first = pd.DataFrame({
        "stop_id": ["A", "B"],
        "score": [2, 1],
    })
    second = pd.DataFrame({
        "stop_id": ["A", "C"],
        "score": [2, 1],
    })

    with pytest.raises(ValueError, match="same stop IDs"):
        calculate_kendall_tau(
            first,
            second,
            score_column_1="score",
            score_column_2="score",
        )


@pytest.mark.parametrize(
    "second_scores, expected",
    [
        ([40, 30, 20, 10], 1.0),  # both select A and B
        ([4, 2, 3, 1], 0.5),  # A is shared
        ([1, 2, 3, 4], 0.0),  # A,B versus D,C
    ],
)
def test_top_k_overlap(second_scores, expected):
    first = pd.DataFrame({
        "stop_id": ["A", "B", "C", "D"],
        "degree": [4, 3, 2, 1],
    })
    second = pd.DataFrame({
        "stop_id": ["A", "B", "C", "D"],
        "betweenness": second_scores,
    }).iloc[[2, 0, 3, 1]]

    actual = calculate_top_k_overlap(
        first,
        second,
        2,
        score_column_1="degree",
        score_column_2="betweenness",
    )

    assert actual == pytest.approx(expected)


def test_top_k_breaks_boundary_ties_by_stop_id():
    first = pd.DataFrame({
        "stop_id": ["C", "A", "B"],
        "score": [4, 5, 4],
    })
    second = pd.DataFrame({
        "stop_id": ["B", "C", "A"],
        "score": [1, 2, 3],
    })

    # first selects A, B: B wins the score tie with C
    # second selects A, C (Only A is shared)
    actual = calculate_top_k_overlap(
        first,
        second,
        2,
        score_column_1="score",
        score_column_2="score",
    )

    assert actual == pytest.approx(0.5)


@pytest.mark.parametrize("k", [0, -1, 1.5, True, 4])
def test_top_k_rejects_invalid_k(k):
    ranking = pd.DataFrame({
        "stop_id": ["A", "B", "C"],
        "score": [3, 2, 1],
    })

    with pytest.raises(ValueError, match="k must be an integer"):
        calculate_top_k_overlap(
            ranking,
            ranking,
            k,
            score_column_1="score",
            score_column_2="score",
        )


def test_top_k_rejects_different_stop_sets():
    first = pd.DataFrame({"stop_id": ["A", "B"], "score": [2, 1]})
    second = pd.DataFrame({"stop_id": ["A", "C"], "score": [2, 1]})

    with pytest.raises(ValueError, match="same stop IDs"):
        calculate_top_k_overlap(
            first,
            second,
            1,
            score_column_1="score",
            score_column_2="score",
        )


def test_compare_rankings_returns_both_metrics_without_changing_inputs():
    first = pd.DataFrame({
        "stop_id": ["A", "B", "C"],
        "degree": [3, 2, 1],
    })
    second = pd.DataFrame({
        "stop_id": ["C", "A", "B"],
        "betweenness": [3, 1, 2],
    })
    original_first = first.copy(deep=True)
    original_second = second.copy(deep=True)

    result = compare_rankings(
        first,
        second,
        k=2,
        score_column_1="degree",
        score_column_2="betweenness",
    )

    assert result["n_stops"] == 3
    assert result["k"] == 2
    assert result["kendall_tau_b"] == pytest.approx(-1.0)
    assert result["top_k_overlap"] == pytest.approx(0.5)

    pd.testing.assert_frame_equal(first, original_first)
    pd.testing.assert_frame_equal(second, original_second)


def test_compare_rankings_preserves_undefined_correlation():
    ranking = pd.DataFrame({
        "stop_id": ["C", "A", "B"],
        "score": [1, 1, 1],
    })

    result = compare_rankings(
        ranking,
        ranking,
        k=2,
        score_column_1="score",
        score_column_2="score",
    )

    assert math.isnan(result["kendall_tau_b"])
    assert result["top_k_overlap"] == 1.0
