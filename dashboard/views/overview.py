"""Overview page: KPI cards, trend chart, regional comparison and map."""

import streamlit as st

from dashboard import data
from dashboard.charts import regional_bar_figure, regional_map_figure, time_series_figure
from dashboard.components.kpi import render_kpis
from dashboard.export import build_csv, csv_filename
from dashboard.formatting import format_period
from dashboard.i18n import t
from dashboard.logic import (
    COUNTRY,
    INDICATOR_BY_KEY,
    compute_kpi,
    current_unit_codes,
    select,
    snapshot,
)
from dashboard.state import get_filters
from dashboard.tables import source_titles


def render() -> None:
    lang = st.session_state["lang"]
    filters = get_filters()
    df = data.load_indicators()
    names = data.region_names(lang)

    st.title(t("app_title"))
    st.subheader(t(f"ind_{filters.indicator}"))
    render_kpis(df, filters, lang)

    st.plotly_chart(time_series_figure(df, filters, names, lang), width="stretch")
    st.caption(t("chart_boundary_caption"))

    snap = snapshot(df, filters, current_unit_codes(data.load_regions()))
    if snap is None:
        st.info(t("no_data_message"))
    else:
        national = compute_kpi(
            df, filters.indicator, filters.period_type, COUNTRY, period=snap.period
        )
        # Stacked, not side by side: 20 long region names plus value labels need the full width
        # (in half-width columns the bars shrank to slivers and the labels were clipped).
        st.plotly_chart(
            regional_map_figure(snap, filters, names, lang, data.load_geojson()),
            width="stretch",
            # Without this the mouse wheel zooms the map while the visitor scrolls the page.
            config={"scrollZoom": False},
        )
        st.caption(t("chart_map_credit"))
        st.plotly_chart(
            regional_bar_figure(snap, national.value, filters, names, lang), width="stretch"
        )

    selection = select(df, filters)
    st.download_button(
        t("download_filtered"),
        data=build_csv(selection, data.load_regions(), source_titles(data.load_metadata())),
        file_name=csv_filename(filters),
        mime="text/csv",
        help=t("download_help"),
        disabled=selection["value"].notna().sum() == 0,
    )
    with st.expander(t("table_expander")):
        _data_table(df, filters, names, lang)
    st.caption(t("source_caption"))


def _data_table(df, filters, names, lang) -> None:  # type: ignore[no-untyped-def]
    selection = select(df, filters)
    if selection["value"].notna().sum() == 0:
        st.info(t("no_data_message"))
        return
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
