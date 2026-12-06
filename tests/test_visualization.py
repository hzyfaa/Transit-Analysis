import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import pytest

from run_visualization import main as run_visualization_main
from visualization.approximation import plot_approximation
from visualization.connectivity import plot_connectivity
from visualization.maps import plot_removal_maps, plot_stop_maps
from visualization.rankings import plot_ranking_comparison, plot_top_stops
from visualization.scalability import plot_scalability
from visualization.style import get_color, get_label


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


@pytest.fixture
def nodes():
    return pd.DataFrame({
        "node_id": ["A", "B", "C", "D"],
        "name": ["Stop A", "Stop B", "Stop C", "Stop D"],
        "lat": [51.0, 51.01, 51.02, 51.03],
        "lon": [-114.0, -114.01, -114.02, -114.03],
    })


@pytest.fixture
def rankings():
    return {
        "degree": pd.DataFrame({
            "stop_id": ["A", "B", "C", "D"],
            "total_degree": [4, 3, 2, 1],
        }),
        "pagerank": pd.DataFrame({
            "stop_id": ["A", "B", "C", "D"],
            "pagerank": [0.1, 0.4, 0.3, 0.2],
        }),
    }


@pytest.fixture
def graph():
    graph = nx.DiGraph()
    graph.add_edges_from([("A", "B"), ("B", "A"), ("B", "C"), ("C", "B"), ("C", "D"), ("D", "C")])
    return graph


def test_plot_top_stops_makes_one_panel_for_each_ranking(rankings, nodes):
    fig = plot_top_stops(rankings, nodes, top_k=3)

    assert len([ax for ax in fig.axes if ax.get_visible()]) == 2


def test_plot_top_stops_puts_the_highest_stop_first(rankings, nodes):
    fig = plot_top_stops({"pagerank": rankings["pagerank"]}, nodes, top_k=2)

    labels = [label.get_text() for label in fig.axes[0].get_yticklabels()]

    # B has the highest pagerank, then C
    assert labels[0].startswith("Stop B")
    assert labels[1].startswith("Stop C")


def test_plot_top_stops_rejects_empty_rankings(nodes):
    with pytest.raises(ValueError):
        plot_top_stops({}, nodes)


def test_plot_stop_maps_makes_one_map_for_each_ranking(rankings, nodes):
    fig = plot_stop_maps(rankings, nodes, top_k=2)

    titles = [ax.get_title(loc="left") for ax in fig.axes if ax.get_visible()]

    # the colorbars have no title
    assert [title for title in titles if title] == ["Degree", "PageRank"]


def test_plot_removal_maps_shows_the_largest_component(graph, rankings, nodes):
    fig = plot_removal_maps(graph, rankings, nodes, measures=["degree"], fraction=0.25)

    # no removal, degree and random
    titles = [ax.get_title(loc="left") for ax in fig.axes if ax.get_visible()]

    assert len(titles) == 3
    assert "4 stops (100% of original)" in titles[0]

    # removing A leaves B, C and D connected
    assert "3 stops (75% of original)" in titles[1]


def test_plot_removal_maps_rejects_a_bad_fraction(graph, rankings, nodes):
    with pytest.raises(ValueError):
        plot_removal_maps(graph, rankings, nodes, measures=["degree"], fraction=2)


def test_plot_ranking_comparison_draws_both_matrices():
    df_comparisons = pd.DataFrame({
        "measure_1": ["degree", "degree", "pagerank"],
        "measure_2": ["pagerank", "betweenness", "betweenness"],
        "n_stops": [10, 10, 10],
        "k": [5, 5, 5],
        "kendall_tau_b": [0.5, 0.3, 0.2],
        "top_k_overlap": [0.4, 0.2, 0.6],
    })

    fig = plot_ranking_comparison(df_comparisons)

    # two heat maps and their colorbars
    assert len(fig.axes) == 4


def test_plot_approximation_draws_three_panels():
    df_approximation = pd.DataFrame({
        "sample_size": [50, 50, 100, 100],
        "seed": [0, 1, 0, 1],
        "n_stops": [1000] * 4,
        "k": [20] * 4,
        "kendall_tau_b": [0.6, 0.62, 0.7, 0.71],
        "top_k_overlap": [0.5, 0.6, 0.8, 0.85],
        "approximation_seconds": [1.0, 1.1, 2.0, 2.1],
    })

    fig = plot_approximation(df_approximation)

    assert len(fig.axes) == 3


