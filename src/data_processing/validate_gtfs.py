"""
Validates GTFS data before processing.

Checks missing identifiers, invalid references,
duplicate records, and stop sequence consistency.
"""
import pandas as pd

def validate_required_columns(df, table_name, required_cols):
    # raise error if table is missing columns
    missing = sorted(set(required_cols) - set(df.columns))
    if missing:
        names = ", ".join(missing)
        raise ValueError(
            f"{table_name}: requires {names}. "
        )

def validate_required_values(df, table_name, required_cols):
    # check if requested columns exist
    validate_required_columns(df, table_name, required_cols)

    missing_counts = {}

    # detect null values, empty strings, and strings with whitespace only
    for col in required_cols:
        values = df[col]
        blank = values.astype("string").str.strip().eq("").fillna(False)
        missing = values.isna() | blank
        count = int(missing.sum())

        if count > 0: missing_counts[col] = count

    # report missing entries and each count
    if missing_counts:
        details = ', '.join(
            f"{col} ({count})"
            for col, count in missing_counts.items()
        )
        raise ValueError(f"{table_name}: missing {details}")

def validate_unique_keys(df, table_name, key_cols):
    # reject rows that share a key intended to be unique
    if isinstance(key_cols, str):
        key_cols = [key_cols]
    if not key_cols:
        raise ValueError("At least one key column required")

    # ensure required columns and values exist before looking for unique keys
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

if __name__ == "__main__":
    from load_gtfs import load_gtfs_file

    files = [
        "routes.txt",
        "trips.txt",
        "stops.txt",
        "stop_times.txt",
        "shapes.txt",
        "calendar.txt",
        "calendar_dates.txt"
    ]

    dfs = {f.replace(".txt", ""): load_gtfs_file(f) for f in files}

    df_ids = {
        "routes": "route_id",
        "trips": "trip_id",
        "stops": "stop_id",
        "stop_times": ["trip_id", "stop_sequence"],
        "shapes": ["shape_id", "shape_pt_sequence"],
        "calendar": "service_id",
        "calendar_dates": ["service_id", "date"]
        }

    required_columns = {
        "routes": ["route_id"],
        "trips": ["trip_id", "route_id", "service_id"],
        "stops": ["stop_id"],
        "stop_times": ["trip_id", "stop_id", "stop_sequence"],
        "shapes": ["shape_id", "shape_pt_sequence"],
        "calendar": [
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
        "calendar_dates": ["service_id", "date", "exception_type"]
    }

    for name, df in dfs.items():
        validate_data(
            df,
            table_name=f"{name}.txt",
            required_cols=required_columns[name],
            key_cols=df_ids[name],
        )
        print(f"{name}.txt: table checks passed")

    for name, df in dfs.items():
        print(f"\n--- {name} ---")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"Missing values: {df.isna().sum().sum()}")

    print("\nLoaded tables:", list(dfs.keys()))

    foreign_key_check = [
        ("routes", "trips", "route_id", "route_id"),
        ("trips", "stop_times", "trip_id", "trip_id"),
        ("stops", "stop_times", "stop_id", "stop_id"),
        ("shapes", "trips", "shape_id", "shape_id"),
    ]
 
    for name1, name2, key1, key2 in foreign_key_check:
        check_foreign_key(dfs[name1], dfs[name2], parent_key=key1, child_key=key2)

    service_ids = pd.concat([
        dfs["calendar"]["service_id"], 
        dfs["calendar_dates"]["service_id"]
    ]).dropna().unique()