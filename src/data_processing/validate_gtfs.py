import pandas as pd

def validate_required_columns(df, table_name, required_cols):
    # raise error if table is missing columns
    missing = sorted(set(required_cols) - set(df.columns))
    if missing:
        names = ", ".join(missing)
        raise ValueError(
            f"{table_name}: requires {names}. "
        )

def validate_data(df):
    """
    Validate a DataFrame for missing values, drops na columns, checks for duplicates.

    Parameters:
    - df: DataFrame to validate.

    Returns:
    - DataFrame with dropped na columns.
    """
    df = df.dropna(axis=1, how="all")

    # Check for missing rows
    missing_values = df.isna().sum()

    if missing_values.any():
        print("Missing values found in columns:")
        print(missing_values)

    # Check for duplicate rows
    duplicate_ids = df.duplicated().sum()
    if duplicate_ids > 0:
        print(f"Found {duplicate_ids} duplicate rows.")

    return df

def compare_data(df1, df2, key_columns):
    """
    Compare two DataFrames based on specified key columns for unique rows and differences.

    Parameters:
    - df1: First DataFrame to compare.
    - df2: Second DataFrame to compare.
    - key_columns: List of column names to use as keys for comparison.

    """
    if (
        not isinstance(key_columns, list)
        or not key_columns
        or not set(key_columns).issubset(df1.columns)
        or not set(key_columns).issubset(df2.columns)
    ):
        raise ValueError("Invalid or missing key_columns.")

    set1 = set(df1[key_columns].itertuples(index=False, name=None))
    set2 = set(df2[key_columns].itertuples(index=False, name=None))
    only_in_df1 = set1 - set2
    only_in_df2 = set2 - set1
    if len(only_in_df1) > 0 or len(only_in_df2) > 0:
        print(f"Rows only in df1: {(only_in_df1)}")
        print(f"Rows only in df2: {(only_in_df2)}")
    else:
        print("No differences found")


if __name__ == "__main__":
    from load_gtfs import load_gtfs_file

    files = [
        "routes.txt",
        "trips.txt",
        "stops.txt",
        "stop_times.txt",
        "shapes.txt",
        "calendar.txt",
        "calendar_dates.txt",]

    dfs = {f.replace(".txt", ""): load_gtfs_file(f) for f in files}

    dfs = {name: validate_data(df) for name, df in dfs.items()}

    for name, df in dfs.items():
        print(f"\n--- {name} ---")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"Missing values: {df.isna().sum().sum()}")

    print("\nLoaded tables:", list(dfs.keys()))

    comparisons = [
        ("routes", "trips", ["route_id"]),
        ("trips", "stop_times", ["trip_id"]),
        ("stops", "stop_times", ["stop_id"]),
        ("trips", "shapes", ["shape_id"]),
        ("calendar", "calendar_dates", ["service_id"]),
        ("trips", "calendar", ["service_id"]),
    ]

    for name1, name2, keys in comparisons:
        compare_data(dfs[name1], dfs[name2], key_columns=keys)