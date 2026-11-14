"""
Identifies which trips operate during a selected service period.
Input tables should pass the project's validation checks first.

Uses calendar.txt and calendar_dates.txt to account
for regular schedules and service exceptions.
"""

import pandas as pd
from datetime import date

def get_active_service_ids(df_calendar, df_calendar_dates, service_date):
    """
    Return service IDs operating on service_date.

    Inputs:
        df_calendar: DataFrame containing regular weekly service schedules.
        df_calendar_dates: DataFrame containing added or removed service exceptions.
            Either calendar DataFrame may be None when its file is absent.
        service_date: Date string used to determine which services are active.
    """
    if df_calendar is None and df_calendar_dates is None:
        raise ValueError("At least one service calendar is required.")

    target = date.fromisoformat(service_date)
    date_key = int(target.strftime("%Y%m%d"))

    weekdays = [
        "monday", "tuesday", "wednesday", "thursday",
        "friday", "saturday", "sunday",
    ]
    weekday = weekdays[target.weekday()]

    active_ids = set()

    if df_calendar is not None:
        start = pd.to_numeric(df_calendar["start_date"])
        end = pd.to_numeric(df_calendar["end_date"])
        operates = pd.to_numeric(df_calendar[weekday]).eq(1)

        active = (
                start.le(date_key)
                & end.ge(date_key)
                & operates
        )
        active_ids.update(df_calendar.loc[active, "service_id"])

    if df_calendar_dates is not None:
        dates = pd.to_numeric(df_calendar_dates["date"])
        exceptions = df_calendar_dates.loc[dates.eq(date_key)]
        types = pd.to_numeric(exceptions["exception_type"])

        additions = exceptions.loc[types.eq(1), "service_id"]
        removals = exceptions.loc[types.eq(2), "service_id"]

        active_ids.update(additions)
        active_ids.difference_update(removals)

    return active_ids


def filter_active_trips(df_trips, active_service_ids):
    """Return a copy containing only trips using active services.
    Inputs:
        df_trips: DataFrame containing GTFS trip information.
        active_service_ids: Set of service IDs operating on the selected date.
    """

    active = df_trips["service_id"].isin(active_service_ids)
    return df_trips.loc[active].copy()

if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from load_gtfs import DATA_DIR, load_gtfs_file

    parser = argparse.ArgumentParser(
        description="Select active trips from a validated GTFS dataset."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="GTFS folder (defaults to the project's Calgary dataset)",
    )
    parser.add_argument(
        "--date",
        required=True,
        type=date.fromisoformat,
        help="Service date in [YYYY-MM-DD] format",
    )

    args = parser.parse_args()
    calendar_path = args.data_dir / "calendar.txt"
    exceptions_path = args.data_dir / "calendar_dates.txt"

    if not calendar_path.is_file() and not exceptions_path.is_file():
        parser.error(
            "The dataset folder must contain calendar.txt "
            "or calendar_dates.txt."
        )

    calendar = (
        load_gtfs_file("calendar.txt", data_dir=args.data_dir)
        if calendar_path.is_file()
        else None
    )

    exceptions = (
        load_gtfs_file("calendar_dates.txt", data_dir=args.data_dir)
        if exceptions_path.is_file()
        else None
    )

    trips = load_gtfs_file("trips.txt", data_dir=args.data_dir)

    service_date = args.date.isoformat()
    active_ids = get_active_service_ids(
        calendar, exceptions, service_date
    )
    active_trips = filter_active_trips(trips, active_ids)

    print(f"Dataset: {args.data_dir.resolve()}")
    print(f"Service date: {service_date}")
    print(f"Total trips: {len(trips):,}")
    print(f"Active services: {len(active_ids):,}")
    print(f"Active trips: {len(active_trips):,}")