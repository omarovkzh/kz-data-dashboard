"""Tests for the per-table parsers, using slices of the real BNS files (see fixtures/README)."""

from pathlib import Path

import pandas as pd
import pytest

from pipeline.parsers import common
from pipeline.parsers.median_wage import parse_median_wage
from pipeline.parsers.real_wage import parse_real_wage_index
from pipeline.parsers.yearly import (
    parse_consumption_spending,
    parse_income,
    parse_subsistence_minimum,
)

FIXTURES = Path(__file__).parent / "fixtures"


def value_of(table: pd.DataFrame, region: str, period: str, **filters: str) -> float:
    mask = (table["region_code"] == region) & (table["period"] == pd.Timestamp(period))
    for column, expected in filters.items():
        mask &= table[column] == expected
    match = table[mask]
    assert len(match) == 1, f"expected one row, found {len(match)}"
    return float(match["value"].iloc[0])


def status_of(table: pd.DataFrame, region: str, period: str) -> str:
    match = table[(table["region_code"] == region) & (table["period"] == pd.Timestamp(period))]
    return str(match["status"].iloc[0])


def assert_clean(table: pd.DataFrame, keys: list[str] | None = None) -> None:
    keys = keys or ["region_code", "period", "period_type"]
    assert not table.duplicated(keys).any()
    assert set(table["status"]) <= {"ok", "estimate", "missing", "confidential"}
    assert table.loc[table["status"].isin(["missing", "confidential"]), "value"].isna().all()
    assert table.loc[table["status"].isin(["ok", "estimate"]), "value"].notna().all()


# --- real wage index ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_wage() -> pd.DataFrame:
    return parse_real_wage_index(FIXTURES / "real_wage_index_sample.xlsx")


def test_real_wage_uses_the_year_over_year_block(real_wage: pd.DataFrame) -> None:
    assert_clean(real_wage)
    assert set(real_wage["indicator"]) == {"real_wage_index_yoy"}
    assert value_of(real_wage, "KZ", "2010-01-01", period_type="month") == 101.2
    assert value_of(real_wage, "KZ-71", "2010-01-01", period_type="month") == 93.6
    assert value_of(real_wage, "KZ", "2025-01-01", period_type="year") == 98.2
    assert value_of(real_wage, "KZ", "2026-01-01", period_type="quarter") == 97.7
    assert real_wage["region_code"].nunique() == 22


# --- yearly tables ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def income() -> pd.DataFrame:
    return parse_income(FIXTURES / "income_sample.xlsx")


def test_income_reads_values_and_handles_footnote_marker_in_year(income: pd.DataFrame) -> None:
    assert_clean(income)
    assert value_of(income, "KZ", "2001-01-01") == 7670
    assert value_of(income, "KZ", "2022-01-01") == 164438  # header cell was "20221)"
    assert value_of(income, "KZ-10", "2025-01-01") == 207801
    assert value_of(income, "KZ-23", "2025-01-01") == 306184
    assert status_of(income, "KZ-10", "2001-01-01") == "missing"  # Abay did not exist yet


def test_income_kato_codes_are_cross_checked() -> None:
    raw = pd.read_excel(FIXTURES / "income_sample.xlsx", sheet_name="Indicator", header=None)
    raw.iloc[5, 0] = 110000000  # Abay row labelled with Akmola's KATO code
    with pytest.raises(ValueError, match="KATO"):
        common.parse_yearly_regional_table(
            raw, indicator="x", unit="x", source_id="x", name_col=1, first_value_col=2, kato_col=0
        )


@pytest.fixture(scope="module")
def subsistence() -> pd.DataFrame:
    return parse_subsistence_minimum(FIXTURES / "subsistence_minimum_sample.xlsx")


def test_subsistence_minimum_values_and_ellipsis_as_missing(subsistence: pd.DataFrame) -> None:
    assert_clean(subsistence)
    assert value_of(subsistence, "KZ", "2025-01-01") == 57116
    assert value_of(subsistence, "KZ-11", "2025-01-01") == 57089
    assert status_of(subsistence, "KZ-10", "1997-01-01") == "missing"  # "…" in the source
    # the percentage block below the tenge block is not mixed in
    assert subsistence["value"].max() < 100_000


def test_turkistan_row_before_2019_is_south_kazakhstan(subsistence: pd.DataFrame) -> None:
    assert value_of(subsistence, "KZ-YUZ", "2017-01-01") == 22545
    assert value_of(subsistence, "KZ-YUZ", "2018-01-01") == 24990
    assert value_of(subsistence, "KZ-61", "2019-01-01") == 28023
    assert "KZ-61" not in set(subsistence.loc[subsistence["period"].dt.year <= 2018, "region_code"])


@pytest.fixture(scope="module")
def spending() -> pd.DataFrame:
    return parse_consumption_spending(FIXTURES / "expenditure_sample.xlsx")


def test_spending_marks_only_footnoted_regions_as_estimates(spending: pd.DataFrame) -> None:
    assert_clean(spending)
    assert value_of(spending, "KZ", "2001-01-01") == pytest.approx(5728.916667)
    assert value_of(spending, "KZ", "2025-01-01") == pytest.approx(109287.833333)
    estimates = spending[spending["status"] == "estimate"]
    assert set(estimates.loc[estimates["period"].dt.year == 2018, "region_code"]) == {
        "KZ-61",
        "KZ-79",
    }
    assert set(estimates.loc[estimates["period"].dt.year == 2022, "region_code"]) == {
        "KZ-10",
        "KZ-19",
        "KZ-33",
        "KZ-35",
        "KZ-62",
        "KZ-63",
    }
    assert status_of(spending, "KZ", "2018-01-01") == "ok"  # the national figure is not flagged


# --- median wage by activity -------------------------------------------------------------


@pytest.fixture(scope="module")
def median() -> pd.DataFrame:
    return parse_median_wage(FIXTURES / "median_wage_sample.xlsx")


def test_median_wage_has_activity_category_and_region_groups(median: pd.DataFrame) -> None:
    assert_clean(median, ["region_code", "category", "period"])
    assert list(median.columns) == [*common.COLUMNS, "category"]
    assert set(median["region_code"]) == {"KZ-10", "KZ-11"}  # the two groups in the fixture
    assert median["category"].nunique() == 21
    total = median[median["category"] == "Total"]
    assert value_of(total, "KZ-10", "2023-01-01") == 218693
    assert value_of(total, "KZ-10", "2025-01-01") == 289910
    assert status_of(total, "KZ-10", "2021-01-01") == "missing"


def test_median_wage_excludes_the_column_without_a_stated_period(median: pd.DataFrame) -> None:
    assert median["period"].dt.year.max() == 2025
    assert not (median["category"].str.startswith("*")).any()  # footnotes are not activities
