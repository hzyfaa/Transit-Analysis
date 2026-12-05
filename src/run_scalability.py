"""Run scalability experiments on growing workloads of one service date."""

import argparse
from pathlib import Path
from time import perf_counter

import pandas as pd

from benchmarking.benchmark import BYTES_PER_MB, measure_performance
from data_processing.load_gtfs import DATA_DIR
from experiments.scalability import (
    generate_workloads,
    load_active_schedule,
    run_scalability_experiments,
)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Measure runtime and memory as the schedule workload grows."
    )
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--date", required=True, help="Service date (YYYY-MM-DD).")
    parser.add_argument(
        "--dataset-name",
        help="Label stored in the results (default: the dataset folder name)."
    )
    parser.add_argument("--output-file", type=Path, required=True)
    parser.add_argument(
        "--fractions",
        type=float,
        nargs="+",
        default=[0.1, 0.25, 0.5, 0.75, 1.0],
        help="Fraction of the trips (or routes) in each workload."
    )
    parser.add_argument(
        "--select-by",
        choices=["trips", "routes"],
        default="trips",
        help="Sample trips, or whole routes with all of their trips."
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=3,
        help="How many times each stage is run (default: 3)."
    )
    parser.add_argument(
        "--exact-runs",
        type=int,
        default=1,
        help="How many times exact betweenness is run (default: 1)."
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--betweenness-sample-size",
        type=int,
        default=100,
        help="Source stops used for approximate betweenness (default: 100)."
    )
    parser.add_argument(
        "--exact-betweenness-max-nodes",
        type=int,
        default=10000,
        help="Skip exact betweenness above this many stops (default: 10000)."
    )
    parser.add_argument(
        "--max-seconds",
        type=float,
        help="Mark stages that take longer than this."
    )
    parser.add_argument(
        "--max-memory-mb",
        type=float,
        help="Mark stages that use more peak memory than this."
    )
    args = parser.parse_args(argv)

    dataset_name = args.dataset_name or args.data_dir.name

    # reading the GTFS files happens once, before the workloads, so it is timed separately
    (trips, stop_times, stops), loading = measure_performance(
        load_active_schedule, args.data_dir, args.date, runs=1
    )

    print(f"Dataset: {dataset_name}")
    print(f"Service date: {args.date}")
    print(f"Active trips: {len(trips):,}")
    print(f"Schedule records (stop times): {len(stop_times):,}")
    print(f"Workloads: {sorted(args.fractions)} of the {args.select_by}")
    print(
        f"Loading the GTFS files took {loading['median_seconds']:.1f} s "
        f"(process peak {loading['peak_memory_mb']:,.0f} MB)"
    )

    tables = []
    start = perf_counter()
    fractions = sorted(args.fractions)

    for number, fraction in enumerate(fractions, start=1):
        print(f"\nWorkload {number} of {len(fractions)} ({fraction} of the {args.select_by})")

        # one workload at a time uses less memory on big datasets
        # the same seed always picks the same trips or routes
        workloads = generate_workloads(
            stop_times,
            trips,
            [fraction],
            seed=args.seed,
            select_by=args.select_by
        )

        tables.append(run_scalability_experiments(
            workloads,
            stops,
            dataset_name=dataset_name,
            runs=args.runs,
            betweenness_sample_size=args.betweenness_sample_size,
            seed=args.seed,
            exact_betweenness_max_nodes=args.exact_betweenness_max_nodes,
            max_seconds=args.max_seconds,
            max_memory_mb=args.max_memory_mb,
            show_progress=True,
            exact_runs=args.exact_runs
        ))

        minutes = (perf_counter() - start) / 60
        print(f"Finished workload {number} of {len(fractions)}, {minutes:.1f} minutes so far")

    df_scalability = pd.concat(tables, ignore_index=True)

    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    df_scalability.to_csv(args.output_file, index=False)

    print(df_scalability[[
        "workload_size",
        "n_stop_times",
        "n_nodes",
        "n_edges",
        "stage",
        "status",
        "median_seconds",
        "peak_memory_mb",
    ]].round(3).to_string(index=False))
    print(f"Saved scalability results to: {args.output_file.resolve()}")

    # the files load_active_schedule reads, so the loading cost can be related to input size
    loaded_files = ["calendar.txt", "calendar_dates.txt", "trips.txt", "stop_times.txt", "stops.txt"]
    input_mb = sum(
        (args.data_dir / name).stat().st_size
        for name in loaded_files
        if (args.data_dir / name).is_file()
    ) / BYTES_PER_MB

    df_loading = pd.DataFrame([{
        "dataset": dataset_name,
        "service_date": args.date,
        "stage": "load_gtfs",
        "input_mb": input_mb,
        "n_active_trips": len(trips),
        "n_active_stop_times": len(stop_times),
        **loading,
    }])

    loading_file = args.output_file.with_name(f"{args.output_file.stem}_loading.csv")
    df_loading.to_csv(loading_file, index=False)
    print(f"Saved loading measurement to: {loading_file.resolve()}")


if __name__ == "__main__":
    main()
