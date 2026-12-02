"""KPI cards: overview (national, median, highest, lowest) and region profile."""

import pandas as pd
import streamlit as st

from dashboard import data
from dashboard.formatting import format_delta, format_period, format_value
from dashboard.i18n import t
from dashboard.logic import (
    COUNTRY,
    INDICATOR_BY_KEY,
    Filters,
    IndicatorInfo,
    Kpi,
    compute_kpi,
    current_unit_codes,
    rank_of,
    rank_regions,
)


def _card(label: str, kpi: Kpi, info: IndicatorInfo, period_type: str, lang: str) -> None:
    if kpi.value is None or kpi.period is None:
        st.metric(label, "—", help=t("kpi_no_data"))
        return
    period = format_period(kpi.period, period_type, lang)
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
    info = INDICATOR_BY_KEY[filters.indicator]
    ranking = rank_regions(
        df, filters.indicator, filters.period_type, current_unit_codes(data.load_regions())
    )
    national = compute_kpi(df, filters.indicator, filters.period_type, COUNTRY)

    top = st.columns(2)
    bottom = st.columns(2)
    with top[0]:
        _card(t("kpi_national"), national, info, filters.period_type, lang)
    if ranking is None:
        return
    with top[1]:
        _card(t("kpi_median"), ranking.median, info, filters.period_type, lang)
    with bottom[0]:
        label = t("kpi_highest", region=names[ranking.highest_code])
        _card(label, ranking.highest, info, filters.period_type, lang)
    with bottom[1]:
        label = t("kpi_lowest", region=names[ranking.lowest_code])
        _card(label, ranking.lowest, info, filters.period_type, lang)


def render_profile_kpis(df: pd.DataFrame, region_code: str, lang: str) -> None:
    """Four yearly cards for one region: wage, real wage index, wage in minimums, rank."""
    cards = (
        ("kpi_wage", "wage_nominal"),
        ("kpi_real_wage", "real_wage_index_yoy"),
        ("kpi_ratio", "wage_to_subsistence"),
    )
    columns = st.columns(2) + st.columns(2)
    for column, (label_key, indicator) in zip(columns, cards, strict=False):
        with column:
            kpi = compute_kpi(df, indicator, "year", region_code)
            _card(t(label_key), kpi, INDICATOR_BY_KEY[indicator], "year", lang)
    with columns[3]:
        rank = rank_of(
            df, "wage_nominal", "year", region_code, current_unit_codes(data.load_regions())
        )
        if rank is None:  # the whole country has no rank
            st.metric(t("kpi_rank"), "—", help=t("kpi_no_data"))
        else:
            st.metric(
                t("kpi_rank"),
                t("kpi_rank_value", position=rank.position, total=rank.total),
                help=t("kpi_period", period=format_period(rank.period, "year", lang)),
            )
