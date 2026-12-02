import inspect

import streamlit as st

_HAS_WIDTH = "width" in inspect.signature(st.plotly_chart).parameters


def show(fig):
    if _HAS_WIDTH:
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)