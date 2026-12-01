import math
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from pipeline.parsers import common
from pipeline.parsers.wage import parse_wage_region
from pipeline.regions import UnknownRegionError

FIXTURES = Path(__file__).parent / "fixtures"


# --- small pure helpers ---------------------------------------------------------------------


def test_clean_label_collapses_whitespace_and_newlines() -> None:
    assert common.clean_label("first \nquarter") == "first quarter"
    assert common.clean_label("first  quarter") == "first quarter"


@pytest.mark.parametrize(("cell", "year"), [(2011, 2011), (2011.0, 2011), ("20221)", 2022)])
def test_parse_year_tolerates_floats_and_footnote_markers(cell: object, year: int) -> None:
    assert common.parse_year(cell) == year


def test_parse_year_rejects_text() -> None:
    with pytest.raises(ValueError):
        common.parse_year("per year")


@pytest.mark.parametrize(
    ("year", "label", "expected"),
    [
        (2010, "January", (date(2010, 1, 1), "month")),
        (2025, "first \nquarter", (date(2025, 1, 1), "quarter")),
        (2025, "fourth quarter", (date(2025, 10, 1), "quarter")),
        (2024, "year", (date(2024, 1, 1), "year")),
    ],
)
def test_parse_period(year: int, label: str, expected: tuple[date, str]) -> None:
    assert common.parse_period(year, label) == expected


def test_cumulative_labels_are_rejected() -> None:
    with pytest.raises(ValueError, match="Unsupported period label"):
        common.parse_period(2020, "january - march")


def test_parse_value_keeps_missing_data_missing() -> None:
    assert common.parse_value(66674) == (66674.0, "ok")
    assert common.parse_value("1 234,5".replace(" ", "")) == (1234.5, "ok")
    for token in ("-", "…", "..."):
        value, status = common.parse_value(token)
        assert math.isnan(value) and status == "missing"
    value, status = common.parse_value("X")
    assert math.isnan(value) and status == "confidential"
    value, status = common.parse_value(float("nan"))
    assert math.isnan(value) and status == "missing"


def test_parse_value_rejects_unknown_text() -> None:
    with pytest.raises(ValueError, match="Unrecognized"):
        common.parse_value("see note 3")


# --- generic wide-table parser on an in-memory sheet ---------------------------------------


def make_sheet(extra_row: list[object] | None = None) -> pd.DataFrame:
    rows: list[list[object]] = [
        ["Title", None, None, None],
        [None, 2024, None, None],
        [None, "January", "first \nquarter", "year"],
        [None, None, None, "tenge"],
        ["Republic of Kazakhstan", 100, 300, 1200.5],
        ["Аktobе", "-", "X", 50],  # Cyrillic lookalikes, missing and confidential
        [None, None, None, None],
        ["Footnote text after the table", None, None, None],
    ]
    if extra_row:
        rows.insert(6, extra_row)
    return pd.DataFrame(rows)


def parse(sheet: pd.DataFrame) -> pd.DataFrame:
    return common.parse_wide_regional_table(sheet, indicator="demo", unit="tenge", source_id="t")


def test_wide_table_becomes_long_with_schema_and_statuses() -> None:
    table = parse(make_sheet())
    assert list(table.columns) == common.COLUMNS
    assert len(table) == 6  # 2 regions x 3 periods; footnote rows are ignored
    akt = table[table["region_code"] == "KZ-15"].set_index("period_type")
    assert akt.loc["month", "status"] == "missing"
    assert akt.loc["quarter", "status"] == "confidential"
    assert akt.loc["year", "value"] == 50
    assert table["value"].isna().sum() == 2  # nothing was interpolated


def test_duplicate_region_is_an_error() -> None:
    with pytest.raises(ValueError, match="appears twice"):
        parse(make_sheet(["Aktobe", 1, 2, 3]))


def test_unknown_region_is_an_error() -> None:
    with pytest.raises(UnknownRegionError):
        parse(make_sheet(["Atlantis", 1, 2, 3]))


# --- the real file slice ---------------------------------------------------------------------


@pytest.fixture(scope="module")
def wages() -> pd.DataFrame:
    return parse_wage_region(FIXTURES / "wage_region_sample.xlsx")


def value_of(table: pd.DataFrame, region: str, period: str, period_type: str) -> float:
    match = table[
        (table["region_code"] == region)
        & (table["period"] == pd.Timestamp(period))
        & (table["period_type"] == period_type)
    ]
    assert len(match) == 1
    return float(match["value"].iloc[0])


def test_real_values_match_the_source_sheet(wages: pd.DataFrame) -> None:
    assert value_of(wages, "KZ", "2010-01-01", "month") == 66674
    assert value_of(wages, "KZ-11", "2010-01-01", "month") == 47171
    assert value_of(wages, "KZ-71", "2010-01-01", "month") == 91327
    assert value_of(wages, "KZ", "2025-01-01", "year") == 443315
    assert value_of(wages, "KZ-10", "2025-01-01", "year") == 377347
    assert value_of(wages, "KZ", "2026-01-01", "quarter") == 461486


def test_every_region_has_every_period_and_no_duplicates(wages: pd.DataFrame) -> None:
    assert wages["region_code"].nunique() == 22
    assert not wages.duplicated(["region_code", "period", "period_type"]).any()
    assert wages.groupby("region_code").size().nunique() == 1


def test_regions_that_did_not_exist_yet_are_missing_not_zero(wages: pd.DataFrame) -> None:
    abay_2010 = wages[(wages["region_code"] == "KZ-10") & (wages["period"].dt.year == 2010)]
    assert abay_2010["value"].isna().all()
    assert (abay_2010["status"] == "missing").all()
