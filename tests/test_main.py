import pandas as pd
import pytest

from main import run_data_pipeline, run_graph_analysis


@pytest.fixture
def gtfs_folder(tmp_path):
    """Write a tiny GTFS dataset: 2 weekday trips on R1, 1 on R2, 1 on Saturday."""
    tables = {
        "routes": {"route_id": ["R1", "R2"]},
        "stops": {
            "stop_id": ["A", "B", "C", "Z"],
            "stop_name": ["Alpha", "Beta", "Gamma", "Unused"],
            "stop_lat": [51.0, 51.1, 51.2, 51.3],
            "stop_lon": [-114.0, -114.1, -114.2, -114.3],
        },
        "trips": {
            "route_id": ["R1", "R1", "R2", "R2"],
            "service_id": ["WK", "WK", "WK", "SAT"],
            "trip_id": ["T1", "T2", "T3", "T4"],
        },
        "stop_times": {
            "trip_id": ["T1", "T1", "T2", "T2", "T3", "T3", "T4", "T4"],
            "stop_id": ["A", "B", "A", "B", "A", "C", "Z", "A"],
            "stop_sequence": [1, 2, 1, 2, 1, 2, 1, 2],
        },
        "calendar": {
            "service_id": ["WK", "SAT"],
            "monday": [1, 0],
            "tuesday": [1, 0],
            "wednesday": [1, 0],
            "thursday": [1, 0],
            "friday": [1, 0],
            "saturday": [0, 1],
            "sunday": [0, 0],
            "start_date": [20261101, 20261101],
            "end_date": [20261231, 20261231],
        },
    }

    for name, columns in tables.items():
        pd.DataFrame(columns).to_csv(tmp_path / f"{name}.txt", index=False)

    return tmp_path


def test_pipeline_counts_every_traversal_on_the_selected_date(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    # Stop Z is only visited by the Saturday trip, so it is not a node
    assert sorted(nodes["node_id"]) == ["A", "B", "C"]
    assert len(connections) == 3

    edges = edges.set_index(["from_stop_id", "to_stop_id"])

    assert edges.loc[("A", "B"), "frequency"] == 2
    assert edges.loc[("A", "B"), "route_count"] == 1
    assert edges.loc[("A", "C"), "frequency"] == 1
    assert edges["frequency"].sum() == len(connections)


def test_pipeline_uses_the_saturday_service_on_saturday(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-14")

    assert sorted(nodes["node_id"]) == ["A", "Z"]
    assert len(connections) == 1


def test_pipeline_rejects_a_date_without_service(gtfs_folder):
    with pytest.raises(ValueError, match="No active trips found on 2027-06-01"):
        run_data_pipeline(gtfs_folder, "2027-06-01")


def test_graph_analysis_builds_graph_from_pipeline_tables(gtfs_folder):
    nodes, connections, edges = run_data_pipeline(gtfs_folder, "2026-11-09")

    graph, rankings = run_graph_analysis(nodes, edges)

    assert graph.number_of_nodes() == len(nodes) == 3
    assert graph.number_of_edges() == len(edges) == 2
    assert graph.edges["A", "B"]["frequency"] == 2
    assert graph.edges["A", "B"]["route_count"] == 1
    assert rankings == {}
