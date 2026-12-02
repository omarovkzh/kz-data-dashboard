"""Sanity checks that run before data is saved to data/processed.

Errors stop the build (the data is structurally wrong). Warnings are written to
data/processed/metadata.json and shown on the methodology page: they flag values that look
odd but may be real (for example a very large year-over-year jump).
"""

from dataclasses import dataclass, field

import pandas as pd

from pipeline.parsers.common import COLUMNS
from pipeline.regions import load_regions

STATUSES = {"ok", "estimate", "missing", "confidential"}
PERIOD_TYPES = {"month", "quarter", "year"}

# Plausible (min, max) per indicator. Not tight bounds: they catch unit slips such as values
# in thousands of tenge or percentages stored as fractions.
VALUE_RANGES: dict[str, tuple[float, float]] = {
    "wage_nominal": (20_000, 1_500_000),
    "wage_median": (50_000, 2_000_000),
    "real_wage_index_yoy": (50, 200),
    "income_per_capita": (2_000, 1_000_000),
    "subsistence_minimum": (2_000, 200_000),
    "consumption_spending": (2_000, 1_000_000),
    "wage_to_subsistence": (1, 30),
}
# Year-over-year ratios outside this band produce a warning.
JUMP_BAND = (0.5, 2.0)
# Indices are already year-over-year changes, so the jump check does not apply to them.
LEVEL_INDICATORS_EXCLUDED_FROM_JUMPS = {"real_wage_index_yoy"}


class ValidationError(ValueError):
    """Raised when processed data fails a structural check."""


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def raise_if_failed(self) -> None:
        if self.errors:
            raise ValidationError("Validation failed:\n- " + "\n- ".join(self.errors))


def _current_units() -> set[str]:
    """ISO codes of the 17 regions and 3 cities that exist today."""
    regions = load_regions()
    current = regions[regions["kind"].isin(["region", "city"]) & (regions["valid_to"] == "")]
    return set(current["iso_code"])


def validate_table(
    table: pd.DataFrame, *, extra_columns: tuple[str, ...] = (), check_coverage: bool = True
) -> ValidationReport:
    """Validate a long-format table; `extra_columns` is e.g. ("category",) for median wage."""
    report = ValidationReport()
    expected = [*COLUMNS, *extra_columns]
    if list(table.columns) != expected:
        report.errors.append(f"Columns are {list(table.columns)}, expected {expected}")
        return report  # nothing else can be checked reliably
    if table.empty:
        report.errors.append("Table is empty")
        return report

    keys = ["region_code", "indicator", "period_type", "period", *extra_columns]
    if table.duplicated(keys).any():
        report.errors.append(f"{int(table.duplicated(keys).sum())} duplicate rows for {keys}")

    _check_dtypes(table, report)
    _check_codes(table, report)
    _check_status_vs_value(table, report)
    _check_period_alignment(table, report)
    _check_units_and_ranges(table, report)
    _check_region_validity(table, report)
    if check_coverage:
        _check_latest_coverage(table, report, extra_columns)
    _check_jumps(table, report, extra_columns)
    return report


def _check_dtypes(table: pd.DataFrame, report: ValidationReport) -> None:
    if not pd.api.types.is_datetime64_any_dtype(table["period"]):
        report.errors.append("`period` is not a datetime column")
    if not pd.api.types.is_float_dtype(table["value"]):
        report.errors.append("`value` is not a float column")


def _check_codes(table: pd.DataFrame, report: ValidationReport) -> None:
    unknown = set(table["region_code"]) - set(load_regions()["iso_code"])
    if unknown:
        report.errors.append(f"Unknown region codes: {sorted(unknown)}")
    bad_status = set(table["status"]) - STATUSES
    if bad_status:
        report.errors.append(f"Unknown statuses: {sorted(bad_status)}")
    bad_type = set(table["period_type"]) - PERIOD_TYPES
    if bad_type:
        report.errors.append(f"Unknown period types: {sorted(bad_type)}")


def _check_status_vs_value(table: pd.DataFrame, report: ValidationReport) -> None:
    has_value = table["value"].notna()
    should_have = table["status"].isin(["ok", "estimate"])
    if (has_value != should_have).any():
        report.errors.append("`status` disagrees with `value` (a number must be ok/estimate)")


