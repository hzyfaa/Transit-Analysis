
"""
Validates GTFS data before processing.

Checks missing identifiers, invalid references,
duplicate records, and stop sequence consistency.
"""
import pandas as pd


# Required columns and unique keys for the GTFS tables used by the project
TABLE_SCHEMAS = {
    "routes": {
        "required_cols": ["route_id"],
        "key_cols": ["route_id"],
    },
    "trips": {
        "required_cols": ["trip_id", "route_id", "service_id"],
        "key_cols": ["trip_id"],
    },
    "stops": {
        "required_cols": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
        "key_cols": ["stop_id"],
    },
    "stop_times": {
        "required_cols": ["trip_id", "stop_id", "stop_sequence"],
        "key_cols": ["trip_id", "stop_sequence"],
    },
    "calendar": {
        "required_cols": [
            "service_id",
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
            "start_date",
            "end_date",
        ],
        "key_cols": ["service_id"],
    },
    "calendar_dates": {
        "required_cols": ["service_id", "date", "exception_type"],
        "key_cols": ["service_id", "date"],
    },
    "shapes": {
        "required_cols": [
            "shape_id",
            "shape_pt_lat",
            "shape_pt_lon",
            "shape_pt_sequence",
        ],
        "key_cols": ["shape_id", "shape_pt_sequence"],
    },
}

REQUIRED_TABLES = ["routes", "trips", "stops", "stop_times"]


def validate_required_columns(df, table_name, required_cols):
    # Raise error if table is missing columns
    missing = sorted(set(required_cols) - set(df.columns))
    if missing:
        names = ", ".join(missing)
        raise ValueError(
            f"{table_name}: requires {names}. "
        )


def validate_required_values(df, table_name, required_cols):
    # Check if requested columns exist
    validate_required_columns(df, table_name, required_cols)

    missing_counts = {}

    # Detect null values, empty strings, and strings with whitespace only
    for col in required_cols:
        values = df[col]
        blank = values.astype("string").str.strip().eq("").fillna(False)
        missing = values.isna() | blank
        count = int(missing.sum())

        if count > 0: missing_counts[col] = count

    # Report missing entries and each count
    if missing_counts:
        details = ', '.join(
            f"{col} ({count})"
            for col, count in missing_counts.items()
        )
        raise ValueError(f"{table_name}: missing {details}")


def validate_unique_keys(df, table_name, key_cols):
    # Reject rows that share a key intended to be unique
    if isinstance(key_cols, str):
        key_cols = [key_cols]
    if not key_cols:
        raise ValueError("At least one key column required")

    # Ensure required columns and values exist before looking for unique keys
    validate_required_values(df, table_name, key_cols)

    dup_mask = df.duplicated(subset=key_cols, keep=False)
    dup_count = int(dup_mask.sum())

    if dup_count > 0:
        key_names = ", ".join(key_cols)
        raise ValueError(f"{table_name}: {dup_count} rows share duplicate keys: {key_names}")


def check_foreign_key(parent_df, child_df, parent_key, child_key):
    """
    Check that each non-null child reference exists in the parent table.

    Parameters:
    - parent_df: Parent DataFrame.
    - child_df: Child DataFrame.
    - parent_key: Column name in parent_df to use as key.
    - child_key: Column name in child_df to use as key.
    """
    if (
        not isinstance(parent_key, str)
        or not isinstance(child_key, str)
        or parent_key not in parent_df.columns
        or child_key not in child_df.columns
    ):
        raise ValueError("Invalid or missing key columns.")

    parent_ids = parent_df[parent_key].dropna().unique()
    child_ids = child_df[child_key].dropna().unique()
    missing_ids = child_ids[~pd.Series(child_ids).isin(parent_ids)]

    if len(missing_ids) > 0:
        examples = ", ".join(str(value) for value in missing_ids[:10])
        raise ValueError(
            f"{child_key}: {len(missing_ids)} unknown referenced IDs "
            f"Examples: {examples}"
        )

    print(f"All {child_key} references are valid.")


def validate_service_references(dfs):
    """Check that each trip references a service defined in a calendar"""
    calendar_names = [
        name
        for name in ("calendar", "calendar_dates")
        if name in dfs
    ]

    if not calendar_names:
        raise ValueError("At least one service calendar is required.")

    validate_required_values(
        dfs["trips"], "trips.txt", ["service_id"]
    )

    for name in calendar_names:
        validate_required_values(
            dfs[name], f"{name}.txt", ["service_id"]
        )

    service_ids = pd.concat(
        [dfs[name]["service_id"] for name in calendar_names],
        ignore_index=True,
    ).drop_duplicates()

    services = pd.DataFrame({"service_id": service_ids})

    check_foreign_key(
        services, dfs["trips"], "service_id", "service_id"
    )


def validate_data(df, table_name, required_cols, key_cols):
    """
    Validate a DataFrame for required values, columns, and duplicates.

    Parameters:
    - df: DataFrame to validate.

    Returns:
    - unchanged DataFrame.
    """
    validate_required_values(df, table_name, required_cols)
    validate_unique_keys(df, table_name, key_cols)

    return df


def validate_integer_column(df, table_name, column, allowed=None):
    """Check nonnegative whole numbers and optional allowed values"""
    validate_required_values(df, table_name, [column])
    values = pd.to_numeric(df[column], errors="coerce")
    invalid = values.isna() | values.lt(0) | values.mod(1).ne(0)

    if allowed is not None:
        invalid = invalid | ~values.isin(allowed)

    if invalid.any():
        raise ValueError(
            f"{table_name}: invalid values in {column} "
            f"({int(invalid.sum())} rows)"
        )


