
"""
Loads GTFS text files into Pandas DataFrames.

Provides functions for reading individual files and
loading the required files from a dataset directory.
"""

from pathlib import Path

import pandas as pd

if "__file__" in globals():
    PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
else:
    PROJECT_ROOT = Path.cwd()

DATA_DIR = PROJECT_ROOT / "data" / "raw" / "CT_GTFS"

REQUIRED_FILES = [
    "routes.txt",
    "stops.txt",
    "trips.txt",
    "stop_times.txt",
]

SERVICE_CALENDAR_FILES = ["calendar.txt", "calendar_dates.txt"]


def load_gtfs_file(filename, data_dir=DATA_DIR):
    """Load a GTFS text file into a DataFrame."""
    filepath = Path(data_dir) / filename

    # Checks if path points to file
    if not filepath.is_file():
        raise FileNotFoundError(f"GTFS FILE NOT FOUND: {filepath}")

    # Read column names without loading rows
    cols = pd.read_csv(filepath, nrows=0, encoding="utf-8-sig").columns

    # Identifiers retain original text values
    identifiers = {}

    for col in cols:
        if col.endswith("_id") or col in ["parent_station", "block_id", "stop_code"]:
            identifiers[col] = "string"

    # Interpret empty fields as missing values
    return pd.read_csv(
        filepath,
        dtype=identifiers,
        encoding="utf-8-sig",
        na_values=[""],
        keep_default_na=False,
        low_memory=False,
    )


def load_gtfs_dataset(data_dir=DATA_DIR):
    """
    Load all GTFS text files from a dataset directory.

    Inputs:
        data_dir: Directory containing the GTFS dataset.

    Returns:
        gtfs_data: Dictionary mapping table names to their DataFrames.
    """
    data_dir = Path(data_dir)

    if not data_dir.is_dir():
        raise NotADirectoryError(f"GTFS directory not found: {data_dir}")

    # Check that the required project files exist
    missing_files = [
        filename for filename in REQUIRED_FILES
        if not (data_dir / filename).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Missing required GTFS files: {', '.join(missing_files)}"
        )

    # At least one service calendar file must be available
    if not any(
        (data_dir / filename).is_file()
        for filename in SERVICE_CALENDAR_FILES
    ):
        raise FileNotFoundError(
            "At least one service calendar file is required "
            "(calendar.txt or calendar_dates.txt)."
        )

    # Load every GTFS text file found in the directory
    gtfs_data = {}

    for filepath in sorted(data_dir.glob("*.txt")):
        table_name = filepath.stem
        gtfs_data[table_name] = load_gtfs_file(
            filepath.name, data_dir=data_dir
        )

    return gtfs_data


def inspect_dataset(data_dir=DATA_DIR):
    """Print basic information about the available GTFS tables."""
    data_dir = Path(data_dir)
    files = sorted(data_dir.glob("*.txt"))

    if not data_dir.is_dir() or not files:
        raise FileNotFoundError(f"No GTFS files found in: {data_dir}")

    for filepath in files:
        df = load_gtfs_file(filepath.name, data_dir=data_dir)

        print(f"\n--- {filepath.name} ---")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"Column types:\n{df.dtypes}")
        print(f"Missing values: {df.isna().sum().sum()}")


if __name__ == "__main__":
    inspect_dataset()
