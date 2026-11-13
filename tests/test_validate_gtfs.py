import pandas as pd
import pytest

from data_processing.validate_gtfs import validate_required_columns

def test_accepts_required_columns():
    df = pd.DataFrame({
        "trip_id": ["T1"], "stop_id": ["S1"], "stop_sequence": ["1"],
    })

    validate_required_columns(
        df,
        "stop_times.txt",
        ["trip_id", "stop_id", "stop_sequence"]
    )

def test_rejects_missing_columns():
    df = pd.DataFrame({
        "trip_id": ["T1"],
        "stop_id": ["S1"],
    })
    with pytest.raises(ValueError, match=r"stop_times\.txt: requires stop_sequence"):
        validate_required_columns(
            df,
            "stop_times.txt",
            ["trip_id", "stop_id", "stop_sequence"],
        )

def test_accepts_extra_columns():
    df = pd.DataFrame({
        "stop_id": ["S1"],
        "stop_name": ["Example stop"],
    })

    original = df.copy(deep=True)
    validate_required_columns(df, "stops.txt", ["stop_id"])
    pd.testing.assert_frame_equal(df, original)