import streamlit as st

from src import queries as q
from src.filters import sidebar_filters
from src.tabs import distribution, insights, model, spatial, table, temporal
from src.tabs.common import fmt_int, fmt_pct

st.set_page_config(
    page_title="Wind City - Chicago Crime Intelligence",
    page_icon="📊",
    layout="wide",
)


def render_kpi(filters):
    kpi = q.get_kpi(**filters)
    c1, c2, c3, c4 = st.columns(4)

    delta = None if kpi["yoy_pct"] is None else f"{kpi['yoy_pct']:+.1f}%"
    c1.metric("Total insiden", fmt_int(kpi["total"]), delta=delta, delta_color="inverse")
    c2.metric("Arrest rate", fmt_pct(kpi["arrest_rate"], 2))
    c3.metric("Proporsi domestik", fmt_pct(kpi["domestic_rate"], 2))

    top_type = kpi["top_type"]
    district = kpi["top_district"]
    district = "-" if district is None or district != district else int(district)
    c4.metric("Kategori teratas", str(top_type).title() if top_type else "-")
    c4.caption(f"Distrik teratas: {district}")
    return kpi


def main():
    st.title("Chicago Crime Intelligence Dashboard")
    st.caption("Analisis spasio-temporal dan evaluasi efektivitas penindakan kriminalitas")

    filters = sidebar_filters()
    kpi = render_kpi(filters)

    if kpi["total"] == 0:
        st.warning(
            "Tidak ada data untuk kombinasi filter yang dipilih. "
            "Longgarkan filter di sidebar, misalnya kosongkan kategori atau distrik."
        )
        st.stop()

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Tren temporal", "Distribusi dan penindakan", "Peta spasial", "Tabel data", "Model prediksi"]
    )
    with tab1:
        temporal.render(filters)
        st.subheader("Insight")
        insights.trend(filters)
        insights.seasonality(filters)
        insights.peak_time(filters)
    with tab2:
        distribution.render(filters)
        st.subheader("Insight")
        insights.arrest_gap(filters)
        insights.district_load(filters)
    with tab3:
        spatial.render(filters)
        st.subheader("Insight")
        insights.spatial(filters)
    with tab4:
        table.render(filters)
    with tab5:
        model.render(filters)


main()