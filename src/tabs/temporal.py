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
        xaxis=dict(rangeslider=dict(visible=True)),
        yaxis_title="Jumlah kasus",
        legend=dict(orientation="h", y=1.12),
        margin=dict(l=10, r=10, t=30, b=10),
        height=420,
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
        labels=dict(x="Jam", y="Hari", color="Kasus"),
    )
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=380)
    show(fig)

    masked = pivot.copy()
    masked[[0, 12]] = 0
    dow, hour = divmod(int(masked.values.argmax()), 24)
    st.caption(
        f"Waktu paling rawan di luar pukul 00.00 dan 12.00: {DAYS[dow]} pukul {hour:02d}.00. "
        "Pukul 00.00 dan 12.00 dikecualikan karena diduga sering terisi sebagai waktu "
        "default ketika jam kejadian tidak diketahui."
    )


def render(filters):
    st.subheader("Tren bulanan")
    _trend(filters)
    st.subheader("Heatmap hari dan jam kejadian")
    _heatmap(filters)