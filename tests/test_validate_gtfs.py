import pandas as pd
import pytest

from data_processing.validate_gtfs import (validate_required_columns, validate_required_values)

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

@pytest.mark.parametrize("missing_value", [None, pd.NA, float("nan"), "", " \t"])
def test_rejects_missing_required_values(missing_value):
    df = pd.DataFrame({"stop_id": ["S1", missing_value]})

    with pytest.raises(
            ValueError,
            match=r"stops\.txt: missing stop_id \(1\)",
    ):
        validate_required_values(df, "stops.txt", ["stop_id"])

def test_accepts_optional_missing_values():
    df = pd.DataFrame({"stop_id": ["001", "NA"],"stop_desc": [None, ""]})

    original = df.copy(deep=True)

    validate_required_values(df, "stops.txt", ["stop_id"])

    pd.testing.assert_frame_equal(df, original)

def test_rejects_required_values_missing_columns():
    df = pd.DataFrame({
        "stop_name": ["test stop"],
    })

    with pytest.raises(
            ValueError,
            match=r"stops\.txt: requires stop_id",
    ):
        validate_required_values(df, "stops.txt", ["stop_id"])