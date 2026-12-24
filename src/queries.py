import os

import duckdb
import polars as pl
import streamlit as st

HF_BASE = "hf://datasets/3cdiqolbu/chicago-crime-clean/chicago_crimes"
FIRST_YEAR = 2001
LAST_YEAR = 2024

CUSTOM_GLOB = os.getenv("CRIME_DATA_GLOB")
DATA_GLOB = CUSTOM_GLOB or f"{HF_BASE}/year=*/data.parquet"
YEAR_MIN = 2001


def _build_src():
    if CUSTOM_GLOB:
        return f"read_parquet('{CUSTOM_GLOB}', hive_partitioning=true)"
    files = ", ".join(
        f"'{HF_BASE}/year={y}/data.parquet'" for y in range(FIRST_YEAR, LAST_YEAR + 1)
    )
    return f"read_parquet([{files}], hive_partitioning=true)"


SRC = _build_src()


def _is_hf_src():
    return not CUSTOM_GLOB and HF_BASE in SRC


def _where(year_range, districts, types, arrest, domestic):
    conds = ["year BETWEEN ? AND ?"]
    params = [int(year_range[0]), int(year_range[1])]
    if districts:
        conds.append("list_contains(?, district)")
        params.append([int(d) for d in districts])
    if types:
        conds.append("list_contains(?, primary_type)")
        params.append(list(types))
    if arrest is not None:
        conds.append("arrest = ?")
        params.append(bool(arrest))
    if domestic is not None:
        conds.append("domestic = ?")
        params.append(bool(domestic))
    return " AND ".join(conds), params


@st.cache_resource
def _get_connection():
    con = duckdb.connect()
    settings = [
        "SET memory_limit='600MB'",
        "SET threads=2",
        "SET enable_object_cache=true",
        "SET enable_http_metadata_cache=true",
        "SET http_retries=6",
        "SET http_retry_wait_ms=500",
        "SET http_retry_backoff=2",
    ]
    for stmt in settings:
        try:
            con.execute(stmt)
        except duckdb.Error:
            pass
    token = os.getenv("HF_TOKEN")
    if token:
        try:
            con.execute(
                f"CREATE OR REPLACE SECRET hf_token (TYPE huggingface, TOKEN '{token}')"
            )
        except duckdb.Error:
            pass
    return con


def _run(sql, params):
    cur = _get_connection().cursor()
    try:
        return cur.execute(sql, params).df()
    finally:
        cur.close()


@st.cache_data(ttl=3600)
def get_year_bounds():
    if _is_hf_src():
        return FIRST_YEAR, LAST_YEAR
    df = _run(f"SELECT MIN(year) AS y0, MAX(year) AS y1 FROM {SRC}", [])
    return int(df.iloc[0]["y0"]), int(df.iloc[0]["y1"])


@st.cache_data(ttl=3600)
def get_primary_types():
    df = _run(
        f"SELECT primary_type, COUNT(*) AS n FROM {SRC} "
        f"WHERE primary_type IS NOT NULL GROUP BY 1 ORDER BY n DESC",
        [],
    )
    return df["primary_type"].tolist()


@st.cache_data(ttl=3600)
def get_data_end():
    cond = f" WHERE year = {LAST_YEAR}" if _is_hf_src() else ""
    df = _run(f"SELECT MAX(datetime) AS d FROM {SRC}{cond}", [])
    return df.iloc[0]["d"]


