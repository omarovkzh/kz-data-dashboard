"""Number and period formatting for the UI (pure functions, no Streamlit)."""

import calendar

import pandas as pd

from dashboard.i18n import translate

_RU_MONTHS = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]


def format_number(value: float, lang: str, decimals: int = 0) -> str:
    """Group thousands the local way: '443 315' (ru, decimal comma) or '443,315' (en)."""
    text = f"{value:,.{decimals}f}"
    if lang == "ru":
        return text.replace(",", " ").replace(".", ",")
    return text


def format_value(value: float | None, kind: str, lang: str) -> str:
    """Format an indicator value: tenge amounts without decimals, indices with one."""
    if value is None or pd.isna(value):
        return "—"
    if kind == "index":
        return f"{format_number(value, lang, 1)} %"
    if kind == "ratio":
        return f"{format_number(value, lang, 1)} ×"
    return f"{format_number(value, lang)} ₸"


def format_delta(delta: float | None, unit: str, lang: str) -> str | None:
    """Signed change such as '+9.3 %' or '-1.2 pp'. ASCII sign so Streamlit colours it."""
    if delta is None or pd.isna(delta):
        return None
    sign = "+" if delta >= 0 else "-"
    unit_text = translate("unit_pct" if unit == "%" else "unit_pp", lang)
    return f"{sign}{format_number(abs(delta), lang, 1)} {unit_text}"


def format_period(period: pd.Timestamp, period_type: str, lang: str) -> str:
    """Year '2025', quarter 'Q2 2026' / '2 кв. 2026', month 'мар 2014' / 'Mar 2014'."""
    if period_type == "year":
        return str(period.year)
    if period_type == "quarter":
        return translate("quarter_label", lang, q=(period.month - 1) // 3 + 1, year=period.year)
    month = _RU_MONTHS[period.month - 1] if lang == "ru" else calendar.month_abbr[period.month]
    return f"{month} {period.year}"
