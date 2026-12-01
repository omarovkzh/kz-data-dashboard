"""KPI cards: national value, highest and lowest region, and the median across regions."""

import pandas as pd
import streamlit as st

from dashboard import data
from dashboard.formatting import format_delta, format_period, format_value
from dashboard.i18n import t
from dashboard.logic import (
    COUNTRY,
    INDICATOR_BY_KEY,
    Filters,
    Kpi,
    compute_kpi,
    current_unit_codes,
    rank_regions,
)


def _card(label: str, kpi: Kpi, filters: Filters, lang: str) -> None:
    info = INDICATOR_BY_KEY[filters.indicator]
    if kpi.value is None or kpi.period is None:
        st.metric(label, "—", help=t("kpi_no_data"))
        return
    period = format_period(kpi.period, filters.period_type, lang)
    # "off" keeps the change grey for indicators where up/down is not good or bad per se.
    color = "normal" if info.higher_is_better else "off"
    st.metric(
        label,
        format_value(kpi.value, info.kind, lang),
        delta=format_delta(kpi.delta, kpi.delta_unit, lang),
        delta_color=color,
        help=f"{t('kpi_period', period=period)}; {t('kpi_vs_previous')}",
    )


def render_kpis(df: pd.DataFrame, filters: Filters, lang: str) -> None:
    """A 2x2 grid of cards (four in a row truncate long numbers and region names)."""
    names = data.region_names(lang)
    ranking = rank_regions(
        df, filters.indicator, filters.period_type, current_unit_codes(data.load_regions())
    )
    national = compute_kpi(df, filters.indicator, filters.period_type, COUNTRY)

    top = st.columns(2)
    bottom = st.columns(2)
    with top[0]:
        _card(t("kpi_national"), national, filters, lang)
    if ranking is None:
        return
    with top[1]:
        _card(t("kpi_median"), ranking.median, filters, lang)
    with bottom[0]:
        _card(t("kpi_highest", region=names[ranking.highest_code]), ranking.highest, filters, lang)
    with bottom[1]:
        _card(t("kpi_lowest", region=names[ranking.lowest_code]), ranking.lowest, filters, lang)
