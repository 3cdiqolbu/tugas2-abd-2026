import inspect

import streamlit as st

from src import queries as q
from src.tabs.common import fmt_int

_HAS_WIDTH = "width" in inspect.signature(st.dataframe).parameters


@st.cache_data(ttl=3600, max_entries=64)
def _get_summary_table(year_range, districts=(), types=(), arrest=None, domestic=None):
    where, params = q._where(year_range, districts, types, arrest, domestic)
    return q._run(
        f"SELECT year AS tahun, district AS distrik, primary_type AS kategori, "
        f"COUNT(*) AS total_kasus, ROUND(AVG(arrest::INT) * 100, 2) AS arrest_rate_pct "
        f"FROM {q.SRC} "
        f"WHERE {where} AND district IS NOT NULL AND primary_type IS NOT NULL "
        f"GROUP BY 1, 2, 3 "
        f"ORDER BY tahun DESC, total_kasus DESC",
        params,
    )


def render(filters):
    st.subheader("Ringkasan kasus per tahun, distrik, dan kategori")

    df = _get_summary_table(**filters)
    if df.empty:
        st.info("Tidak ada data ringkasan untuk filter yang dipilih.")
        return

    display_df = df.copy()
    display_df["tahun"] = display_df["tahun"].astype(int)
    display_df["distrik"] = display_df["distrik"].astype(int)

    col_info, col_btn = st.columns([3, 1])
    with col_info:
        st.caption(
            f"Total {fmt_int(len(display_df))} baris agregasi "
            f"({fmt_int(display_df['total_kasus'].sum())} kasus terhitung). "
            "Tabel dan unduhan hanya berisi data agregat, bukan data per kejadian."
        )
    with col_btn:
        csv_bytes = display_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download CSV",
            data=csv_bytes,
            file_name="chicago_crime_summary.csv",
            mime="text/csv",
        )

    table_df = display_df.rename(
        columns={
            "tahun": "Tahun",
            "distrik": "Distrik",
            "kategori": "Kategori",
            "total_kasus": "Total Kasus",
            "arrest_rate_pct": "Arrest Rate (%)",
        }
    )

    if _HAS_WIDTH:
        st.dataframe(table_df, width="stretch", hide_index=True)
    else:
        st.dataframe(table_df, use_container_width=True, hide_index=True)