def validate_date_column(df, table_name, column):
    """Check YYYYMMDD dates and return parsed dates without changing input."""
    validate_required_values(df, table_name, [column])

    text = df[column].astype("string")
    correct_format = text.str.fullmatch(r"[0-9]{8}").fillna(False)
    dates = pd.to_datetime(text, format="%Y%m%d", errors="coerce")

    if (~correct_format | dates.isna()).any():
        raise ValueError(f"{table_name}: invalid values in {column}")

    return dates


def validate_schedule_values(dfs):
    """Validate values needed for trip selection and stop ordering"""
    validate_integer_column(
        dfs["stop_times"], "stop_times.txt", "stop_sequence"
    )

    if "calendar" in dfs:
        calendar = dfs["calendar"]

        weekdays = [
            "monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday",
        ]

        for day in weekdays:
            validate_integer_column(
                calendar, "calendar.txt", day, allowed=[0, 1]
            )

        start = validate_date_column(
            calendar, "calendar.txt", "start_date"
        )
        end = validate_date_column(
            calendar, "calendar.txt", "end_date"
        )

        if (start > end).any():
            raise ValueError("calendar.txt: start_date is after end_date")

    if "calendar_dates" in dfs:
        exceptions = dfs["calendar_dates"]
        validate_date_column(exceptions, "calendar_dates.txt", "date")
        validate_integer_column(
            exceptions,
            "calendar_dates.txt",
            "exception_type",
            allowed=[1, 2],
        )


def validate_stop_coordinates(df):
    """Check that stop coordinates are numeric and within valid ranges."""
    validate_required_values(
        df, "stops.txt", ["stop_lat", "stop_lon"]
    )

    lat = pd.to_numeric(df["stop_lat"], errors="coerce")
    lon = pd.to_numeric(df["stop_lon"], errors="coerce")

    invalid_lat = ~lat.between(-90, 90)
    invalid_lon = ~lon.between(-180, 180)

    if invalid_lat.any():
        raise ValueError(
            f"stops.txt: invalid stop_lat values ({int(invalid_lat.sum())} rows)"
        )

    if invalid_lon.any():
        raise ValueError(
            f"stops.txt: invalid stop_lon values ({int(invalid_lon.sum())} rows)"
        )


def validate_gtfs_dataset(dfs):
    """
    Validate all GTFS tables needed by the transit network pipeline.

    Inputs:
        dfs: Dictionary mapping GTFS table names to their DataFrames.

    Returns:
        dfs: The original dictionary, unchanged, if all checks pass.
    """
    if not isinstance(dfs, dict):
        raise TypeError("GTFS dataset must be a dictionary of DataFrames.")

    # Check that the core project tables are present
    missing_tables = [
        name for name in REQUIRED_TABLES
        if name not in dfs
    ]

    if missing_tables:
        raise ValueError(
            f"Missing required GTFS tables: {', '.join(missing_tables)}"
        )

    # At least one service calendar must be available
    if "calendar" not in dfs and "calendar_dates" not in dfs:
        raise ValueError("At least one service calendar is required.")

    # Validate required columns, values, and unique keys in each available table
    for name, schema in TABLE_SCHEMAS.items():
        if name in dfs:
            validate_data(
                dfs[name],
                table_name=f"{name}.txt",
                required_cols=schema["required_cols"],
                key_cols=schema["key_cols"],
            )

    # Check relationships between the core GTFS tables
    check_foreign_key(
        dfs["routes"], dfs["trips"], "route_id", "route_id"
    )
    check_foreign_key(
        dfs["trips"], dfs["stop_times"], "trip_id", "trip_id"
    )
    check_foreign_key(
        dfs["stops"], dfs["stop_times"], "stop_id", "stop_id"
    )

    # Shapes are optional unless trips actually reference them
    if "shape_id" in dfs["trips"].columns:
        shape_ids = dfs["trips"]["shape_id"].astype("string").str.strip()
        has_shape_references = (
            dfs["trips"]["shape_id"].notna() & shape_ids.ne("")
        )

        if has_shape_references.any():
            if "shapes" not in dfs:
                raise ValueError(
                    "trips.txt references shapes, but shapes.txt is missing."
                )

            check_foreign_key(
                dfs["shapes"],
                dfs["trips"].loc[has_shape_references],
                "shape_id",
                "shape_id",
            )

    validate_service_references(dfs)
    validate_schedule_values(dfs)
    validate_stop_coordinates(dfs["stops"])

    return dfs


if __name__ == "__main__":
    import argparse

    # Support running this file directly or as a package module
    try:
        from .load_gtfs import DATA_DIR, load_gtfs_dataset
    except ImportError:
        from load_gtfs import DATA_DIR, load_gtfs_dataset

    parser = argparse.ArgumentParser(description="Validate GTFS tables.")
    parser.add_argument("--data-dir", type=str, default=DATA_DIR)
    args = parser.parse_args()

    # Load and validate the complete dataset
    dfs = load_gtfs_dataset(args.data_dir)
    validate_gtfs_dataset(dfs)

    for name, df in dfs.items():
        print(f"{name}.txt: table checks passed")
        print(f"Shape: {df.shape}")
        print(f"Missing values: {df.isna().sum().sum()}")

    print("\nGTFS dataset validation passed.")
