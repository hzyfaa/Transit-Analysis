"""
Run scalability experiments on progressively larger Calgary Transit workloads.
"""

from pathlib import Path
import matplotlib.pyplot as plt

from data_processing.load_gtfs import load_gtfs_file, DATA_DIR
from data_processing.service_calendar import (
    get_active_service_ids,
    filter_active_trips,
)
from experiments.scalability import generate_workloads, run_scalability_experiments
from visualization.scalability import plot_scalability


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "outputs" / "results"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"

SERVICE_DATE = "2026-11-09"
TRIP_FRACTIONS = [0.1, 0.25, 0.5, 0.75, 1.0]
RANDOM_SEED = 42


def main():
    print("Loading GTFS dataset...")

    calendar = load_gtfs_file("calendar.txt")
    exceptions = load_gtfs_file("calendar_dates.txt")
    trips = load_gtfs_file("trips.txt")
    stop_times = load_gtfs_file("stop_times.txt")
    stops = load_gtfs_file("stops.txt")

    print(f"Dataset: {DATA_DIR}")
    print(f"Service date: {SERVICE_DATE}")

    active_services = get_active_service_ids(
        calendar,
        exceptions,
        SERVICE_DATE,
    )

    active_trips = filter_active_trips(trips, active_services)

    active_stop_times = stop_times.loc[
        stop_times["trip_id"].isin(active_trips["trip_id"])
    ].copy()

    active_stops = stops.loc[
        stops["stop_id"].isin(active_stop_times["stop_id"])
    ].copy()

    print(f"Active trips: {len(active_trips):,}")
    print(f"Active stop-time records: {len(active_stop_times):,}")
    print(f"Active stops: {len(active_stops):,}")

    print("\nGenerating workloads...")

    workloads = generate_workloads(
        active_stop_times,
        active_trips,
        TRIP_FRACTIONS,
        seed=RANDOM_SEED,
    )

    print("\nRunning scalability experiments...")

    results = run_scalability_experiments(
        workloads,
        active_stops,
    )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    results_path = RESULTS_DIR / "scalability_results.csv"
    results.to_csv(results_path, index=False)

    figure_path = FIGURES_DIR / "scalability_plot.png"
    fig = plot_scalability(results, output_path=figure_path)
    plt.close(fig)

    print("\nScalability results:")
    print(results.to_string(index=False))

    print(f"\nResults saved to: {results_path.resolve()}")
    print(f"Plot saved to: {figure_path.resolve()}")


if __name__ == "__main__":
    main()