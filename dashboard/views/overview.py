"""Overview page: KPI cards now; charts and the map arrive in the next step."""

import streamlit as st

from dashboard import data
from dashboard.components.kpi import render_kpis
from dashboard.formatting import format_period
from dashboard.i18n import t
from dashboard.logic import INDICATOR_BY_KEY, select
from dashboard.state import get_filters


def render() -> None:
    lang = st.session_state["lang"]
    filters = get_filters()
    df = data.load_indicators()

    st.title(t("app_title"))
    st.subheader(t(f"ind_{filters.indicator}"))
    render_kpis(df, filters, lang)

    selection = select(df, filters)
    st.subheader(t("preview_header"))
    if selection["value"].notna().sum() == 0:
        st.info(t("no_data_message"))
    else:
        names = data.region_names(lang)
        table = selection.assign(
            **{
                t("col_region"): selection["region_code"].map(names),
                t("col_period"): selection["period"].map(
                    lambda p: format_period(p, filters.period_type, lang)
                ),
            }
        ).rename(columns={"value": t("col_value"), "status": t("col_status")})
        decimals = 1 if INDICATOR_BY_KEY[filters.indicator].kind == "index" else 0
        st.dataframe(
            table[[t("col_region"), t("col_period"), t("col_value"), t("col_status")]],
            hide_index=True,
            width="stretch",
            column_config={t("col_value"): st.column_config.NumberColumn(format=f"%.{decimals}f")},
        )
    st.caption(t("source_caption"))
