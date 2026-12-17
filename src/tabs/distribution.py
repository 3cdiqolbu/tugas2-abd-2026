import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src import queries as q
from src.tabs.common import show


def _gap(filters):
    df = q.get_type_arrest_gap(**filters)
    if df.empty:
        st.info("Tidak ada data untuk filter yang dipilih.")
        return
    df = df.sort_values("cases")
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04)
    fig.add_trace(go.Bar(x=df["cases"], y=df["primary_type"], orientation="h"), row=1, col=1)
    fig.add_trace(
        go.Bar(
            x=df["arrest_rate"],
            y=df["primary_type"],
            orientation="h",
            text=df["arrest_rate"].round(1).astype(str) + "%",
            textposition="outside",
            marker=dict(color=df["arrest_rate"], colorscale="RdYlGn", cmin=0, cmax=100),
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Jumlah kasus", row=1, col=1)
    fig.update_xaxes(title_text="Arrest rate (%)", range=[0, 115], row=1, col=2)
    fig.update_yaxes(title_text="Kategori kejahatan", row=1, col=1)
    fig.update_layout(
        title="Top 10 Kategori Kejahatan: Volume Kasus dan Arrest Rate",
        showlegend=False,
        height=500,
        margin=dict(l=10, r=10, t=60, b=10),
    )
    show(fig)


def _box(filters):
    df = q.get_daily_by_district(**filters)
    if df.empty:
        st.info("Tidak ada data untuk filter yang dipilih.")
        return
    df["distrik"] = df["district"].astype(int).astype(str).str.zfill(2)
    order = sorted(df["distrik"].unique())
    fig = px.box(
        df,
        x="distrik",
        y="cases",
        points=False,
        category_orders={"distrik": order},
        labels={"distrik": "Distrik", "cases": "Insiden per hari"},
        title="Distribusi Insiden Harian per Distrik",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=60, b=10), height=440)
    fig.update_xaxes(type="category")
    show(fig)


def render(filters):
    st.subheader("Top 10 kategori dan kesenjangan penindakan")
    _gap(filters)
    st.subheader("Distribusi insiden harian per distrik")
    _box(filters)