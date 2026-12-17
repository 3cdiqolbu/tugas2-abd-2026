import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import queries as q
from src.tabs.common import show

DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _trend(filters):
    df = q.get_monthly_trend(**filters)
    if df.empty:
        st.info("Tidak ada data untuk filter yang dipilih.")
        return
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["month"], y=df["cases"], mode="lines", name="Kasus bulanan"))
    fig.add_trace(
        go.Scatter(
            x=df["month"],
            y=df["ma12"],
            mode="lines",
            name="Rata-rata bergerak 12 bulan",
            line=dict(width=3),
        )
    )
    fig.update_layout(
        title="Tren Jumlah Kasus Bulanan",
        xaxis=dict(title="Bulan", rangeslider=dict(visible=True)),
        yaxis_title="Jumlah kasus",
        legend=dict(orientation="h", x=1, xanchor="right", y=1.02, yanchor="bottom"),
        margin=dict(l=10, r=10, t=70, b=10),
        height=450,
    )
    show(fig)


def _heatmap(filters):
    df = q.get_hour_heatmap(**filters)
    if df.empty:
        st.info("Tidak ada data untuk filter yang dipilih.")
        return
    pivot = (
        df.pivot(index="dow", columns="hour", values="cases")
        .reindex(index=range(1, 8), columns=range(24))
        .fillna(0)
    )
    fig = px.imshow(
        pivot.values,
        x=[f"{h:02d}" for h in range(24)],
        y=DAYS,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        labels=dict(x="Jam kejadian", y="Hari", color="Kasus"),
        title="Heatmap Jumlah Kasus berdasarkan Hari dan Jam",
    )
    fig.update_layout(margin=dict(l=10, r=10, t=60, b=10), height=400)
    show(fig)


def render(filters):
    st.subheader("Tren bulanan")
    _trend(filters)
    st.subheader("Heatmap hari dan jam kejadian")
    _heatmap(filters)