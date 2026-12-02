"""Filtering and KPI calculations on the processed long table (pure pandas, no Streamlit)."""

from dataclasses import dataclass

import pandas as pd

COUNTRY = "KZ"
PERIOD_TYPE_ORDER = ("year", "quarter", "month")
_STEP = {
    "year": pd.DateOffset(years=1),
    "quarter": pd.DateOffset(months=3),
    "month": pd.DateOffset(months=1),
}
# A period type is offered only if its data reaches within two years of the newest data.
# This hides the monthly wage series, which ends in 2014 (BNS publishes quarters afterwards).
RECENT_WINDOW = pd.Timedelta(days=730)
# At least this many of the 20 regions and cities must have a value for a period to be ranked.
MIN_UNITS_FOR_RANKING = 15


@dataclass(frozen=True)
class IndicatorInfo:
    """How an indicator behaves in the UI."""

    key: str
    kind: str  # "level" (tenge), "index" (percent of a base period) or "ratio" (a multiple)
    higher_is_better: bool | None  # None: no value judgement (colour of change is neutral)
    unit_key: str  # i18n key of the unit label shown on chart axes


INDICATORS: tuple[IndicatorInfo, ...] = (
    IndicatorInfo("wage_nominal", "level", True, "unit_kzt_month"),
    IndicatorInfo("real_wage_index_yoy", "index", True, "unit_pct"),
    IndicatorInfo("income_per_capita", "level", True, "unit_kzt_month"),
    IndicatorInfo("subsistence_minimum", "level", None, "unit_kzt_month"),
    IndicatorInfo("consumption_spending", "level", None, "unit_kzt_month"),
    IndicatorInfo("wage_to_subsistence", "ratio", True, "unit_ratio"),  # derived in the pipeline
)
INDICATOR_BY_KEY = {info.key: info for info in INDICATORS}

# Illustrative defaults: two big cities, an oil region and a low-wage region.
DEFAULT_REGIONS = ("KZ-71", "KZ-75", "KZ-47", "KZ-61")


@dataclass(frozen=True)
class Filters:
    """The user's sidebar selection."""

    indicator: str
    period_type: str
    year_range: tuple[int, int]
    regions: tuple[str, ...]


@dataclass(frozen=True)
class Kpi:
    """Latest value of a series and its change versus the previous period."""

    period: pd.Timestamp | None = None
    value: float | None = None
    delta: float | None = None
    delta_unit: str = "%"  # "%" for levels (relative change), "pp" for indices (difference)


@dataclass(frozen=True)
class Ranking:
    """Highest, lowest and median region at the latest period with enough regions."""

    period: pd.Timestamp
    highest_code: str
    highest: Kpi
    lowest_code: str
    lowest: Kpi
    median: Kpi


def current_unit_codes(regions: pd.DataFrame) -> list[str]:
    """ISO codes of the 17 regions and 3 cities that exist today."""
    current = regions[regions["kind"].isin(["region", "city"]) & (regions["valid_to"] == "")]
    return list(current["iso_code"])


def period_types_for(df: pd.DataFrame, indicator: str) -> list[str]:
    """Period types of an indicator that have recent data, in the order year/quarter/month."""
    rows = df[(df["indicator"] == indicator) & df["value"].notna()]
    last = rows.groupby("period_type")["period"].max()
    if last.empty:
        return []
    cutoff = last.max() - RECENT_WINDOW
    return [pt for pt in PERIOD_TYPE_ORDER if pt in last.index and last[pt] >= cutoff]


def year_bounds(df: pd.DataFrame, indicator: str, period_type: str) -> tuple[int, int]:
    """First and last year that has a value for this indicator and period type."""
    rows = df[(df["indicator"] == indicator) & (df["period_type"] == period_type)]
    years = rows.loc[rows["value"].notna(), "period"].dt.year
    return int(years.min()), int(years.max())


def select(df: pd.DataFrame, filters: Filters, *, include_country: bool = True) -> pd.DataFrame:
    """Rows matching the filters (missing values are kept, with their status)."""
    codes = set(filters.regions) | ({COUNTRY} if include_country else set())
    start, end = filters.year_range
    years = df["period"].dt.year
    mask = (
        (df["indicator"] == filters.indicator)
        & (df["period_type"] == filters.period_type)
        & df["region_code"].isin(codes)
        & years.between(start, end)
    )
    return df[mask].sort_values(["region_code", "period"], ignore_index=True)