def _check_period_alignment(table: pd.DataFrame, report: ValidationReport) -> None:
    period = table["period"]
    first_of_month = period.dt.day == 1
    quarter_start = period.dt.month.isin([1, 4, 7, 10])
    year_start = period.dt.month == 1
    kind = table["period_type"]
    bad = (
        ~first_of_month | ((kind == "quarter") & ~quarter_start) | ((kind == "year") & ~year_start)
    )
    if bad.any():
        report.errors.append(f"{int(bad.sum())} rows have a period date not aligned to its type")


def _check_units_and_ranges(table: pd.DataFrame, report: ValidationReport) -> None:
    for indicator, group in table.groupby("indicator"):
        if group["unit"].nunique() != 1:
            report.errors.append(
                f"{indicator}: more than one unit {sorted(group['unit'].unique())}"
            )
        if indicator not in VALUE_RANGES:
            report.errors.append(f"{indicator}: no plausible value range defined")
            continue
        low, high = VALUE_RANGES[str(indicator)]
        values = group["value"].dropna()
        outside = values[(values < low) | (values > high)]
        if not outside.empty:
            report.errors.append(
                f"{indicator}: {len(outside)} values outside [{low}, {high}] "
                f"(min {outside.min()}, max {outside.max()})"
            )


def _check_region_validity(table: pd.DataFrame, report: ValidationReport) -> None:
    """Compare values with the years a region existed (see regions.csv).

    Values after a region ceased to exist are an error (a parsing or mapping mistake).
    Values before it was created are only a warning: BNS sometimes back-casts data to new
    boundaries (income 2021 for Abay, Zhetysu, Ulytau) or published a city separately before
    it got its current status (Shymkent). They are kept as published.
    """
    regions = load_regions().set_index("iso_code")
    year = table["period"].dt.year
    valid_from = pd.to_numeric(table["region_code"].map(regions["valid_from"]), errors="coerce")
    valid_to = pd.to_numeric(table["region_code"].map(regions["valid_to"]), errors="coerce")
    has_value = table["value"].notna()

    late = has_value & valid_to.notna() & (year > valid_to)
    if late.any():
        found = sorted(set(table.loc[late, "region_code"]))
        report.errors.append(f"{int(late.sum())} values after the region ceased to exist: {found}")

    early = table[has_value & valid_from.notna() & (year < valid_from)].assign(year=year)
    for (indicator, region), group in early.groupby(["indicator", "region_code"]):
        report.warnings.append(
            f"{indicator} {region}: {len(group)} value(s) in {group['year'].min()}-"
            f"{group['year'].max()} predate the region's creation in "
            f"{regions.loc[region, 'valid_from']} (retrospective data, kept as published)"
        )


def _check_latest_coverage(
    table: pd.DataFrame, report: ValidationReport, extra_columns: tuple[str, ...]
) -> None:
    """In the latest year with data, every current region and city must have a value."""
    required = _current_units()
    scope = table[table["category"] == "Total"] if "category" in extra_columns else table
    for indicator, group in scope.groupby("indicator"):
        with_values = group.dropna(subset=["value"])
        latest_year = with_values["period"].dt.year.max()
        present = set(with_values.loc[with_values["period"].dt.year == latest_year, "region_code"])
        missing = required - present
        if missing:
            report.errors.append(f"{indicator}: no value in {latest_year} for {sorted(missing)}")


def _check_jumps(
    table: pd.DataFrame, report: ValidationReport, extra_columns: tuple[str, ...]
) -> None:
    # Medians for single activities in one region rest on few employees and are naturally
    # volatile, so only the "Total" row of the activity table is checked.
    scope = table[table["category"] == "Total"] if "category" in extra_columns else table
    yearly = scope[
        (scope["period_type"] == "year")
        & scope["value"].notna()
        & ~scope["indicator"].isin(LEVEL_INDICATORS_EXCLUDED_FROM_JUMPS)
    ].copy()
    group_cols = ["region_code", "indicator", *extra_columns]
    yearly = yearly.sort_values([*group_cols, "period"])
    previous = yearly.groupby(group_cols)["value"].shift()
    previous_year = yearly.groupby(group_cols)["period"].shift().dt.year
    consecutive = previous_year == yearly["period"].dt.year - 1
    ratio = yearly["value"] / previous
    odd = yearly[consecutive & ((ratio < JUMP_BAND[0]) | (ratio > JUMP_BAND[1]))]
    for row in odd.itertuples():
        extra = f" [{row.category}]" if "category" in extra_columns else ""
        report.warnings.append(
            f"{row.indicator}{extra} {row.region_code} {row.period.year}: value {row.value:g} "
            f"is {row.value / previous[row.Index]:.2f}x the previous year"
        )
