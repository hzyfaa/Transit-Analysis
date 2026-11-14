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

def load_gtfs_file(filename, data_dir=DATA_DIR):
    """Load a GTFS text file into a DataFrame."""
    filepath = Path(data_dir) / filename

    # checks if path points to file
    if not filepath.is_file():
        raise FileNotFoundError(f"GTFS FILE NOT FOUND: {filepath}")

    # read col names without loading rows
    cols = pd.read_csv(filepath, nrows=0).columns

    # identifiers retain original text values
    identifiers = {}

    for col in cols:
        if col.endswith("_id") or col == "parent_station":
            identifiers[col] = "string"

    # interpret empty fields as missing values
    return pd.read_csv(filepath, dtype=identifiers, na_values="", keep_default_na=False)

def load_gtfs_dataset(data_dir):
    """
    Inputs:
        data_dir: Directory containing the complete GTFS dataset.

    Returns:
        gtfs_data: Dictionary mapping GTFS filenames to their DataFrames.
    """

def inspect_dataset():
    files = [
        "routes.txt",
        "stops.txt",
        "trips.txt",
        "stop_times.txt",
        "calendar.txt",
        "calendar_dates.txt",
        "shapes.txt",
    ]

    for filename in files:
        df = load_gtfs_file(filename)

        print(f"\n--- {filename} ---")
        print(f"Shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"Column types:\n{df.dtypes}")
        print(f"Missing values: {df.isna().sum().sum()}")


if __name__ == "__main__":
    inspect_dataset()

# CSV_DIR = PROJECT_ROOT / "data" / "raw" / "csv_gtfs"

# # Create the output folder if it doesn't exist yet
# CSV_DIR.mkdir(parents=True, exist_ok=True)

# for txt_file in DATA_DIR.glob("*.txt"):
#     df = pd.read_csv(txt_file)
#     csv_path = CSV_DIR / f"{txt_file.stem}.csv"
#     df.to_csv(csv_path, index=False)
#     print(f"Saved: {csv_path.name}")