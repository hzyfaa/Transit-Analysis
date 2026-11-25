
import pandas as pd
import pytest

from data_processing.load_gtfs import (
    load_gtfs_file,
    load_gtfs_dataset,
)


def test_load_gtfs_file_preserves_identifiers_and_literal_na(tmp_path):
    path = tmp_path / "stops.txt"
    path.write_text(
        "stop_id,parent_station,stop_code,stop_name\n"
        "00123,0005,0009,NA\n",
        encoding="utf-8",
    )

    result = load_gtfs_file("stops.txt", data_dir=tmp_path)

    assert result.loc[0, "stop_id"] == "00123"
    assert result.loc[0, "parent_station"] == "0005"
    assert result.loc[0, "stop_code"] == "0009"
    assert result.loc[0, "stop_name"] == "NA"


def test_load_gtfs_file_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_gtfs_file("stops.txt", data_dir=tmp_path)


def test_load_gtfs_dataset_loads_core_and_optional_tables(tmp_path):
    tables = {
        "routes.txt": "route_id\nR1\n",
        "stops.txt": "stop_id\nS1\n",
        "trips.txt": "trip_id\nT1\n",
        "stop_times.txt": "trip_id,stop_id,stop_sequence\nT1,S1,1\n",
        "calendar_dates.txt": "service_id,date,exception_type\nWK,20261124,1\n",
        "shapes.txt": "shape_id,shape_pt_sequence\nSH1,1\n",
    }

    for filename, contents in tables.items():
        (tmp_path / filename).write_text(
            contents,
            encoding="utf-8",
        )

    result = load_gtfs_dataset(tmp_path)

    assert set(result) == {
        "routes",
        "stops",
        "trips",
        "stop_times",
        "calendar_dates",
        "shapes",
    }


def test_load_gtfs_dataset_requires_service_calendar(tmp_path):
    tables = {
        "routes.txt": "route_id\nR1\n",
        "stops.txt": "stop_id\nS1\n",
        "trips.txt": "trip_id\nT1\n",
        "stop_times.txt": "trip_id,stop_id,stop_sequence\nT1,S1,1\n",
    }

    for filename, contents in tables.items():
        (tmp_path / filename).write_text(
            contents,
            encoding="utf-8",
        )

    with pytest.raises(FileNotFoundError, match="calendar.txt"):
        load_gtfs_dataset(tmp_path)
