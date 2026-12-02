"""Region profile: how one region's wage compares with living costs, inflation and activities."""

import streamlit as st

from dashboard import data
from dashboard.charts import (
    median_by_activity_figure,
    ratio_figure,
    real_wage_figure,
    wage_vs_subsistence_figure,
)
from dashboard.components.kpi import render_profile_kpis
from dashboard.i18n import t
from dashboard.logic import COUNTRY, DEFAULT_REGIONS, current_unit_codes


def _choose_region(lang: str, names: dict[str, str]) -> str:
    """Region selector; the choice is remembered across language switches (see sidebar.py)."""
    units = sorted(current_unit_codes(data.load_regions()), key=lambda code: names[code])
    options = [COUNTRY, *units]
    memory = st.session_state
    saved = memory.get("sel_profile_region") or (memory.get("sel_regions") or DEFAULT_REGIONS)[0]
    region = st.selectbox(
        t("profile_region"),
        options,
        index=options.index(saved) if saved in options else 0,
        format_func=lambda code: names[code],
        key=f"profile_region_{lang}",
    )
    memory["sel_profile_region"] = region
    return str(region)


def render() -> None:
    lang = st.session_state["lang"]
    names = data.region_names(lang)
    df = data.load_indicators()
    median = data.load_median()

    region = _choose_region(lang, names)
    st.title(names[region])
    render_profile_kpis(df, region, lang)

    st.plotly_chart(wage_vs_subsistence_figure(df, region, names, lang), width="stretch")
    ratio_column, real_column = st.columns(2)
    with ratio_column:
        st.plotly_chart(ratio_figure(df, region, names, lang), width="stretch")
        st.caption(t("profile_ratio_note"))
    with real_column:
        st.plotly_chart(real_wage_figure(df, region, names, lang), width="stretch")
        st.caption(t("chart_boundary_caption"))

    years = sorted(
        median.loc[(median["region_code"] == region) & median["value"].notna(), "period"]
        .dt.year.unique()
        .tolist(),
        reverse=True,
    )
    if not years:
        st.info(t("no_median_data"))
    else:
        year = st.selectbox(t("profile_median_year"), years, key=f"profile_year_{lang}_{region}")
        figure = median_by_activity_figure(median, region, int(year), lang)
        if figure is None:
            st.info(t("no_median_data"))
        else:
            st.plotly_chart(figure, width="stretch")
            st.caption(t("profile_median_note"))
    st.caption(t("source_caption"))
