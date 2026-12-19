"""Offline training script for Chicago Crime arrest probability model.

Generates models/model_report.json following the frontend contract using a
chronological train/test split (2020-2023 train, 2024 test) to avoid leakage.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

LOCAL_GLOB = "data/processed/chicago_crimes/year=*/data.parquet"
HF_GLOB = "hf://datasets/3cdiqolbu/chicago-crime-clean/chicago_crimes/year=*/data.parquet"
OUTPUT_PATH = Path("models/model_report.json")

TRAIN_START_YEAR = 2020
TRAIN_END_YEAR = 2023
TEST_YEAR = 2024
TOP_LOCATIONS = 40
RANDOM_STATE = 42

CAT_COLS = ["primary_type", "location_description", "district", "community_area"]
NUM_COLS = ["domestic", "hour", "dayofweek", "month"]
FEATURE_COLS = CAT_COLS + NUM_COLS

FEATURE_LABELS = {
    "primary_type": "Jenis kejahatan",
    "location_description": "Jenis lokasi kejadian",
    "district": "Distrik kepolisian",
    "community_area": "Area komunitas",
    "domestic": "Kasus domestik",
    "hour": "Jam kejadian",
    "dayofweek": "Hari dalam minggu",
    "month": "Bulan kejadian",
}


def resolve_data_glob() -> str:
    env_glob = os.getenv("CRIME_DATA_GLOB")
    if env_glob:
        return env_glob
    if list(Path(".").glob(LOCAL_GLOB)):
        return LOCAL_GLOB
    return HF_GLOB


def load_crime_dataset(data_glob: str, start_year: int, end_year: int) -> pd.DataFrame:
    con = duckdb.connect()
    sql = f"""
        SELECT
            CAST(year AS INTEGER) AS year,
            COALESCE(NULLIF(TRIM(primary_type), ''), 'UNKNOWN') AS primary_type,
            COALESCE(NULLIF(TRIM(location_description), ''), 'UNKNOWN') AS location_description,
            COALESCE(CAST(district AS VARCHAR), 'UNKNOWN') AS district,
            COALESCE(CAST(community_area AS VARCHAR), 'UNKNOWN') AS community_area,
            CAST(COALESCE(domestic, FALSE) AS INTEGER) AS domestic,
            CAST(EXTRACT(HOUR FROM datetime) AS INTEGER) AS hour,
            CAST(EXTRACT(DOW FROM datetime) AS INTEGER) AS dayofweek,
            CAST(EXTRACT(MONTH FROM datetime) AS INTEGER) AS month,
            CAST(arrest AS INTEGER) AS arrest
        FROM read_parquet('{data_glob}', hive_partitioning=true)
        WHERE year BETWEEN ? AND ?
          AND arrest IS NOT NULL
          AND datetime IS NOT NULL
    """
    return con.execute(sql, [start_year, end_year]).df()


def cap_top_categories(
    train_series: pd.Series, test_series: pd.Series, top_n: int = TOP_LOCATIONS
) -> tuple[pd.Series, pd.Series]:
    top_values = set(train_series.value_counts().nlargest(top_n).index)
    train_capped = train_series.where(train_series.isin(top_values), "OTHER")
    test_capped = test_series.where(test_series.isin(top_values), "OTHER")
    return train_capped, test_capped


def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value",
                    unknown_value=np.nan,
                    encoded_missing_value=np.nan,
                ),
                CAT_COLS,
            ),
            ("num", "passthrough", NUM_COLS),
        ]
    )
    clf = HistGradientBoostingClassifier(
        max_iter=200,
        max_depth=8,
        learning_rate=0.08,
        l2_regularization=1.0,
        class_weight="balanced",
        categorical_features=list(range(len(CAT_COLS))),
        random_state=RANDOM_STATE,
    )
    return Pipeline([("prep", preprocessor), ("clf", clf)])


def compute_feature_importance(
    model: Pipeline, x_test: pd.DataFrame, y_test: pd.Series, sample_size: int = 25000
) -> list[dict[str, float | str]]:
    if len(x_test) > sample_size:
        sample_idx = x_test.sample(n=sample_size, random_state=RANDOM_STATE).index
        x_eval = x_test.loc[sample_idx]
        y_eval = y_test.loc[sample_idx]
    else:
        x_eval, y_eval = x_test, y_test

    perm = permutation_importance(
        model,
        x_eval,
        y_eval,
        scoring="roc_auc",
        n_repeats=5,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    raw = np.maximum(perm.importances_mean, 0.0)
    total = float(raw.sum())
    weights = raw / total if total > 0 else np.zeros_like(raw)

    items = [
        {
            "feature": FEATURE_LABELS[col],
            "importance": round(float(score), 4),
        }
        for col, score in zip(FEATURE_COLS, weights)
    ]
    return sorted(items, key=lambda item: item["importance"], reverse=True)


def train_and_export(output_path: Path = OUTPUT_PATH) -> dict:
    data_glob = resolve_data_glob()
    print(f"Memuat data {TRAIN_START_YEAR}-{TEST_YEAR} dari: {data_glob}")
    df = load_crime_dataset(data_glob, TRAIN_START_YEAR, TEST_YEAR)

    train_df = df[df["year"] <= TRAIN_END_YEAR].copy()
    test_df = df[df["year"] == TEST_YEAR].copy()
    if train_df.empty or test_df.empty:
        raise ValueError("Data latih atau data uji kosong; periksa rentang tahun dataset.")

    train_df["location_description"], test_df["location_description"] = cap_top_categories(
        train_df["location_description"], test_df["location_description"]
    )

    x_train, y_train = train_df[FEATURE_COLS], train_df["arrest"]
    x_test, y_test = test_df[FEATURE_COLS], test_df["arrest"]

    print(
        f"Melatih HistGradientBoostingClassifier pada {len(x_train):,} baris latih "
        f"({TRAIN_START_YEAR}-{TRAIN_END_YEAR}) dan {len(x_test):,} baris uji ({TEST_YEAR})..."
    )
    model = build_pipeline()
    model.fit(x_train, y_train)

    y_prob = model.predict_proba(x_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_test, y_pred, labels=[0, 1]).ravel()
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
    }

    print("Menghitung permutation feature importance pada data uji...")
    importance = compute_feature_importance(model, x_test, y_test)

    report = {
        "title": "Prediksi peluang penangkapan",
        "description": (
            f"Model HistGradientBoostingClassifier (class_weight=balanced) memprediksi "
            f"peluang penangkapan (arrest) dari 8 fitur konteks kejadian. "
            f"Dilatih secara kronologis pada data {TRAIN_START_YEAR}-{TRAIN_END_YEAR} "
            f"({len(x_train):,} kasus) dan dievaluasi pada data {TEST_YEAR} "
            f"({len(x_test):,} kasus) untuk mencegah data leakage."
        ),
        "metrics": metrics,
        "feature_importance": importance,
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Laporan evaluasi berhasil disimpan ke {output_path}")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


if __name__ == "__main__":
    train_and_export()