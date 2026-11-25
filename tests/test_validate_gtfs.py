import pandas as pd
import pytest

from data_processing.validate_gtfs import (validate_required_columns,
                                           validate_required_values,
                                           validate_unique_keys,
                                           validate_data,
                                           check_foreign_key,
                                           validate_service_references,
                                           validate_schedule_values,
                                           validate_gtfs_dataset,)

"""validate required columns"""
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

"""validate required values"""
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

"""validate unique keys"""
def test_accepts_unique_keys():
    df = pd.DataFrame({"stop_id": ["S1", "S2"]})
    original = df.copy(deep=True)

    validate_unique_keys(df, "stops.txt", "stop_id")

    pd.testing.assert_frame_equal(df, original)

def test_accepts_unique_composite_keys():
    df = pd.DataFrame({
        "trip_id": ["T1", "T1", "T2"],
        "stop_sequence": [1, 2, 1],
    })

    validate_unique_keys(
        df, "stop_times.txt", ["trip_id", "stop_sequence"]
    )

def test_rejects_duplicate_ids():
    # should reject even if values differ
    df = pd.DataFrame({
        "stop_id": ["S1", "S1"],
        "stop_name": ["First name", "Different name"],
    })

    with pytest.raises(ValueError, match=r"stops\.txt: 2 rows share duplicate keys: stop_id"):
        validate_unique_keys(df, "stops.txt", ["stop_id"])

def test_rejects_duplicate_composite_keys():
    df = pd.DataFrame({
        "trip_id": ["T1", "T1"],
        "stop_sequence": [1, 1],
        "stop_id": ["S1", "S2"],
    })

    with pytest.raises(ValueError, match=r"stop_times\.txt: 2 rows share duplicate keys: trip_id, stop_sequence"):
        validate_unique_keys(
            df, "stop_times.txt", ["trip_id", "stop_sequence"]
        )

def test_rejects_missing_identifier():
    df = pd.DataFrame({"stop_id": ["S1", None]})

    with pytest.raises(ValueError, match=r"stops\.txt: missing stop_id \(1\)"):
        validate_unique_keys(df, "stops.txt", ["stop_id"])

def test_rejects_absent_key_column():
    df = pd.DataFrame({"stop_name": ["Example stop"]})

    with pytest.raises( ValueError, match=r"stops\.txt: requires stop_id"):
        validate_unique_keys(df, "stops.txt", ["stop_id"])

"""Validate data"""
def test_preserves_empty_optional_columns():
    df = pd.DataFrame({
        "stop_id": ["S1", "S2"],
        "stop_desc": [None, None],
    })
    original = df.copy(deep=True)

    result = validate_data(
        df, "stops.txt", ["stop_id"], ["stop_id"]
    )

    pd.testing.assert_frame_equal(result, original)
    pd.testing.assert_frame_equal(df, original)

def test_rejects_missing_required_non_key_value():
    df = pd.DataFrame({
        "trip_id": ["T1"],
        "route_id": [None],
        "service_id": ["WK"],
    })

    with pytest.raises(
        ValueError,
        match=r"trips\.txt: missing route_id \(1\)",
    ):
        validate_data(
            df,
            "trips.txt",
            ["trip_id", "route_id", "service_id"],
            ["trip_id"],
        )

def test_rejects_duplicate_keys():
    df = pd.DataFrame({
        "stop_id": ["S1", "S1"],
        "stop_name": ["First name", "Different name"],
    })

    with pytest.raises(
        ValueError,
        match=r"stops\.txt: 2 rows share duplicate keys: stop_id",
    ):
        validate_data(
            df, "stops.txt", ["stop_id"], ["stop_id"]
        )

"""Foreign keys"""
def test_allows_repeated_references_and_unused_parent_ids():
    stops = pd.DataFrame({"stop_id": ["S1", "S2"]})
    stop_times = pd.DataFrame({"stop_id": ["S1", "S1"]})

    original_stops = stops.copy(deep=True)
    original_stop_times = stop_times.copy(deep=True)

    check_foreign_key(stops, stop_times, "stop_id", "stop_id")

    pd.testing.assert_frame_equal(stops, original_stops)
    pd.testing.assert_frame_equal(stop_times, original_stop_times)

def test_rejects_unknown_ids():
    stops = pd.DataFrame({"stop_id": ["S1"]})
    stop_times = pd.DataFrame({"stop_id": ["S1", "S9", "S9"]})

    with pytest.raises(
        ValueError,
        match=r"stop_id: 1 unknown referenced IDs Examples: S9",
    ):
        check_foreign_key(stops, stop_times, "stop_id", "stop_id")

def test_rejects_missing_column():
    stops = pd.DataFrame({"stop_id": ["S1"]})
    stop_times = pd.DataFrame({"trip_id": ["T1"]})

    with pytest.raises(
        ValueError,
        match=r"Invalid or missing key columns\.",
    ):
        check_foreign_key(stops, stop_times, "stop_id", "stop_id")

"""Validate service references"""
@pytest.mark.parametrize(
    "calendar_names",
    [
        ["calendar"],
        ["calendar_dates"],
        ["calendar", "calendar_dates"],
    ],
)
def test_accepts_supported_calendar_arrangements(calendar_names):
    service_ids = [f"S{index}" for index in range(len(calendar_names))]

    dfs = {
        name: pd.DataFrame({"service_id": [service_id]})
        for name, service_id in zip(calendar_names, service_ids)
    }
    dfs["trips"] = pd.DataFrame({"service_id": service_ids})

    validate_service_references(dfs)

