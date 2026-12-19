import inspect

import streamlit as st

_HAS_WIDTH = "width" in inspect.signature(st.plotly_chart).parameters

MONTHS = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]


def show(fig):
    if _HAS_WIDTH:
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)


def fmt_int(n):
    return f"{int(n):,}".replace(",", ".")


def fmt_pct(x, digits=1):
    return f"{x:.{digits}f}".replace(".", ",") + "%"


def fmt_signed(x, digits=1):
    return f"{x:+.{digits}f}".replace(".", ",") + "%"


def insight(title, body):
    st.info(f"**{title}**\n\n{body}", icon="💡")