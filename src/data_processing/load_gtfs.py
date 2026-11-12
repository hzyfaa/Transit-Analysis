
from pathlib import Path
import pandas as pd

if "__file__" in globals():
    PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
else:
    PROJECT_ROOT = Path.cwd()

DATA_DIR = PROJECT_ROOT / "data" / "raw" / "CT_GTFS"

def load_gtfs_file(filename):
    """Load a GTFS text file into a DataFrame."""
    filepath = DATA_DIR / filename

    if not filepath.exists():
        raise FileNotFoundError(filepath)

    return pd.read_csv(filepath)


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