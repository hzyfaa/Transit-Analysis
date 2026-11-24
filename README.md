# Transit Analysis - ENSF 612

Graph-based analysis of Calgary Transit’s scheduled network, focusing on stop importance, connectivity, and computational scalability. A Netherlands GTFS dataset from OVapi provides an additional, larger workload for scalability experiments.

The project examines published scheduled connections. It does not estimate passenger demand or predict the operational consequences of service disruptions.

## Pipeline overview

The project is organized into stages that transform GTFS schedules into graph inputs, analyze network structure, and evaluate computational performance. This overview will be updated as each stage is implemented.

| Stage | Purpose | Status |
|---|---|---|
| Data loading and validation | Load GTFS tables, preserve identifiers, and check required fields, relationships, and schedule values. | Implemented |
| Service-date selection | Identify services and trips operating on a selected date. | Implemented |
| Connection preparation | Build consecutive stop connections, aggregate scheduled frequencies, and export graph input tables. | Implemented |
| Graph construction | Construct a directed network from the prepared stops and connections. | Planned |
| Centrality analysis | Rank stops using degree, weighted degree, betweenness, and PageRank. | Planned |
| Ranking evaluation | Compare centrality rankings and assess agreement between exact and approximate results. | Planned |
| Connectivity experiments | Measure changes in connectivity following targeted and random removals. | Planned |
| Scalability benchmarking | Measure runtime and memory usage as schedule workloads and graph sizes increase. | Planned |
| Visualization and reporting | Present rankings, connectivity results, and computational performance. | Planned |

## Structure

The following shows the main project directories and files. Local environments, caches, and auxiliary data folders are omitted.

```text
Transit-Analysis/
├── data/
│   ├── raw/
│   │   ├── CT_GTFS/                # Calgary GTFS snapshot included in Git
│   │   └── OVAPI_GTFS/             # Separately obtained OVapi snapshot (ignored by Git, read below)
│   └── processed/
│       ├── calgary/               # Generated date-specific Calgary tables
│       └── ovapi/                 # Generated date-specific OVapi tables
├── src/
│   ├── main.py                    # Entry point
│   ├── data_processing/
│   │   ├── load_gtfs.py           # GTFS table loading
│   │   ├── validate_gtfs.py       # Project-specific validation checks
│   │   ├── service_calendar.py    # Active-service and trip selection
│   │   └── build_connections.py   # Stop connections and frequency aggregation
│   ├── graph/                     # Directed graph construction
│   ├── algorithms/                # Degree, betweenness, and PageRank
│   ├── evaluation/                # Ranking comparisons
│   ├── experiments/               # Connectivity, approximation, and scalability
│   ├── benchmarking/              # Runtime and memory measurement
│   └── visualization/             # Plots for analysis and experiment results
├── tests/                         # Automated tests
├── outputs/
│   ├── figures/                   # Location for analysis figures
│   └── results/                   # Location for analysis results
├── .gitignore                     # Files and directories excluded from Git
├── .python-version                # Project Python version
├── pyproject.toml                 # Dependencies and project configuration
├── uv.lock                        # Locked dependency versions
└── README.md
```

The date-specific tables under `data/processed/calgary/` and `data/processed/ovapi/` are generated locally and excluded from Git.

## 1. Set up the project

Install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/), then clone the repository:

```bash
git clone https://github.com/hzyfaa/Transit-Analysis.git
cd Transit-Analysis
```

Run all commands below from the repository root directory.

Install the project dependencies:

```bash
uv sync --locked
```

The project selects Python 3.13 through `.python-version`. uv manages the local `.venv` environment and installs the dependency versions recorded in `uv.lock`. Using `uv run` executes commands within that environment without requiring manual activation.

Check that the tests pass:

```bash
uv run --locked python -m pytest -q
```

## 2. Prepare the datasets

### Calgary Transit

The Calgary snapshot is included in the repository under:

```text
data/raw/CT_GTFS/
```

It originates from the [City of Calgary’s transit scheduling dataset](https://data.calgary.ca/Transportation-Transit/Calgary-Transit-Scheduling-Data/npk7-z3bj).

Use the committed snapshot when reproducing the team’s results. Replacing it with a newer download may change service dates and outputs.

### OVapi dataset

The OVapi dataset is excluded from Git (file size is too large) and must be obtained separately.

Use the team’s retained `NL-20261109.gtfs.zip` snapshot from
[OVapi](https://gtfs.ovapi.nl/nl/), identified by feed version `9674`.
Using a newer snapshot may produce different results.

Extract the text files directly into:

```text
data/raw/OVAPI_GTFS/
```

For example, `stops.txt` must be located at
`data/raw/OVAPI_GTFS/stops.txt`, without an additional nested folder.

This snapshot uses `calendar_dates.txt` without `calendar.txt`.
The project supports this arrangement.

## 3. Validate the datasets

Run validation before processing a new or changed dataset.

Calgary:

```bash
uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/CT_GTFS
```

OVapi:

```bash
uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/OVAPI_GTFS
```

These checks validate the requirements of this project, rather than
every requirement of the GTFS specification. Validation is a separate
step and is not automatically run by the main pipeline.

## 4. Generate graph inputs

The following commands use November 9, 2026, which is covered by both
project snapshots.

Calgary:

```bash
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-dir data/processed/calgary
```

OVapi:

```bash
uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-11-09 --output-dir data/processed/ovapi
```

Each command creates a `2026-11-09` subfolder inside the specified
output directory containing:

| File | Contents |
|---|---|
| `nodes.csv` | Stops visited by active trips, including identifiers, names, and coordinates. |
| `trip_connections.csv` | Individual directed traversals between consecutive stops on active trips. |
| `aggregated_edges.csv` | Unique directed connections with scheduled traversal frequency and distinct route count. |

Frequency measures scheduled traversals, not passenger demand.

Omitting `--output-dir` displays summary counts without saving files.
Repeating a run with the same output directory and date replaces
those output files.