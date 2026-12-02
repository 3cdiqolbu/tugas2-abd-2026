import streamlit as st

from src import queries as q

ARREST_OPTIONS = {"Semua": None, "Arrested": True, "Not Arrested": False}
DOMESTIC_OPTIONS = {"Semua": None, "Domestic": True, "Non-Domestic": False}


def sidebar_filters():
    st.sidebar.header("Filter")

    try:
        y0, y1 = q.get_year_bounds()
        type_options = q.get_primary_types()
    except Exception as exc:
        st.error(
            "Data Parquet tidak ditemukan. Jalankan `python -m src.utils --download-hf` "
            "agar folder `data/processed/chicago_crimes/year=*/data.parquet` tersedia."
        )
        st.exception(exc)
        st.stop()

    if y0 == y1:
        year_range = (y0, y1)
        st.sidebar.caption(f"Data tersedia untuk tahun {y0}.")
    else:
        default = (max(y0, y1 - 4), y1)
        year_range = st.sidebar.slider("Rentang tahun", y0, y1, default)

    types = st.sidebar.multiselect(
        "Kategori kejahatan", type_options, help="Kosong berarti semua kategori."
    )
    districts = st.sidebar.multiselect(
        "Distrik kepolisian", list(range(1, 26)), help="Kosong berarti semua distrik."
    )
    arrest = ARREST_OPTIONS[st.sidebar.selectbox("Status penangkapan", list(ARREST_OPTIONS))]
    domestic = DOMESTIC_OPTIONS[st.sidebar.selectbox("Kasus domestik", list(DOMESTIC_OPTIONS))]

    return {
        "year_range": tuple(year_range),
        "districts": tuple(districts),
        "types": tuple(types),
        "arrest": arrest,
        "domestic": domestic,
    }