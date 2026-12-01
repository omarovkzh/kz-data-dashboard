"""Data & Methodology page (placeholder; the full page is built in a later step)."""

import streamlit as st

from dashboard.i18n import t


def render() -> None:
    st.title(t("nav_methodology"))
    st.info("Coming soon / Скоро.")
