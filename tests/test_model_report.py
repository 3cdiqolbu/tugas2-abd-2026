import json
from pathlib import Path

import pandas as pd

from src.train import FEATURE_COLS, build_pipeline, cap_top_categories

REPORT_PATH = Path("models/model_report.json")


def test_model_report_contract():
    assert REPORT_PATH.exists(), "models/model_report.json belum dibuat (jalankan src/train.py)"
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))

    for key in ("title", "description", "metrics", "feature_importance", "confusion_matrix"):
        assert key in report, f"Key wajib '{key}' tidak ditemukan"

    assert isinstance(report["title"], str) and report["title"].strip()
    assert isinstance(report["description"], str) and report["description"].strip()

    expected_metrics = {"accuracy", "precision", "recall", "f1", "roc_auc"}
    assert set(report["metrics"].keys()) == expected_metrics
    for name, val in report["metrics"].items():
        assert isinstance(val, (int, float)), f"Metrik {name} bukan angka"
        assert 0.0 <= val <= 1.0, f"Metrik {name}={val} di luar rentang [0, 1]"

    fi = report["feature_importance"]
    assert isinstance(fi, list) and len(fi) == len(FEATURE_COLS)
    scores = [item["importance"] for item in fi]
    assert scores == sorted(scores, reverse=True), "feature_importance harus terurut menurun"
    for item in fi:
        assert isinstance(item["feature"], str) and item["feature"].strip()
        assert 0.0 <= item["importance"] <= 1.0

    cm = report["confusion_matrix"]
    assert isinstance(cm, list) and len(cm) == 2
    assert all(isinstance(row, list) and len(row) == 2 for row in cm)
    flat = [cell for row in cm for cell in row]
    assert all(isinstance(cell, int) and cell >= 0 for cell in flat)
    assert sum(flat) > 0


def test_cap_top_categories_and_pipeline_smoke():
    train_s = pd.Series(["STREET", "STREET", "RESIDENCE", "APARTMENT", "ALLEY"])
    test_s = pd.Series(["STREET", "UNSEEN_PLACE"])
    tr_cap, te_cap = cap_top_categories(train_s, test_s, top_n=2)
    assert set(tr_cap.unique()).issubset({"STREET", "RESIDENCE", "APARTMENT", "ALLEY", "OTHER"})
    assert te_cap.iloc[1] == "OTHER"

    pipe = build_pipeline()
    assert "prep" in pipe.named_steps and "clf" in pipe.named_steps