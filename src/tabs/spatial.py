import plotly.express as px
import streamlit as st

from src import queries as q
from src.tabs.common import show


def _density_map(filters):
    df = q.get_spatial_grid(**filters)
    if df.empty:
        st.info("Tidak ada data koordinat untuk filter yang dipilih.")
        return

    fig = px.density_map(
        df,
        lat="lat",
        lon="lon",
        z="cases",
        radius=10,
        center=dict(lat=41.84, lon=-87.68),
        zoom=9.5,
        map_style="open-street-map",
        color_continuous_scale="YlOrRd",
        labels=dict(lat="Lintang", lon="Bujur", cases="Kasus"),
        title="Peta Kepadatan Kejadian Kriminal di Chicago",
    )
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), height=480)
    show(fig)
    st.caption(
        f"Menampilkan hingga {len(df):,} titik grid koordinat (pembulatan 3 desimal) "
        "dengan kepadatan kasus tertinggi.".replace(",", ".")
    )


def _top_community(filters):
    df = q.get_top_community(**filters)
    if df.empty:
        st.info("Tidak ada data community area untuk filter yang dipilih.")
        return

    plot_df = df.iloc[::-1].copy()
    plot_df["area_label"] = "Area " + plot_df["community_area"].astype(int).astype(str)

    fig = px.bar(
        plot_df,
        x="cases",
        y="area_label",
        orientation="h",
        text="cases",
        color="cases",
        color_continuous_scale="Blues",
        labels=dict(cases="Jumlah kasus", area_label="Community Area"),
        title="Top 10 Community Area dengan Kasus Terbanyak",
    )
    fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Jumlah kasus",
        yaxis_title="Community Area",
        margin=dict(l=10, r=55, t=60, b=10),
        height=400,
    )
    show(fig)


def _top_location(filters):
    df = q.get_top_location(**filters)
    if df.empty:
        st.info("Tidak ada data lokasi kejadian untuk filter yang dipilih.")
        return

    plot_df = df.iloc[::-1].copy()

    fig = px.bar(
        plot_df,
        x="cases",
        y="location_description",
        orientation="h",
        text="cases",
        color="cases",
        color_continuous_scale="Teal",
        labels=dict(cases="Jumlah kasus", location_description="Lokasi kejadian"),
        title="Top 10 Jenis Lokasi Kejadian",
    )
    fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Jumlah kasus",
        yaxis_title="Lokasi kejadian",
        margin=dict(l=10, r=55, t=60, b=10),
        height=400,
    )
    show(fig)


def render(filters):
    st.subheader("Peta kepadatan kejadian (Chicago)")
    _density_map(filters)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 community area")
        _top_community(filters)
    with col2:
        st.subheader("Top 10 lokasi kejadian")
        _top_location(filters)