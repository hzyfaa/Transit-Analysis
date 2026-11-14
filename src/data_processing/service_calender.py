"""
Identifies which trips operate during a selected service period.

Uses calendar.txt and calendar_dates.txt to account
for regular schedules and service exceptions.
"""

import pandas as pd
from load_gtfs import load_gtfs_file

def get_active_service_ids(df_calendar, df_calendar_dates, service_date):
    """
    Inputs:
        df_calendar: DataFrame containing regular weekly service schedules.
        df_calendar_dates: DataFrame containing added or removed service exceptions.
        service_date: Date used to determine which services are active.

    Returns:
        active_service_ids: Set of service IDs operating on the selected date.
    """

def filter_active_trips(df_trips, active_service_ids):
    """
    Inputs:
        df_trips: DataFrame containing GTFS trip information.
        active_service_ids: Set of service IDs operating on the selected date.

    Returns:
        df_active_trips: DataFrame containing only trips using active services.
    """

if __name__ == "__main__":