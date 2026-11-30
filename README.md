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
| Graph construction | Construct a directed network from the prepared stops and connections. | Implemented |
| Centrality analysis | Rank stops using degree, weighted degree, betweenness, and PageRank. | Implemented |
| Ranking evaluation | Compare centrality rankings using Kendall’s tau-b and top-k overlap. | Implemented for centrality pairs (approximation experiments pending) |
| Connectivity experiments | Measure changes in connectivity following targeted and random removals. | Implemented |
| Scalability benchmarking | Measure runtime and memory usage as schedule workloads and graph sizes increase. | Planned |
| Visualization and reporting | Present rankings, connectivity results, and computational performance. | Planned |

The main command currently prepares graph inputs, constructs the directed graph, and calculates four stop rankings. Use `--skip-analysis` to run data preparation only.
Centrality calculations use NetworkX, with project code preparing inputs and organizing results. Betweenness uses unweighted shortest paths, and PageRank ignores scheduled frequency. Weighted degree uses the `frequency` edge attribute.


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

`ranking_comparisons.csv` contains all six pairs of centrality measures,
including the number of stops, selected k, Kendall’s tau-b, and top-k
overlap. Tau-b compares scores across all stops while accounting for
ties. Top-k overlap is the proportion of shared stops in the two
top-k selections.

Use `--top-k` to select k (default: 50). Ties at the selection boundary
are broken by ascending string stop ID. Undefined correlations are
saved as `NaN`. The comparison table is also printed to the terminal.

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

OVapi is supported by the shared data-preparation and graph-construction functions. Degree, weighted degree, PageRank, and sampled betweenness have also been checked on this snapshot.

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

## 4. Generate graph inputs only

The following commands use November 9, 2026, which is covered by both
project snapshots.

The `--skip-analysis` option stops after data preparation, without constructing the NetworkX graph or calculating rankings.

Calgary:

```bash
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-dir data/processed/calgary --skip-analysis
```

OVapi:

```bash
uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-11-09 --output-dir data/processed/ovapi --skip-analysis
```

Each command creates a `2026-11-09` subfolder inside the specified
output directory containing:

| File | Contents |
|---|---|
| `nodes.csv` | Stops visited by active trips, including identifiers, names, and coordinates. |
| `trip_connections.csv` | Individual directed traversals between consecutive stops on active trips. |
| `aggregated_edges.csv` | Unique directed connections with scheduled traversal frequency and distinct route count. |

Frequency measures scheduled traversals, not passenger demand.

With `--skip-analysis`, omitting `--output-dir` displays preparation counts without saving files. Repeating a run with the same output directory and date replaces those output files.

## 5. Calculate and save rankings

Without `--skip-analysis`, the main command prepares the data, builds the graph, and calculates:

- Degree: incoming, outgoing, and total connection counts.
- Weighted degree: incoming, outgoing, and total scheduled traversal frequencies.
- Exact betweenness: normalized scores based on shortest paths with the fewest edges.
- PageRank: unweighted scores using a damping factor of 0.85.

For Calgary:

```bash
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --results-dir outputs/results/calgary
```

The command prints the five highest-ranked stops for each measure and saves:

```text
outputs/results/calgary/2026-11-09/
├── degree.csv
├── weighted_degree.csv
├── betweenness.csv
└── pagerank.csv
```

Each file includes stop IDs, stop names, and the corresponding scores. Rankings are ordered by descending score, with stop ID used to order ties.

The `--output-dir` and `--results-dir` options control separate outputs:

| Option | Purpose |
|---|---|
| `--output-dir` | Save prepared node and connection tables. |
| `--results-dir` | Save calculated ranking tables. |
| `--skip-analysis` | Stop after data preparation. No rankings are calculated or saved. |
| `--top-k` | Number of stops in each top-k selection. Defaults to 50 (must be between 1 and the number of active stops). |

Both output-directory options can be supplied in the same command. Omitting `--results-dir` still calculates and prints rankings but does not save ranking CSV files.

Use separate results directories for different datasets. Repeating a run with the same results directory and date replaces the ranking files.

The main command currently always uses exact betweenness when analysis is enabled. Full exact betweenness on OVapi has not yet been validated as part of the project workflow. Use the data-preparation-only command for its initial setup. Sampled-betweenness experiments can be run separately using the command below.

## 6. Evaluate approximate betweenness

Use prepared graph inputs and exact betweenness scores from the same
dataset snapshot and service date.

```bash
uv run --locked python src/run_approximation.py --graph-input-dir data/processed/calgary/2026-11-09 --exact-ranking outputs/results/calgary/2026-11-09/betweenness.csv --output-file outputs/results/calgary/2026-11-09/approximation.csv --sample-sizes 50 100 250 500 --seeds 0 1 2 --top-k 50
```
This produces one row per sample-size/seed combination, recording
Kendall’s tau-b, top-k overlap, graph size, sample fraction, and elapsed
approximation time.

* `--sample-sizes` controls the number of source stops sampled.
* `--top-k` controls how many highest-ranked stops are compared.
* Fixed seeds support reproducible sampled results for the same graph
construction and software environment.

Timing includes approximate-betweenness calculation and ranking-table
construction. It excludes data loading, graph construction, exact
betweenness calculation, and ranking comparison. Memory usage is not
measured here.

## 7. Run connectivity experiments

Use prepared graph inputs and the saved ranking tables from the same
dataset snapshot and service date.

```bash
uv run --locked python src/run_connectivity.py --graph-input-dir data/processed/calgary/2026-11-09 --rankings-dir outputs/results/calgary/2026-11-09 --output-dir outputs/results/calgary/2026-11-09 --removal-percentages 0 1 2 5 10 20 --trials 20 --seed 0
```

For each ranking, the highest-ranked stops are removed (rankings are fixed
from the original graph and are not recalculated). The same numbers of
randomly selected stops are removed as a baseline. After each removal, the
size of the largest strongly connected component (SCC) is recorded.

* `--removal-percentages` controls how many stops are removed
  (default: 0 1 2 5 10 20).
* `--trials` sets the number of random-removal trials (default: 20).
* `--seed` sets the first random seed. Trial t uses seed + t, so results can
  be reproduced.
* `--measures` selects the rankings used for targeted removals (default:
  degree, weighted_degree, betweenness, pagerank). Each needs a
  `<name>.csv` file in `--rankings-dir`.

The command saves:

| File | Contents |
|---|---|
| `connectivity.csv` | One row per method, removal fraction, and trial, including the seed, the largest SCC size, and `retained_fraction`. |
| `connectivity_summary.csv` | The average, spread (standard deviation), minimum, and maximum `retained_fraction` for each method and removal fraction. |

`retained_fraction` is the largest SCC after removal divided by the largest
SCC of the original graph. Ranking-based removals are deterministic, so they
have a single trial and no spread. Ties in a ranking are broken by ascending
string stop ID, which means that the stops removed from a large group of
tied scores (common with degree) are chosen by stop ID rather than importance.
