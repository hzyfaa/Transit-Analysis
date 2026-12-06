import pandas as pd
import pytest

from data_processing.service_calendar import (
    filter_active_trips,
    get_active_service_ids,
)


@pytest.fixture
def monday_calendar():
    return pd.DataFrame({
        "service_id": ["REG"],
        "monday": [1],
        "tuesday": [0],
        "wednesday": [0],
        "thursday": [0],
        "friday": [0],
        "saturday": [0],
        "sunday": [0],
        "start_date": [20261109],
        "end_date": [20261116],
    })

@pytest.mark.parametrize(
    "service_date, expected",
    [
        ("2026-11-09", {"REG"}),  # Start date included.
        ("2026-11-16", {"REG"}),  # End date included.
        ("2026-11-15", set()),   # Sunday: no regular service.
        ("2026-11-02", set()),   # Monday before the date range.
        ("2026-11-23", set()),   # Monday after the date range.
    ],
)
def test_regular_schedule(monday_calendar, service_date, expected):
    original = monday_calendar.copy(deep=True)

    result = get_active_service_ids(
        monday_calendar, None, service_date
    )

    assert result == expected
    pd.testing.assert_frame_equal(monday_calendar, original)

def test_exceptions_override_regular_schedule(monday_calendar):
    exceptions = pd.DataFrame({
        "service_id": ["REG", "EXTRA", "OTHER"],
        "date": [20261109, 20261109, 20261110],
        "exception_type": [2, 1, 1],
    })
    original = exceptions.copy(deep=True)

    result = get_active_service_ids(
        monday_calendar, exceptions, "2026-11-09"
    )

    assert result == {"EXTRA"}
    pd.testing.assert_frame_equal(exceptions, original)

def test_supports_calendar_dates_only():
    exceptions = pd.DataFrame({
        "service_id": ["A", "B", "C"],
        "date": [20261109, 20261109, 20261110],
        "exception_type": [1, 2, 1],
    })

    result = get_active_service_ids(
        None, exceptions, "2026-11-09"
    )

    assert result == {"A"}

def test_rejects_absent_calendars():
    with pytest.raises(
        ValueError,
        match=r"At least one service calendar is required\.",
    ):
        get_active_service_ids(None, None, "2026-11-09")

@pytest.mark.parametrize(
    "active_ids, expected_trips",
    [
        ({"REG"}, ["T1", "T3"]),
        (set(), []),
    ],
)
def test_filters_trips_without_changing_input(active_ids, expected_trips):
    trips = pd.DataFrame({
        "trip_id": ["T1", "T2", "T3"],
        "service_id": ["REG", "OTHER", "REG"],
    })
    original = trips.copy(deep=True)

    result = filter_active_trips(trips, active_ids)

    assert result["trip_id"].tolist() == expected_trips
    pd.testing.assert_frame_equal(trips, original)