@dataclass(frozen=True)
class Snapshot:
    """All regions and cities at one period, used by the bar chart and the map."""

    period: pd.Timestamp
    values: pd.DataFrame  # columns: region_code, value, status (one row per unit with a value)


def snapshot(df: pd.DataFrame, filters: Filters, units: list[str]) -> Snapshot | None:
    """Latest period inside the selected years where enough regions have a value."""
    start, end = filters.year_range
    rows = df[
        (df["indicator"] == filters.indicator)
        & (df["period_type"] == filters.period_type)
        & df["region_code"].isin(units)
        & df["value"].notna()
        & df["period"].dt.year.between(start, end)
    ]
    counts = rows.groupby("period")["region_code"].nunique()
    complete = counts[counts >= MIN_UNITS_FOR_RANKING].index
    if complete.empty:
        return None
    period = complete.max()
    values = rows.loc[rows["period"] == period, ["region_code", "value", "status"]]
    return Snapshot(period, values.reset_index(drop=True))


def compute_kpi(
    df: pd.DataFrame,
    indicator: str,
    period_type: str,
    region_code: str,
    *,
    period: pd.Timestamp | None = None,
) -> Kpi:
    """Value at `period` (default: the region's latest value) and change vs the previous period.

    The change is None unless the immediately preceding period also has a value: gaps are
    never bridged. Levels change in percent, indices in percentage points.
    """
    kind = INDICATOR_BY_KEY[indicator].kind
    rows = df[
        (df["indicator"] == indicator)
        & (df["period_type"] == period_type)
        & (df["region_code"] == region_code)
        & df["value"].notna()
    ]
    series = rows.set_index("period")["value"].sort_index()
    if series.empty:
        return Kpi()
    period = series.index.max() if period is None else period
    if period not in series.index:
        return Kpi(period=period)
    value = float(series[period])
    previous = series.get(period - _STEP[period_type])
    if previous is None:
        return Kpi(period=period, value=value, delta_unit="pp" if kind == "index" else "%")
    if kind == "index":
        return Kpi(period, value, value - float(previous), "pp")
    return Kpi(period, value, (value / float(previous) - 1) * 100, "%")


def rank_regions(
    df: pd.DataFrame, indicator: str, period_type: str, units: list[str]
) -> Ranking | None:
    """Highest, lowest and median region at the latest period where enough regions have data."""
    kind = INDICATOR_BY_KEY[indicator].kind
    rows = df[
        (df["indicator"] == indicator)
        & (df["period_type"] == period_type)
        & df["region_code"].isin(units)
        & df["value"].notna()
    ]
    counts = rows.groupby("period")["region_code"].nunique()
    ranked_periods = counts[counts >= MIN_UNITS_FOR_RANKING].index
    if ranked_periods.empty:
        return None
    period = ranked_periods.max()
    latest = rows[rows["period"] == period].set_index("region_code")["value"]
    high, low = str(latest.idxmax()), str(latest.idxmin())

    previous_period = period - _STEP[period_type]
    previous = rows[rows["period"] == previous_period]["value"]
    median_delta = None
    if previous_period in ranked_periods:
        median_delta = _change(float(latest.median()), float(previous.median()), kind)
    median = Kpi(period, float(latest.median()), median_delta, "pp" if kind == "index" else "%")
    return Ranking(
        period=period,
        highest_code=high,
        highest=compute_kpi(df, indicator, period_type, high, period=period),
        lowest_code=low,
        lowest=compute_kpi(df, indicator, period_type, low, period=period),
        median=median,
    )


@dataclass(frozen=True)
class Rank:
    """Position of a region among the 20 current units (1 = highest value)."""

    position: int
    total: int
    period: pd.Timestamp


def rank_of(
    df: pd.DataFrame, indicator: str, period_type: str, region_code: str, units: list[str]
) -> Rank | None:
    """Rank of `region_code` at the latest period where enough units have a value."""
    rows = df[
        (df["indicator"] == indicator)
        & (df["period_type"] == period_type)
        & df["region_code"].isin(units)
        & df["value"].notna()
    ]
    counts = rows.groupby("period")["region_code"].nunique()
    complete = counts[counts >= MIN_UNITS_FOR_RANKING].index
    if complete.empty:
        return None
    period = complete.max()
    values = rows[rows["period"] == period].set_index("region_code")["value"]
    if region_code not in values.index:
        return None
    position = int((values > values[region_code]).sum()) + 1
    return Rank(position, len(values), period)


def _change(value: float, previous: float, kind: str) -> float:
    return value - previous if kind == "index" else (value / previous - 1) * 100
