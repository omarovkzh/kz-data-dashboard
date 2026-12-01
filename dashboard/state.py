"""Shares the sidebar selection between the entry script and the pages."""

import streamlit as st

from dashboard.logic import Filters

_KEY = "active_filters"


def set_filters(filters: Filters) -> None:
    st.session_state[_KEY] = filters


def get_filters() -> Filters:
    return st.session_state[_KEY]
