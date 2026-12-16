"""Unit test untuk modul kueri DuckDB di src/queries.py.

Jalankan dari akar repo:
    python -m pytest -q
"""

from datetime import datetime

import polars as pl
import pytest
import streamlit as st

from src import queries as q


@pytest.fixture
def sample_parquet(tmp_path, monkeypatch):
    rows_2023 = pl.DataFrame(
        {
            "datetime": [
                datetime(2023, 1, 15, 10, 0),
                datetime(2023, 6, 20, 14, 0),
                datetime(2023, 12, 31, 20, 0),
                datetime(2023, 12, 31, 21, 0),
            ],
            "primary_type": ["THEFT", "BATTERY", "THEFT", "ASSAULT"],
            "district": pl.Series([1, 2, 1, None], dtype=pl.Int64),
            "arrest": [True, False, False, True],
            "domestic": [False, True, False, True],
            "latitude": [41.8801, 41.8001, 41.8802, 41.8500],
            "longitude": [-87.6301, -87.6101, -87.6302, -87.6500],
            "community_area": pl.Series([32, 38, 32, None], dtype=pl.Int64),
            "location_description": ["STREET", "RESIDENCE", "STREET", None],
        }
    )
    rows_2024 = pl.DataFrame(
        {
            "datetime": [
                datetime(2024, 1, 10, 8, 0),
                datetime(2024, 2, 15, 9, 0),
                datetime(2024, 3, 20, 18, 0),
                datetime(2024, 4, 25, 19, 0),
                datetime(2024, 11, 30, 22, 0),
                datetime(2024, 12, 31, 23, 0),
            ],
            "primary_type": ["THEFT", "THEFT", "BATTERY", "BATTERY", "THEFT", "ASSAULT"],
            "district": pl.Series([1, 1, 2, 2, 11, 1], dtype=pl.Int64),
            "arrest": [True, True, False, False, False, True],
            "domestic": [False, False, True, True, False, True],
            "latitude": [41.8801, 41.8801, 41.8001, 41.8001, 41.8700, 41.8801],
            "longitude": [-87.6301, -87.6301, -87.6101, -87.6101, -87.7200, -87.6301],
            "community_area": pl.Series([32, 32, 38, 38, 25, 32], dtype=pl.Int64),
            "location_description": [
                "STREET",
                "STREET",
                "RESIDENCE",
                "RESIDENCE",
                "APARTMENT",
                "STREET",
            ],
        }
    )

    for year, df in ((2023, rows_2023), (2024, rows_2024)):
        part_dir = tmp_path / f"year={year}"
        part_dir.mkdir(parents=True)
        df.write_parquet(part_dir / "data.parquet")

    glob_path = (tmp_path / "year=*" / "data.parquet").as_posix()
    monkeypatch.setattr(q, "SRC", f"read_parquet('{glob_path}', hive_partitioning=true)")
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def test_year_bounds_and_primary_types(sample_parquet):
    assert q.get_year_bounds() == (2023, 2024)
    assert q.get_primary_types() == ["THEFT", "BATTERY", "ASSAULT"]


def test_kpi_metrics_and_yoy(sample_parquet):
    kpi = q.get_kpi((2024, 2024))
    assert kpi["total"] == 6
    assert kpi["yoy_pct"] == pytest.approx(50.0)
    assert kpi["arrest_rate"] == pytest.approx(50.0)
    assert kpi["domestic_rate"] == pytest.approx(50.0)
    assert kpi["top_type"] == "THEFT"
    assert kpi["top_district"] == 1


def test_kpi_filters_and_empty_result(sample_parquet):
    filtered = q.get_kpi((2023, 2024), districts=(1,), arrest=True)
    assert filtered["total"] == 4
    assert filtered["arrest_rate"] == pytest.approx(100.0)
    assert filtered["domestic_rate"] == pytest.approx(25.0)

    empty = q.get_kpi((2023, 2024), types=("TIDAK_ADA",))
    assert empty["total"] == 0
    assert empty["arrest_rate"] == 0.0
    assert empty["top_type"] is None
    assert empty["top_district"] is None


def test_monthly_trend_and_arrest_gap(sample_parquet):
    trend = q.get_monthly_trend((2023, 2024))
    assert trend["cases"].sum() == 10
    assert trend["month"].is_monotonic_increasing
    assert "ma12" in trend.columns

    gap = q.get_type_arrest_gap((2023, 2024), top_n=2)
    assert len(gap) == 2
    assert gap.iloc[0]["primary_type"] == "THEFT"
    assert gap.iloc[0]["cases"] == 5
    assert gap.iloc[0]["arrest_rate"] == pytest.approx(60.0)


def test_spatial_grid_and_top_rankings_exclude_nulls(sample_parquet):
    grid = q.get_spatial_grid((2023, 2024))
    assert grid["cases"].sum() == 10
    assert grid.iloc[0]["cases"] == 5

    comm = q.get_top_community((2023, 2024))
    assert comm["cases"].sum() == 9
    assert comm.iloc[0]["community_area"] == 32

    loc = q.get_top_location((2023, 2024))
    assert loc["cases"].sum() == 9
    assert loc.iloc[0]["location_description"] == "STREET"