def test_rejects_unknown_trip_service():
    dfs = {
        "calendar_dates": pd.DataFrame({"service_id": ["S1"]}),
        "trips": pd.DataFrame({"service_id": ["UNKNOWN"]}),
    }

    with pytest.raises(ValueError, match=r"service_id: 1 unknown referenced IDs"):
        validate_service_references(dfs)

def test_rejects_absent_service_calendars():
    dfs = { "trips": pd.DataFrame({"service_id": ["S1"]}) }

    with pytest.raises(
        ValueError,
        match=r"At least one service calendar is required\.",
    ): validate_service_references(dfs)

"""Validate schedule values"""
@pytest.fixture
def valid_schedule():
    weekdays = [
        "monday", "tuesday", "wednesday", "thursday",
        "friday", "saturday", "sunday"
    ]
    calendar = {day: [1] for day in weekdays}
    calendar.update({
        "start_date": [20261109],
        "end_date": [20261220],
    })
    return {
        "stop_times": pd.DataFrame({"stop_sequence": [0, 10, 20]}),
        "calendar": pd.DataFrame(calendar),
        "calendar_dates": pd.DataFrame({
            "date": [20261109],
            "exception_type": [1],
        }),
    }


@pytest.mark.parametrize("include_calendar", [True, False])
def test_accepts_valid_schedule_values(valid_schedule, include_calendar):
    if not include_calendar: del valid_schedule["calendar"]

    originals = {
        name: df.copy(deep=True)
        for name, df in valid_schedule.items()
    }

    validate_schedule_values(valid_schedule)

    for name, original in originals.items():
        pd.testing.assert_frame_equal(valid_schedule[name], original)


@pytest.mark.parametrize(
    "table, column, value",
    [
        ("stop_times", "stop_sequence", -1),
        ("stop_times", "stop_sequence", 1.5),
        ("stop_times", "stop_sequence", "bad"),
        ("stop_times", "stop_sequence", float("inf")),
        ("calendar", "monday", 2),
        ("calendar_dates", "exception_type", 0),
        ("calendar_dates", "exception_type", 3),
        ("calendar_dates", "date", 20260230),
        ("calendar_dates", "date", "2026-11-09"),
    ],
)
def test_rejects_invalid_schedule_values(
    valid_schedule, table, column, value
):
    # Permit deliberately invalid types in this test fixture.
    valid_schedule[table][column] = (
        valid_schedule[table][column].astype("object")
    )
    valid_schedule[table].loc[0, column] = value

    with pytest.raises(ValueError, match=f"invalid values in {column}"):
        validate_schedule_values(valid_schedule)


def test_rejects_reversed_calendar_range(valid_schedule):
    valid_schedule["calendar"].loc[0, "start_date"] = 20261221

    with pytest.raises(ValueError, match="start_date is after end_date"):
        validate_schedule_values(valid_schedule)

def make_valid_gtfs_dataset():
    return {
        "routes": pd.DataFrame({
            "route_id": ["R1"],
        }),
        "stops": pd.DataFrame({
            "stop_id": ["S1", "S2"],
            "stop_name": ["Stop 1", "Stop 2"],
            "stop_lat": [51.0, 51.1],
            "stop_lon": [-114.0, -114.1],
        }),
        "trips": pd.DataFrame({
            "trip_id": ["T1"],
            "route_id": ["R1"],
            "service_id": ["WK"],
        }),
        "stop_times": pd.DataFrame({
            "trip_id": ["T1", "T1"],
            "stop_id": ["S1", "S2"],
            "stop_sequence": [1, 2],
        }),
        "calendar": pd.DataFrame({
            "service_id": ["WK"],
            "monday": [1],
            "tuesday": [1],
            "wednesday": [1],
            "thursday": [1],
            "friday": [1],
            "saturday": [0],
            "sunday": [0],
            "start_date": [20261101],
            "end_date": [20261231],
        }),
    }


def test_validate_gtfs_dataset_accepts_valid_dataset_without_shapes():
    gtfs_data = make_valid_gtfs_dataset()
    originals = {
        name: df.copy(deep=True)
        for name, df in gtfs_data.items()
    }

    result = validate_gtfs_dataset(gtfs_data)

    assert result is gtfs_data

    for name, original in originals.items():
        pd.testing.assert_frame_equal(gtfs_data[name], original)


def test_validate_gtfs_dataset_rejects_duplicate_calendar_date_keys():
    gtfs_data = make_valid_gtfs_dataset()
    gtfs_data["calendar_dates"] = pd.DataFrame({
        "service_id": ["WK", "WK"],
        "date": [20261124, 20261124],
        "exception_type": [1, 2],
    })

    with pytest.raises(
        ValueError,
        match="duplicate keys: service_id, date",
    ):
        validate_gtfs_dataset(gtfs_data)


def test_validate_gtfs_dataset_rejects_invalid_coordinates():
    gtfs_data = make_valid_gtfs_dataset()
    gtfs_data["stops"].loc[0, "stop_lat"] = 95

    with pytest.raises(ValueError, match="invalid stop_lat"):
        validate_gtfs_dataset(gtfs_data)


def test_validate_gtfs_dataset_rejects_unknown_stop_reference():
    gtfs_data = make_valid_gtfs_dataset()
    gtfs_data["stop_times"].loc[0, "stop_id"] = "UNKNOWN"

    with pytest.raises(ValueError, match="unknown referenced IDs"):
        validate_gtfs_dataset(gtfs_data)


def test_validate_gtfs_dataset_requires_shapes_when_trips_reference_them():
    gtfs_data = make_valid_gtfs_dataset()
    gtfs_data["trips"]["shape_id"] = ["SH1"]

    with pytest.raises(ValueError, match="shapes.txt is missing"):
        validate_gtfs_dataset(gtfs_data)
