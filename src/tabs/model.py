import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.tabs.common import fmt_int, fmt_pct, insight, show

REPORT_PATH = Path("models/model_report.json")
METRIC_LABELS = {
    "accuracy": "Accuracy",
    "precision": "Precision",
    "recall": "Recall",
    "f1": "F1-score",
    "roc_auc": "ROC-AUC",
}


@st.cache_data(ttl=3600)
def _load_report():
    if not REPORT_PATH.exists():
        return None
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def _fmt(x):
    return f"{x:.4f}".replace(".", ",")


def _importance(report):
    imp = pd.DataFrame(report.get("feature_importance", []))
    if imp.empty:
        return imp
    imp["importance"] = imp["importance"].clip(lower=0)
    total = imp["importance"].sum()
    if not total:
        return pd.DataFrame()
    imp["persen"] = imp["importance"] / total * 100
    return imp.sort_values("persen").tail(10)


def _insight(metrics, imp):
    if imp.empty or not metrics:
        return
    top = imp.iloc[-1]
    text = f"Fitur yang paling berpengaruh adalah {top['feature']} ({fmt_pct(top['persen'])})."
    if "roc_auc" in metrics:
        text = f"Model mencapai ROC-AUC {_fmt(metrics['roc_auc'])} pada data uji. " + text
    if "recall" in metrics:
        text += (
            f" Recall {fmt_pct(metrics['recall'] * 100)} berarti model berhasil mendeteksi "
            "sebanyak itu dari kasus yang benar-benar berujung penangkapan."
        )
    if "precision" in metrics and metrics["precision"] < 0.5:
        text += (
            f" Precision hanya {fmt_pct(metrics['precision'] * 100)}, artinya banyak prediksi "
            "ditangkap yang meleset, sehingga hasil ini lebih tepat dipakai untuk memahami faktor "
            "penentu penindakan daripada sebagai dasar keputusan operasional per kasus."
        )
    insight("Insight 7: Faktor penentu penangkapan", text)


def render(filters):
    report = _load_report()
    if report is None:
        st.info("Laporan model belum tersedia di models/model_report.json.")
        return

    st.subheader(report.get("title", "Model prediksi peluang penangkapan"))
    st.caption(
        report.get("description", "")
        + " Evaluasi model bersifat global dan tidak terpengaruh filter sidebar."
    )

    metrics = report.get("metrics", {})
    shown = [(label, metrics[key]) for key, label in METRIC_LABELS.items() if key in metrics]
    if shown:
        for col, (label, value) in zip(st.columns(len(shown)), shown):
            col.metric(label, _fmt(value))

    imp = _importance(report)
    if not imp.empty:
        fig = px.bar(
            imp,
            x="persen",
            y="feature",
            orientation="h",
            text=imp["persen"].round(1).astype(str) + "%",
            labels={"persen": "Kontribusi relatif (%)", "feature": "Fitur"},
            title="Kontribusi Relatif Fitur terhadap Prediksi Penangkapan",
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(margin=dict(l=10, r=40, t=60, b=10), height=420)
        show(fig)

    cm = report.get("confusion_matrix")
    if cm:
        fig = px.imshow(
            cm,
            x=["Prediksi: tidak ditangkap", "Prediksi: ditangkap"],
            y=["Aktual: tidak ditangkap", "Aktual: ditangkap"],
            color_continuous_scale="Blues",
            labels=dict(x="Prediksi", y="Aktual", color="Jumlah"),
            title="Confusion Matrix pada Data Uji",
        )
        fig.update_traces(
            text=[[fmt_int(v) for v in row] for row in cm],
            texttemplate="%{text}",
        )
        fig.update_layout(margin=dict(l=10, r=10, t=60, b=10), height=380)
        show(fig)

    _insight(metrics, imp)