@st.cache_data(ttl=3600, max_entries=64)
def get_kpi(year_range, districts=(), types=(), arrest=None, domestic=None):
    where, params = _where(year_range, districts, types, arrest, domestic)
    row = _run(
        f"SELECT COUNT(*) AS total, AVG(arrest::INT) AS arrest_rate, "
        f"AVG(domestic::INT) AS domestic_rate FROM {SRC} WHERE {where}",
        params,
    ).iloc[0]

    top = {}
    for col in ("primary_type", "district"):
        t = _run(
            f"SELECT {col} AS v FROM {SRC} WHERE {where} AND {col} IS NOT NULL "
            f"GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 1",
            params,
        )
        top[col] = None if t.empty else t.iloc[0]["v"]

    total = int(row["total"])
    span = year_range[1] - year_range[0] + 1
    prev = (year_range[0] - span, year_range[1] - span)
    yoy = None
    if prev[0] >= YEAR_MIN:
        pw, pp = _where(prev, districts, types, arrest, domestic)
        prev_total = int(
            _run(f"SELECT COUNT(*) AS n FROM {SRC} WHERE {pw}", pp).iloc[0]["n"]
        )
        if prev_total:
            yoy = (total - prev_total) / prev_total * 100

    return {
        "total": total,
        "yoy_pct": yoy,
        "arrest_rate": float(row["arrest_rate"]) * 100 if total else 0.0,
        "domestic_rate": float(row["domestic_rate"]) * 100 if total else 0.0,
        "top_type": top["primary_type"],
        "top_district": top["district"],
    }


@st.cache_data(ttl=3600, max_entries=64)
def get_monthly_trend(year_range, districts=(), types=(), arrest=None, domestic=None):
    where, params = _where(year_range, districts, types, arrest, domestic)
    df = _run(
        f"SELECT date_trunc('month', datetime) AS month, COUNT(*) AS cases "
        f"FROM {SRC} WHERE {where} GROUP BY 1 ORDER BY 1",
        params,
    )
    end = get_data_end()
    if not end.is_month_end:
        df = df[df["month"] < end.to_period("M").to_timestamp()]
    out = pl.from_pandas(df).with_columns(pl.col("cases").rolling_mean(12).alias("ma12"))
    return out.to_pandas()


@st.cache_data(ttl=3600, max_entries=64)
def get_hour_heatmap(year_range, districts=(), types=(), arrest=None, domestic=None):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT isodow(datetime) AS dow, hour(datetime) AS hour, COUNT(*) AS cases "
        f"FROM {SRC} WHERE {where} GROUP BY 1, 2 ORDER BY 1, 2",
        params,
    )


@st.cache_data(ttl=3600, max_entries=64)
def get_type_arrest_gap(
    year_range, districts=(), types=(), arrest=None, domestic=None, top_n=10
):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT primary_type, COUNT(*) AS cases, AVG(arrest::INT) * 100 AS arrest_rate "
        f"FROM {SRC} WHERE {where} GROUP BY 1 ORDER BY cases DESC LIMIT {int(top_n)}",
        params,
    )


@st.cache_data(ttl=3600, max_entries=64)
def get_daily_by_district(
    year_range, districts=(), types=(), arrest=None, domestic=None
):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT CAST(date_trunc('day', datetime) AS DATE) AS day, district, COUNT(*) AS cases "
        f"FROM {SRC} WHERE {where} AND district IS NOT NULL GROUP BY 1, 2",
        params,
    )


@st.cache_data(ttl=3600, max_entries=64)
def get_spatial_grid(
    year_range, districts=(), types=(), arrest=None, domestic=None, limit=5000
):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT ROUND(latitude, 3) AS lat, ROUND(longitude, 3) AS lon, COUNT(*) AS cases "
        f"FROM {SRC} WHERE {where} GROUP BY 1, 2 ORDER BY cases DESC LIMIT {int(limit)}",
        params,
    )


@st.cache_data(ttl=3600, max_entries=64)
def get_top_community(
    year_range, districts=(), types=(), arrest=None, domestic=None, top_n=10
):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT community_area, COUNT(*) AS cases FROM {SRC} "
        f"WHERE {where} AND community_area IS NOT NULL "
        f"GROUP BY 1 ORDER BY cases DESC LIMIT {int(top_n)}",
        params,
    )


@st.cache_data(ttl=3600, max_entries=64)
def get_top_location(
    year_range, districts=(), types=(), arrest=None, domestic=None, top_n=10
):
    where, params = _where(year_range, districts, types, arrest, domestic)
    return _run(
        f"SELECT location_description, COUNT(*) AS cases FROM {SRC} "
        f"WHERE {where} AND location_description IS NOT NULL "
        f"GROUP BY 1 ORDER BY cases DESC LIMIT {int(top_n)}",
        params,
    )