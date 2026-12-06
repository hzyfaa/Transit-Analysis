# Transit Analysis - ENSF 612

Graph-based analysis of Calgary Transit’s scheduled network, focusing on stop importance, connectivity, and computational scalability. A Netherlands GTFS dataset from OVapi provides an additional, larger workload for scalability experiments.

The project examines published scheduled connections. It does not estimate passenger demand or predict the operational consequences of service disruptions.

## Pipeline overview

The project is organized into stages that transform GTFS schedules into graph inputs, analyze network structure, and evaluate computational performance.

| Stage | Purpose | Status |
|---|---|---|
| Data loading and validation | Load GTFS tables, preserve identifiers, and check required fields, relationships, and schedule values. | Implemented |
| Service-date selection | Identify services and trips operating on a selected date. | Implemented |
| Connection preparation | Build consecutive stop connections, aggregate scheduled frequencies, and export graph input tables. | Implemented |
| Graph construction | Construct a directed network from the prepared stops and connections. | Implemented |
| Centrality analysis | Rank stops using degree, weighted degree, betweenness, and PageRank. | Implemented |
| Ranking evaluation | Compare centrality rankings using Kendall’s tau-b and top-k overlap. | Implemented |
| Connectivity experiments | Measure changes in connectivity following targeted and random removals. | Implemented |
| Scalability benchmarking | Measure runtime and memory usage as schedule workloads and graph sizes increase. | Implemented |
| Visualization and reporting | Present rankings, maps, connectivity results, and computational performance. | Implemented |

The main command prepares graph inputs, constructs the directed graph, and calculates four stop rankings (a fifth, distance-based betweenness, with `--distance-weight`). Use `--skip-analysis` to run data preparation only.
Centrality calculations use NetworkX, with project code preparing inputs and organizing results. Betweenness uses unweighted shortest paths by default (distances are optional, see section 9), and PageRank ignores scheduled frequency. Weighted degree uses the `frequency` edge attribute.

## Requirements

