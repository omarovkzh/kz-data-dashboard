"""Shared building blocks for parsing BNS "wide" tables (regions in rows, periods in columns).

Output schema (one row per region and period):
    region_code  ISO 3166-2 code from pipeline.regions ("KZ" for the whole country)
    indicator    machine name, e.g. "wage_nominal"
    period       first day of the period (month, quarter or year), datetime64
    period_type  "month" | "quarter" | "year"
    value        float, NaN when the source has no number
    unit         e.g. "KZT per month"
    status       "ok" | "missing" | "confidential"
    source_id    key of the source table in pipeline.sources
"""

import calendar
import math
import re
from datetime import date

import pandas as pd

from pipeline.regions import resolve_region

COLUMNS = [
    "region_code",
    "indicator",
    "period",
    "period_type",
    "value",
    "unit",
    "status",
    "source_id",
]

_MONTHS = {name.casefold(): number for number, name in enumerate(calendar.month_name) if name}
_QUARTERS = {"first quarter": 1, "second quarter": 2, "third quarter": 3, "fourth quarter": 4}

# BNS conventions: "-" no case, "..." no data, "X" confidential (see the "Conventions" sheet).
_MISSING_TOKENS = {"-", "–", "—", "...", "…", ""}
_CONFIDENTIAL_TOKENS = {"x", "х"}  # Latin x and the Cyrillic lookalike


def clean_label(value: object) -> str:
    """Normalize a header label: collapse whitespace/newlines and casefold."""
    return " ".join(str(value).split()).casefold()


def parse_year(value: object) -> int:
    """Extract the year from a header cell such as 2011, 2011.0 or '20221)' (footnote marker)."""
    match = re.match(r"\s*(\d{4})", str(value))
    if not match:
        raise ValueError(f"Cannot read a year from header cell {value!r}")
    return int(match.group(1))


def parse_period(year: int, label: str) -> tuple[date, str]:
    """Map a header label to (first day of the period, period_type).

    Cumulative labels such as "january - march" are rejected on purpose: they are not
    comparable with plain monthly or quarterly values.
    """
    key = clean_label(label)
    if key in _MONTHS:
        return date(year, _MONTHS[key], 1), "month"
    if key in _QUARTERS:
        return date(year, 3 * _QUARTERS[key] - 2, 1), "quarter"
    if key == "year":
        return date(year, 1, 1), "year"
    raise ValueError(f"Unsupported period label {label!r} for {year}")


def parse_value(raw: object) -> tuple[float, str]:
    """Convert a cell to (value, status). Never fills in missing numbers."""
    if raw is None or (isinstance(raw, float) and math.isnan(raw)):
        return math.nan, "missing"
    if isinstance(raw, int | float):
        return float(raw), "ok"
    token = str(raw).strip()
    if token.casefold() in _CONFIDENTIAL_TOKENS:
        return math.nan, "confidential"
    if token in _MISSING_TOKENS:
        return math.nan, "missing"
    try:
        return float(token.replace(",", ".").replace(" ", "")), "ok"
    except ValueError:
        raise ValueError(f"Unrecognized cell value {raw!r}") from None


def parse_wide_regional_table(
    raw: pd.DataFrame,
    *,
    indicator: str,
    unit: str,
    source_id: str,
    year_row: int = 1,
    label_row: int = 2,
    first_data_row: int = 4,
) -> pd.DataFrame:
    """Turn a sheet read with header=None into the long-format schema.

    Layout: column 0 holds region names; `year_row` holds the year (only above the first
    column of each year, so it is forward-filled); `label_row` holds month/quarter/year labels.
    Region rows run from `first_data_row` until the first empty cell in column 0.
    """
    years = raw.iloc[year_row].ffill()
    columns: list[tuple[int, date, str]] = []
    for col in range(1, raw.shape[1]):
        if pd.isna(years.iloc[col]) or pd.isna(raw.iloc[label_row, col]):
            continue
        period, period_type = parse_period(parse_year(years.iloc[col]), raw.iloc[label_row, col])
        columns.append((col, period, period_type))
    if not columns:
        raise ValueError("No period columns found: is the header layout different?")

    rows: list[dict[str, object]] = []
    seen: set[str] = set()
    for row in range(first_data_row, raw.shape[0]):
        name = raw.iloc[row, 0]
        if pd.isna(name):
            break
        region_code = resolve_region(str(name))
        if region_code in seen:
            raise ValueError(f"Region {region_code} appears twice (row label {name!r})")
        seen.add(region_code)
        for col, period, period_type in columns:
            value, status = parse_value(raw.iloc[row, col])
            rows.append(
                {
                    "region_code": region_code,
                    "indicator": indicator,
                    "period": period,
                    "period_type": period_type,
                    "value": value,
                    "unit": unit,
                    "status": status,
                    "source_id": source_id,
                }
            )

    table = pd.DataFrame(rows, columns=COLUMNS)
    table["period"] = pd.to_datetime(table["period"])
    return table.sort_values(["region_code", "period_type", "period"], ignore_index=True)
