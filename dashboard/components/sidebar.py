"""Sidebar: language switch and the filters shared by every page.

Streamlit identifies a widget with a `key` by that key alone, so after a language switch a
keyed selectbox would keep showing the old language. We therefore put the language into each
widget key and remember the user's choice under language-neutral `sel_*` session keys. That
way switching language redraws the labels but keeps every selection.
"""

import pandas as pd
import streamlit as st

from dashboard import data
from dashboard.i18n import DEFAULT_LANG, LANGUAGES, t, translate
from dashboard.logic import (
    DEFAULT_REGIONS,
    INDICATORS,
    Filters,
    current_unit_codes,
    period_types_for,
    year_bounds,
)


def language_selector() -> str:
    """Radio in the sidebar; the choice lives in session state under the key 'lang'."""
    st.sidebar.radio(
        "Язык / Language",
        LANGUAGES,
        key="lang",
        format_func=str.upper,
        horizontal=True,
    )
    return str(st.session_state.get("lang", DEFAULT_LANG))


def filter_sidebar(df: pd.DataFrame, lang: str) -> Filters:
    """Render the filters and return the current selection."""
    memory = st.session_state
    st.sidebar.header(t("filters_header"))

    indicator_keys = [info.key for info in INDICATORS]
    saved = memory.get("sel_indicator", indicator_keys[0])
    indicator = st.sidebar.selectbox(
        t("filter_indicator"),
        indicator_keys,
        index=indicator_keys.index(saved),
        # `lang` is bound here instead of read from session state inside the callback, so the
        # function gives the same answer wherever Streamlit (or a test) calls it.
        format_func=lambda key: translate(f"ind_{key}", lang),
        key=f"indicator_{lang}",
    )
    memory["sel_indicator"] = indicator

    period_types = period_types_for(df, indicator)
    saved_type = memory.get("sel_period_type")
    period_type = st.sidebar.selectbox(
        t("filter_period_type"),
        period_types,
        index=period_types.index(saved_type) if saved_type in period_types else 0,
        format_func=lambda pt: translate(f"period_{pt}", lang),
        disabled=len(period_types) == 1,
        key=f"period_type_{lang}_{indicator}",
    )
    memory["sel_period_type"] = period_type

    # The year range is only kept while the indicator and frequency stay the same: other
    # series have different first and last years, so a fresh full range is the right default.
    first, last = year_bounds(df, indicator, period_type)
    saved_range = memory.get("sel_years")
    same_series = memory.get("sel_years_for") == (indicator, period_type)
    default_range = saved_range if saved_range and same_series else (first, last)
    year_range = st.sidebar.slider(
        t("filter_years"),
        first,
        last,
        default_range,
        key=f"years_{lang}_{indicator}_{period_type}",
    )
    memory["sel_years"] = year_range
    memory["sel_years_for"] = (indicator, period_type)

    names = data.region_names(lang)
    options = sorted(current_unit_codes(data.load_regions()), key=lambda code: names[code])
    regions = st.sidebar.multiselect(
        t("filter_regions"),
        options,
        default=memory.get("sel_regions", list(DEFAULT_REGIONS)),
        format_func=lambda code: names[code],
        help=t("filter_regions_help"),
        key=f"regions_{lang}",
    )
    memory["sel_regions"] = regions
    return Filters(indicator, period_type, (year_range[0], year_range[1]), tuple(regions))