def test_plot_approximation_rejects_empty_results():
    with pytest.raises(ValueError):
        plot_approximation(pd.DataFrame())


def test_plot_connectivity_draws_a_line_for_each_method():
    df_connectivity = pd.DataFrame({
        "method": ["degree", "degree", "random", "random", "random", "random"],
        "removal_fraction": [0.0, 0.1, 0.0, 0.0, 0.1, 0.1],
        "trial": [0, 0, 0, 1, 0, 1],
        "retained_fraction": [1.0, 0.5, 1.0, 1.0, 0.8, 0.9],
    })

    fig = plot_connectivity(df_connectivity)

    assert len(fig.axes[0].lines) == 2


def test_plot_connectivity_rejects_empty_results():
    with pytest.raises(ValueError):
        plot_connectivity(pd.DataFrame())


def test_plot_scalability_skips_stages_that_were_not_run(tmp_path):
    df_benchmark = pd.DataFrame({
        "stage": ["data_preparation", "data_preparation", "exact_betweenness"],
        "status": ["completed", "completed", "skipped"],
        "n_stop_times": [100, 200, 200],
        "n_nodes": [10, 20, 20],
        "n_edges": [15, 30, 30],
        "median_seconds": [1.0, 2.0, None],
        "min_seconds": [0.9, 1.8, None],
        "max_seconds": [1.1, 2.2, None],
        "traced_peak_mb": [5.0, 9.0, None],
    })
    output_path = tmp_path / "figures" / "scalability.png"

    plot_scalability(df_benchmark, output_path=output_path, title="Test")

    assert output_path.exists()


def test_plot_scalability_needs_the_benchmark_columns():
    with pytest.raises(ValueError, match="missing columns"):
        plot_scalability(pd.DataFrame({"stage": ["degree"]}))


def test_script_saves_the_figures(tmp_path, nodes, rankings):
    graph_dir = tmp_path / "graph"
    results_dir = tmp_path / "results"
    figures_dir = tmp_path / "figures"
    graph_dir.mkdir()
    results_dir.mkdir()

    nodes.to_csv(graph_dir / "nodes.csv", index=False)
    pd.DataFrame({
        "from_stop_id": ["A", "B", "B", "C", "C", "D"],
        "to_stop_id": ["B", "A", "C", "B", "D", "C"],
        "frequency": [1, 1, 1, 1, 1, 1],
        "route_count": [1, 1, 1, 1, 1, 1],
    }).to_csv(graph_dir / "aggregated_edges.csv", index=False)

    for measure, df_ranking in rankings.items():
        df_ranking.to_csv(results_dir / f"{measure}.csv", index=False)

    run_visualization_main([
        "--graph-input-dir", str(graph_dir),
        "--results-dir", str(results_dir),
        "--output-dir", str(figures_dir),
        "--measures", "degree", "pagerank",
        "--top-k", "2",
    ])

    # the experiment results are missing so only these three are made
    assert (figures_dir / "top_stops.png").exists()
    assert (figures_dir / "stop_maps.png").exists()
    assert (figures_dir / "removal_maps.png").exists()
    assert not (figures_dir / "connectivity.png").exists()


def test_distance_measures_have_their_own_label_and_color():
    for measure in ["distance_betweenness", "route_distance_betweenness"]:
        assert get_label(measure) != measure
        assert get_color(measure) != get_color("betweenness")

    # the sampled version keeps the colour of its measure
    assert get_color("approx_route_distance_betweenness") == get_color("route_distance_betweenness")


def test_a_stop_with_bad_coordinates_does_not_stretch_the_map(rankings, nodes):
    # a stop at 0, 0 is far away from the others
    bad_stop = pd.DataFrame({"node_id": ["Z"], "name": ["Stop Z"], "lat": [0.0], "lon": [0.0]})
    all_nodes = pd.concat([nodes, bad_stop], ignore_index=True)

    fig = plot_stop_maps(rankings, all_nodes, top_k=2)

    ax = fig.axes[0]

    assert ax.get_xlim()[1] < -113
    assert ax.get_ylim()[0] > 50