- Python 3.13, selected automatically through `.python-version`.
- [uv](https://docs.astral.sh/uv/) (tested with 0.13.8). `uv sync --locked` installs the exact versions recorded in `uv.lock`:

| Package | Version | Used for |
|---|---|---|
| pandas | 3.1.1 | Reading GTFS tables, joining, grouping, and saving CSV files |
| NumPy | 2.5.4 | Distance calculations and reproducible random sampling |
| NetworkX | 3.7 | Directed graph, betweenness, PageRank, and strongly connected components |
| SciPy | 1.18.1 | Kendall's tau-b |
| Matplotlib | 3.11.2 | Figures and maps |
| psutil | 7.2.2 | Process memory during benchmarks |
| pytest | 9.2.0 | Tests (development only) |
| Ruff | 0.17.4 | Code checks with its default rules (development only) |

`tracemalloc` and `time.perf_counter` come from the Python standard library.

## Library use

The graph algorithms come from NetworkX and SciPy. Everything around them was written by the group.

| Part | Developed by the group | From libraries |
|---|---|---|
| Loading and validation | Loading GTFS tables with stop and trip IDs kept as text. Checks of required files, fields, references between tables, and schedule values (`validate_gtfs.py`). | pandas reads the files |
| Service-date selection | Active services from `calendar.txt` weekdays and date ranges, plus `calendar_dates.txt` additions and removals. Trip selection on specified date. | None |
| Graph inputs | Consecutive-stop connections ordered by `stop_sequence`, aggregated into scheduled frequency and route count. Straight-line and along-route distances. | pandas grouping, NumPy arithmetic |
| Graph construction | Building the directed graph and its node and edge attributes from the prepared tables. | NetworkX `DiGraph` |
| Rankings | Score tables, ordering with stop-ID tie-breaks, separate naming of sampled and exact betweenness, checks ensuring every connection has a distance. | NetworkX degree methods, `betweenness_centrality` (exact, and sampled with `k` source stops), `pagerank` |
| Ranking comparison | Aligning two rankings by stop, top-k selection with tie-breaks, top-k overlap. | SciPy `kendalltau` (tau-b) |
| Experiments | Approximation (sample sizes and seeds against exact), connectivity (targeted and seeded random removals, share of the largest strongly connected component kept), scalability (nested trip and route workloads, a benchmark per stage). | NetworkX `strongly_connected_components` |
| Benchmarking | Repeated timing, a background thread that samples process memory, a separate `tracemalloc` run, separate timing of GTFS loading. | psutil, `tracemalloc`, `time.perf_counter` |
| Figures | All charts and maps. | Matplotlib |
| Tests | 199 pytest tests across 13 files. | pytest |

## Experimental configuration

The committed results in `outputs/` were produced with these settings. The commands in sections 5–12 reproduce them.

| Setting | Calgary | OVapi |
|---|---|---|
| Dataset | Committed snapshot in `data/raw/CT_GTFS/` | Feed version 9730 (`NL-20261129.gtfs.zip`, section 11) |
| Service date | 2026-11-09 (Monday) | 2026-12-18 (Friday) |
| Graph for that date | 6,205 stops, 7,597 directed connections | 45,027 stops, 53,363 directed connections |
| Rankings | Degree, weighted degree, exact betweenness, route-distance betweenness, PageRank | Degree, weighted degree, exact betweenness, PageRank |
| PageRank | Damping 0.85, unweighted, tolerance 1e-6, at most 100 iterations | Same |
| Ranking comparison | Kendall's tau-b over all stops, top-k overlap with k = 50 | Same |
| Approximation | 50, 100, 250, 500 sampled source stops, seeds: 0, 1, 2 | 100, 500, 1,000, 2,000 sampled source stops, seeds: 0, 1, 2 |
| Connectivity | Remove 0, 1, 2, 5, 10, 20% of stops, 20 random trials from seed 0 | Same |
| Scalability | 10, 25, 50, 75, 100% of trips and of routes (seed 0), 3 runs per stage, sampled betweenness with 100 source stops, exact betweenness once per workload in the routes run | Same, the routes run raises the exact-betweenness limit to 50,000 stops |
| Machine | Apple M1 (8 cores, 8 GB RAM), macOS 15.7.9, Python 3.13.5, uv 0.13.8 | Same |

## Structure

The following shows the project directories and files. Local environments, caches, and auxiliary data folders are omitted.

```text
Transit-Analysis/
├── data/
│   ├── raw/
│   │   ├── CT_GTFS/                       # Calgary GTFS snapshot included in Git
│   │   └── OVAPI_GTFS/                    # Separately obtained OVapi snapshot (ignored by Git, see section 11)
│   └── processed/
│       ├── calgary/<date>/                # Generated date-specific Calgary tables
│       │   ├── nodes.csv                  # Stops visited by active trips
│       │   ├── trip_connections.csv       # Individual traversals between consecutive stops
│       │   └── aggregated_edges.csv       # Unique directed connections with frequency, route count, and distances
│       └── ovapi/<date>/                  # Generated date-specific OVapi tables (same files)
├── src/
│   ├── main.py                            # Entry point: data preparation, graph, and rankings
│   ├── run_approximation.py               # Runs the approximate betweenness experiment
│   ├── run_connectivity.py                # Runs the stop-removal connectivity experiment
│   ├── run_scalability.py                 # Runs the scalability experiment
│   ├── data_processing/
│   │   ├── load_gtfs.py                   # GTFS table loading
│   │   ├── validate_gtfs.py               # Project-specific validation checks
│   │   ├── service_calendar.py            # Active-service and trip selection
│   │   └── build_connections.py           # Stop connections and frequency aggregation
│   ├── graph/
│   │   └── build_graph.py                 # Directed graph construction
│   ├── algorithms/
│   │   ├── degree.py                      # Degree and weighted degree
│   │   ├── betweenness.py                 # Exact and approximate betweenness
│   │   └── pagerank.py                    # PageRank
│   ├── evaluation/
│   │   └── ranking_comparison.py          # Kendall's tau-b and top-k overlap between rankings
│   ├── experiments/
│   │   ├── approximation.py               # Approximate versus exact betweenness
│   │   ├── connectivity.py                # Targeted and random stop removals
│   │   └── scalability.py                 # Growing workloads and per-stage benchmarks
│   ├── benchmarking/
│   │   └── benchmark.py                   # Runtime and memory measurement
│   ├── run_visualization.py               # Makes all figures from saved results
│   └── visualization/                     # Plots for analysis and experiment results
│       ├── style.py                       # Shared colors, labels, and saving
│       ├── rankings.py                    # Top-ranked stops and ranking comparisons
│       ├── maps.py                        # Stop maps and maps after removals
│       ├── approximation.py               # Sampled versus exact betweenness
│       ├── connectivity.py                # Connectivity under stop removal
│       └── scalability.py                 # Runtime and memory against workload size
├── tests/                                 # Automated tests
├── outputs/
│   ├── figures/                           # Location for analysis figures
│   └── results/
│       ├── calgary/<date>/                # Calgary results
│       │   ├── degree.csv                 # Degree ranking
│       │   ├── weighted_degree.csv        # Weighted degree ranking
│       │   ├── betweenness.csv            # Exact betweenness ranking
│       │   ├── route_distance_betweenness.csv # Betweenness by distance (with --distance-weight)
│       │   ├── pagerank.csv               # PageRank ranking
│       │   ├── ranking_comparisons.csv    # Tau-b and top-k overlap for all ranking pairs
│       │   ├── approximation.csv          # Sample size and seed results
│       │   ├── connectivity.csv           # Every removal trial
│       │   ├── connectivity_summary.csv   # Average and spread of the trials
│       │   ├── scalability_trips.csv      # Scalability results, sampling trips
│       │   ├── scalability_trips_loading.csv  # GTFS loading time and memory for that run
│       │   ├── scalability_routes.csv     # Scalability results, sampling routes
│       │   └── scalability_routes_loading.csv # GTFS loading time and memory for that run
│       └── ovapi/<date>/                  # OVapi results (same kinds of files)
├── .gitignore                             # Files and directories excluded from Git
├── .python-version                        # Project Python version
├── pyproject.toml                         # Dependencies and project configuration
├── uv.lock                                # Locked dependency versions
└── README.md
```

The date-specific tables under `data/processed/calgary/` and `data/processed/ovapi/` are generated locally and excluded from Git.

`ranking_comparisons.csv` contains every pair of ranked measures,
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

## 2. Prepare the dataset

### Calgary Transit

The Calgary snapshot is included in the repository under:

```text
data/raw/CT_GTFS/
```

It originates from the [City of Calgary’s transit scheduling dataset](https://data.calgary.ca/Transportation-Transit/Calgary-Transit-Scheduling-Data/npk7-z3bj).

Use the committed snapshot when reproducing the team’s results. Replacing it with a newer download may change service dates and outputs.

The OVapi dataset is a separate, larger workload. See section 11 for everything about it.

## 3. Validate the dataset

Run validation before processing a new or changed dataset.

```bash
uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/CT_GTFS
```

These checks validate the requirements of this project, rather than
every requirement of the GTFS specification. Validation is a separate
step and is not automatically run by the main pipeline.

## 4. Generate graph inputs only

The following command uses November 9, 2026, which is covered by the
Calgary snapshot.

The `--skip-analysis` option stops after data preparation, without constructing the NetworkX graph or calculating rankings.

```bash
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-dir data/processed/calgary --skip-analysis
```

The command creates a `2026-11-09` subfolder inside the specified
output directory containing:

| File | Contents |
|---|---|
| `nodes.csv` | Stops visited by active trips, including identifiers, names, and coordinates. |
| `trip_connections.csv` | Individual directed traversals between consecutive stops on active trips. |
| `aggregated_edges.csv` | Unique directed connections with scheduled traversal frequency, distinct route count, and distances (`distance_km`, and `route_distance_km` when the dataset provides `shape_dist_traveled`). |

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
| `--betweenness-sample-size` | Use sampled betweenness from this many source stops instead of exact betweenness. |
| `--betweenness-seed` | Random seed for sampled betweenness. Defaults to 0. |
| `--distance-weight` | Also calculate betweenness using shortest paths measured in kilometres (`distance_km` or `route_distance_km`). See section 9. |

Both output-directory options can be supplied in the same command. Omitting `--results-dir` still calculates and prints rankings but does not save ranking CSV files.

If `--results-dir` is given without `--output-dir`, the prepared tables are also saved to `data/processed/<name of the results folder>/<date>/`. For `--results-dir outputs/results/calgary` this is `data/processed/calgary/2026-11-09/`, the folder the experiment commands below read from.

Use separate results directories for different datasets. Repeating a run with the same results directory and date replaces the ranking files.

By default, the main command uses exact betweenness. Its cost grows quickly with graph size (about 40 seconds for Calgary and about 11 minutes for OVapi on the test machine, see section 12), so `--betweenness-sample-size` can estimate it from a sample of source stops instead. The sampled scores are printed, compared, and saved as `approx_betweenness` (including `approx_betweenness.csv`), never as `betweenness`, so they cannot be mistaken for exact scores. Sampled-betweenness experiments that compare sample sizes with exact results can be run separately using the command below.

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
  `<name>.csv` file in `--rankings-dir`. A ranking that is not one of these
  four, such as `approx_betweenness` or `route_distance_betweenness`, uses the
  column with its own name as the score.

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

## 8. Run scalability experiments

Scalability experiments process progressively larger workloads taken from one
service date, and measure each pipeline stage separately. Run a small pilot
first to see how long a dataset takes, then set limits for the full run.

Pilot (one run, three workloads, no exact betweenness):

```bash
uv run --locked python src/run_scalability.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-file outputs/results/calgary/2026-11-09/scalability_pilot.csv --fractions 0.1 0.5 1.0 --runs 1 --exact-betweenness-max-nodes 0
```

Full experiment, once with sampled trips and once with sampled routes:

```bash
uv run --locked python src/run_scalability.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-file outputs/results/calgary/2026-11-09/scalability_trips.csv --select-by trips --runs 3 --exact-betweenness-max-nodes 0
uv run --locked python src/run_scalability.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-file outputs/results/calgary/2026-11-09/scalability_routes.csv --select-by routes --runs 3
```

Exact betweenness is skipped in the first command because sampling trips
barely changes the graph (the number of stops changes by only about 6%), so its
time would be the same for every workload. It is measured in the second command,
where the graph grows with the workload, and its largest workload is the full
Calgary graph. Exact betweenness is run once per workload by default, since
the other stages are repeated but one run of it already takes about 40 seconds
for the full Calgary graph.

* `--select-by trips` keeps a fraction of the trips. This adds schedule
  records without adding many stops or connections, which separates workload
  growth from graph growth.
* `--select-by routes` keeps a fraction of the routes with all of their trips,
  so the numbers of stops and connections grow as well.
* `--fractions` sets the workload sizes (default: 0.1 0.25 0.5 0.75 1.0). Smaller
  workloads are always contained in larger ones for the same `--seed`.
* `--runs` repeats every stage (default: 3). The median and the range of the
  timings are reported.
* `--exact-runs` repeats exact betweenness (default: 1), because it is much
  slower than the other stages.
* `--betweenness-sample-size` sets the source stops used for approximate
  betweenness (default: 100).
* `--exact-betweenness-max-nodes` skips exact betweenness for larger graphs
  (default: 10000). Use 0 to skip it completely. Exact betweenness is by far
  the slowest stage (about 40 seconds per run for Calgary and 12 minutes for
  OVapi on the test machine). For OVapi, raise the limit with
  `--exact-betweenness-max-nodes 50000` (section 11).
* `--max-seconds` and `--max-memory-mb` mark stages that go over a limit in the
  `exceeded_limit` column. Choose them after the pilot run.

Each row of the output file describes one stage of one workload:

| Column | Contents |
|---|---|
| `workload_size` | Fraction of the trips (or routes) in the workload. |
| `n_trips`, `n_stop_times` | Number of trips and schedule records. |
| `n_traversals`, `n_nodes`, `n_edges` | Scheduled connections, stops, and unique directed connections. |
| `largest_scc_size` | Stops in the largest strongly connected component. |
| `stage`, `status` | Pipeline stage, and whether it ran or was skipped. |
| `betweenness_sample_size`, `seed` | Settings used for approximate betweenness. |
| `runs`, `median_seconds`, `min_seconds`, `max_seconds` | Number of repeats and their timings. |
| `peak_memory_mb` | Highest memory used by the whole Python process (measured with psutil). |
| `memory_increase_mb` | How far that peak rose above the memory in use before the stage started. |
| `traced_peak_mb` | The most memory that Python, pandas, and NumPy allocated during one extra run of the stage (measured with tracemalloc). Empty for exact betweenness, which is too slow to trace. |
| `exceeded_limit` | Whether the stage went over `--max-seconds` or `--max-memory-mb`. |

The stages are `data_preparation` (connections and aggregation, not file
reading), `graph_construction`, `degree`, `weighted_degree`, `pagerank`,
`approx_betweenness`, and `exact_betweenness`.

Reading the GTFS files is not one of these stages, because it happens once
before the workloads are made. It is timed separately and saved next to the
output file as `<output file name>_loading.csv` (for example
`scalability_trips_loading.csv`), with time, process memory, and
size of the files that were read (`input_mb`).

Memory is measured for the whole process, which also holds the loaded dataset,
and Python often reuses memory it has already been given. For small workloads
`peak_memory_mb` stays almost flat and `memory_increase_mb` can be close to zero.
`traced_peak_mb` is the better measure of how much memory each stage needs as the
workload grows. It comes from a separate run, so it does not affect the timings.
Compare memory between workloads rather than reading single values, and use the
same computer and software environment for all runs.


## 9. Distance-based shortest paths

By default, shortest paths use the fewest connections, as stated in the
project proposal. Every connection in `aggregated_edges.csv` also has two
distances, so shortest paths can be measured in kilometres instead:

| Column | Meaning |
|---|---|
| `distance_km` | Straight-line distance between the two stops, calculated from their coordinates with the haversine formula. Available for every dataset. |
| `route_distance_km` | Distance along the route between the two stops, from the difference in `shape_dist_traveled` between consecutive stops. Only available when `stop_times.txt` contains `shape_dist_traveled` in kilometres. |

Differences between coordinates cannot be used directly because a degree of
longitude is shorter than a degree of latitude. If a dataset's
`shape_dist_traveled` is not in kilometres, `route_distance_km` is skipped and
a message explains why. Edges used by several trips take the median distance.
An edge without a usable route distance uses its straight-line distance,
because no route can be shorter than the straight line between its stops.

Add `--distance-weight` to also calculate betweenness with distances. The
fewest-connections betweenness is still calculated, and the distance-based
scores are saved under their own names, so the two definitions can be compared:

```bash
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --results-dir outputs/results/calgary --distance-weight route_distance_km
```

| Option | Saved ranking |
|---|---|
| `--distance-weight distance_km` | `distance_betweenness.csv` |
| `--distance-weight route_distance_km` | `route_distance_betweenness.csv` |
| Either option with `--betweenness-sample-size` | `approx_distance_betweenness.csv` or `approx_route_distance_betweenness.csv` |

These rankings appear in `ranking_comparisons.csv` alongside the other measures
and can be used in `--measures` for the connectivity experiment and the
figures. Only one distance can be chosen for each run. The project uses
`route_distance_km` for Calgary. Shortest paths by distance take longer to
calculate than shortest paths by connections (on the test machine, exact
betweenness took 66 seconds by route distance against 40 seconds by
connections, about 1.6 times as long). Degree, weighted degree, and PageRank do not use distances.

The approximation and scalability experiments still use shortest paths by
connections only. Many consecutive stops on one road can get the same
distance-betweenness score, so removing the top stops of this ranking removes
them in blocks along that road, with ties broken by stop ID.

## 10. Make the figures

`run_visualization.py` only reads saved files, so run it after the experiments.
It needs the graph tables, the ranking files, and whichever experiment results
exist. A missing experiment file is skipped with a message.

```bash
uv run --locked python src/run_visualization.py --graph-input-dir data/processed/calgary/2026-11-09 --results-dir outputs/results/calgary/2026-11-09 --output-dir outputs/figures/calgary/2026-11-09 --measures degree weighted_degree betweenness route_distance_betweenness pagerank
```

| Figure | What it shows |
|---|---|
| `top_stops.png` | The top 20 stops for each ranking. |
| `stop_maps.png` | Every stop on a map, colored by percentile rank, with the top 20 circled. |
| `removal_maps.png` | Which stops stay in the largest strongly connected component after removing 5% of the stops by each ranking and at random. |
| `ranking_comparison.png` | Kendall's tau-b and top-k overlap between the rankings as heat maps. |
| `approximation.png` | Ranking agreement and runtime for each betweenness sample size. |
| `connectivity.png` | Largest strongly connected component against the percentage of stops removed. |
| `scalability_trips.png`, `scalability_routes.png` | Runtime and memory against workload size for each stage. |

Optional arguments:

* `--measures` selects the rankings to plot (default: degree, weighted_degree,
  betweenness, pagerank). Each needs a `<name>.csv` file in the results folder.
* `--top-k` sets the stops shown in the bar charts and circled on the maps
  (default: 20).
* `--removal-percent` sets the stops removed in the removal maps (default: 5).

Each measure keeps the same color in every figure.

## 11. OVapi dataset (Netherlands)

OVapi is a much larger network than Calgary (about 7 times the stops), used as
an additional workload for scalability and for checking sampled betweenness
against exact betweenness on a large graph. All OVapi directions are in this
section. Run it in stages and check each stage before starting the next. Use
the `ovapi` folders so the results are kept apart from Calgary.

### Get the snapshot

The OVapi dataset is excluded from Git (file size is too large) and must be
obtained separately.

Use OVapi feed version `9730` ([`NL-20261129.gtfs.zip`](https://gtfs.ovapi.nl/nl/archive/NL-20261129.gtfs.zip) 
from the OVapi archive). Its `feed_info.txt` lists service from 
2026-11-29 to 2027-12-11 and `feed_version` `9730`. The committed OVapi results were produced from this version.

OVapi replaces its current feed regularly, and stop identifiers, trips, and
graph structure can change between versions. Check `feed_version` in
`feed_info.txt` before running anything. Results are only comparable for the
same version.

Extract the text files directly into:

```text
data/raw/OVAPI_GTFS/
```

For example, `stops.txt` must be located at
`data/raw/OVAPI_GTFS/stops.txt`, without an additional nested folder.

This snapshot uses `calendar_dates.txt` without `calendar.txt`.
The project supports this arrangement.

OVapi uses the same data-preparation, graph-construction, ranking, and
experiment code as Calgary.

Interpreting OVapi results: stops are separate platform-level stop IDs, and the
graph has no transfer links (`transfers.txt` is not used). The OVapi graph is
therefore split into regional pieces: its largest strongly connected component
holds 5,388 of 45,027 stops (12%), against 97.6% for Calgary. Merging platforms
into their `parent_station` only raises this to 16%. When stops are removed, the
largest remaining component is often in a different region, so the OVapi
connectivity results describe these regional pieces rather than one national
network. Use OVapi mainly for scalability and approximation results.

### Run the stages

The commands below use December 18, 2026, the service date of the committed
OVapi results. Another date inside the feed's service range can be used, but
its results will differ from the committed ones.

1. Check the snapshot and service date. Without `--output-dir` this only
   prints counts and saves nothing. A date outside the service range stops
   with an error that states the available range:

   ```bash
   uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --skip-analysis
   ```

   For version `9730` on 2026-12-18 it prints 45,027 nodes, 2,181,231
   scheduled traversals, and 53,363 unique directed connections. Different
   counts mean a different feed version.

2. Validate the dataset (this loads every file, so it needs several GB of
   memory and takes a while):

   ```bash
   uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/OVAPI_GTFS
   ```

3. Optional: generate only the graph inputs, without building the graph or
   calculating rankings. Step 4 saves the same tables, so this is only needed
   to prepare them separately:

   ```bash
   uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --output-dir data/processed/ovapi --skip-analysis
   ```

4. Calculate the rankings with exact betweenness. This takes about 11 minutes
   on the test machine and also saves the prepared graph tables to
   `data/processed/ovapi/`:

   ```bash
   uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --results-dir outputs/results/ovapi
   ```

5. Compare sampled betweenness with the exact ranking from step 4 (about
   3 minutes):

   ```bash
   uv run --locked python src/run_approximation.py --graph-input-dir data/processed/ovapi/2026-12-18 --exact-ranking outputs/results/ovapi/2026-12-18/betweenness.csv --output-file outputs/results/ovapi/2026-12-18/approximation.csv --sample-sizes 100 500 1000 2000 --seeds 0 1 2 --top-k 50
   ```

6. Run the connectivity experiment (under a minute). It uses the default
   measures, including exact betweenness:

   ```bash
   uv run --locked python src/run_connectivity.py --graph-input-dir data/processed/ovapi/2026-12-18 --rankings-dir outputs/results/ovapi/2026-12-18 --output-dir outputs/results/ovapi/2026-12-18 --removal-percentages 0 1 2 5 10 20 --trials 20 --seed 0
   ```

7. Run the scalability experiments. Sampling trips takes about 2 minutes.
   Sampling routes includes exact betweenness at every workload, so the limit
   is raised above the full graph size, and it takes about 27 minutes:

   ```bash
   uv run --locked python src/run_scalability.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --dataset-name ovapi --output-file outputs/results/ovapi/2026-12-18/scalability_trips.csv --select-by trips --runs 3
   uv run --locked python src/run_scalability.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --dataset-name ovapi --output-file outputs/results/ovapi/2026-12-18/scalability_routes.csv --select-by routes --runs 3 --exact-betweenness-max-nodes 50000
   ```

8. Make the figures:

   ```bash
   uv run --locked python src/run_visualization.py --graph-input-dir data/processed/ovapi/2026-12-18 --results-dir outputs/results/ovapi/2026-12-18 --output-dir outputs/figures/ovapi/2026-12-18 --measures degree weighted_degree betweenness pagerank
   ```

All OVapi commands in order (about 45 minutes in total on the test machine,
most of it exact betweenness):

```bash
uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --skip-analysis
uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/OVAPI_GTFS
uv run --locked python src/main.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --results-dir outputs/results/ovapi
uv run --locked python src/run_approximation.py --graph-input-dir data/processed/ovapi/2026-12-18 --exact-ranking outputs/results/ovapi/2026-12-18/betweenness.csv --output-file outputs/results/ovapi/2026-12-18/approximation.csv --sample-sizes 100 500 1000 2000 --seeds 0 1 2 --top-k 50
uv run --locked python src/run_connectivity.py --graph-input-dir data/processed/ovapi/2026-12-18 --rankings-dir outputs/results/ovapi/2026-12-18 --output-dir outputs/results/ovapi/2026-12-18 --removal-percentages 0 1 2 5 10 20 --trials 20 --seed 0
uv run --locked python src/run_scalability.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --dataset-name ovapi --output-file outputs/results/ovapi/2026-12-18/scalability_trips.csv --select-by trips --runs 3
uv run --locked python src/run_scalability.py --data-dir data/raw/OVAPI_GTFS --date 2026-12-18 --dataset-name ovapi --output-file outputs/results/ovapi/2026-12-18/scalability_routes.csv --select-by routes --runs 3 --exact-betweenness-max-nodes 50000
uv run --locked python src/run_visualization.py --graph-input-dir data/processed/ovapi/2026-12-18 --results-dir outputs/results/ovapi/2026-12-18 --output-dir outputs/figures/ovapi/2026-12-18 --measures degree weighted_degree betweenness pagerank
```

## 12. Run the whole project (Calgary)

Run these from the repository root. Each command needs the files made by the
one before it, so run them in this order. The first two are only needed once.

```bash
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python src/data_processing/validate_gtfs.py --data-dir data/raw/CT_GTFS
uv run --locked python src/main.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --results-dir outputs/results/calgary --distance-weight route_distance_km
uv run --locked python src/run_approximation.py --graph-input-dir data/processed/calgary/2026-11-09 --exact-ranking outputs/results/calgary/2026-11-09/betweenness.csv --output-file outputs/results/calgary/2026-11-09/approximation.csv --sample-sizes 50 100 250 500 --seeds 0 1 2 --top-k 50
uv run --locked python src/run_connectivity.py --graph-input-dir data/processed/calgary/2026-11-09 --rankings-dir outputs/results/calgary/2026-11-09 --output-dir outputs/results/calgary/2026-11-09 --measures degree weighted_degree betweenness route_distance_betweenness pagerank --removal-percentages 0 1 2 5 10 20 --trials 20 --seed 0
uv run --locked python src/run_scalability.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-file outputs/results/calgary/2026-11-09/scalability_trips.csv --select-by trips --runs 3 --exact-betweenness-max-nodes 0
uv run --locked python src/run_scalability.py --data-dir data/raw/CT_GTFS --date 2026-11-09 --output-file outputs/results/calgary/2026-11-09/scalability_routes.csv --select-by routes --runs 3
uv run --locked python src/run_visualization.py --graph-input-dir data/processed/calgary/2026-11-09 --results-dir outputs/results/calgary/2026-11-09 --output-dir outputs/figures/calgary/2026-11-09 --measures degree weighted_degree betweenness route_distance_betweenness pagerank
```

| Command | What it does | Approximate time |
|---|---|---|
| `main.py` | Prepares the graph tables, calculates the five rankings (including distance betweenness), and compares them. | About 3 minutes |
| `run_approximation.py` | Compares sampled betweenness with the exact ranking. | 1 minute |
| `run_connectivity.py` | Removes stops by each ranking and at random. | A few seconds |
| `run_scalability.py` (trips) | Times each stage on 10% to 100% of the trips. | 1 to 2 minutes |
| `run_scalability.py` (routes) | Same for routes, including exact betweenness. | About 3 minutes |
| `run_visualization.py` | Draws the figures from the saved tables. | About 10 seconds |

All results are saved in `outputs/results/calgary/2026-11-09/` and all figures in `outputs/figures/calgary/2026-11-09/` (see the Structure section for the files).
Times depend on the computer. The committed results and the times in this
document were produced on an Apple M1 (8 cores, 8 GB RAM) running macOS 15.7.9,
Python 3.13.5, and uv 0.13.8. For OVapi, follow section 11 instead.
