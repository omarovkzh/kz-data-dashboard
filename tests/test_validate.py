import math

import pandas as pd
import pytest

from pipeline.parsers.common import COLUMNS
from pipeline.validate import ValidationError, validate_table


def make_table(rows: list[dict[str, object]]) -> pd.DataFrame:
    """Build a long table; each row dict overrides the defaults of a valid wage row."""
    defaults: dict[str, object] = {
        "region_code": "KZ-11",
        "indicator": "wage_nominal",
        "period": "2024-01-01",
        "period_type": "year",
        "value": 300_000.0,
        "unit": "KZT per month",
        "status": "ok",
        "source_id": "wage_region",
    }
    table = pd.DataFrame([{**defaults, **row} for row in rows], columns=COLUMNS)
    table["period"] = pd.to_datetime(table["period"])
    table["value"] = table["value"].astype(float)
    return table


def validate(rows: list[dict[str, object]], **kwargs: object):
    return validate_table(make_table(rows), check_coverage=False, **kwargs)  # type: ignore[arg-type]


def test_valid_table_has_no_errors_or_warnings() -> None:
    report = validate([{}, {"region_code": "KZ"}])
    assert report.errors == [] and report.warnings == []


def test_wrong_columns_stop_early() -> None:
    report = validate_table(make_table([{}]).drop(columns=["unit"]))
    assert "Columns are" in report.errors[0]


def test_empty_table_is_an_error() -> None:
    assert validate_table(make_table([{}]).iloc[0:0]).errors == ["Table is empty"]


def test_duplicates_and_unknown_regions_are_errors() -> None:
    report = validate([{}, {}, {"region_code": "KZ-99"}])
    text = " ".join(report.errors)
    assert "duplicate rows" in text and "Unknown region codes" in text


def test_status_must_agree_with_value() -> None:
    report = validate([{"value": math.nan, "status": "ok"}])
    assert any("`status` disagrees" in e for e in report.errors)
    report = validate([{"value": 5.0, "status": "missing"}])
    assert any("`status` disagrees" in e for e in report.errors)


def test_values_outside_plausible_range_are_errors() -> None:
    report = validate([{"value": 300.0}])  # looks like thousands of tenge
    assert any("outside" in e for e in report.errors)


def test_indicator_without_defined_range_is_an_error() -> None:
    report = validate([{"indicator": "made_up", "unit": "x"}])
    assert any("no plausible value range" in e for e in report.errors)


def test_mixed_units_are_an_error() -> None:
    report = validate([{}, {"region_code": "KZ", "unit": "USD"}])
    assert any("more than one unit" in e for e in report.errors)


def test_period_must_match_its_type() -> None:
    report = validate([{"period_type": "quarter", "period": "2024-02-01"}])
    assert any("not aligned" in e for e in report.errors)


def test_value_after_region_ceased_is_an_error() -> None:
    report = validate([{"region_code": "KZ-YUZ", "period": "2019-01-01"}])
    assert any("ceased to exist" in e for e in report.errors)


def test_value_before_region_creation_is_only_a_warning() -> None:
    report = validate([{"region_code": "KZ-10", "period": "2021-01-01"}])
    assert report.errors == []
    assert any("predate the region's creation in 2022" in w for w in report.warnings)


def test_missing_values_are_never_flagged_for_region_validity() -> None:
    rows = [
        {"region_code": "KZ-10", "period": "2010-01-01", "value": math.nan, "status": "missing"}
    ]
    report = validate(rows)
    assert report.errors == [] and report.warnings == []


def test_latest_year_must_cover_every_current_region_and_city() -> None:
    report = validate_table(make_table([{"region_code": "KZ"}, {"region_code": "KZ-11"}]))
    coverage = [e for e in report.errors if "no value in 2024" in e]
    assert len(coverage) == 1 and "KZ-10" in coverage[0]


def test_big_year_over_year_jump_is_a_warning_for_consecutive_years_only() -> None:
    jump = [{"period": "2023-01-01"}, {"period": "2024-01-01", "value": 900_000.0}]
    report = validate(jump)
    assert report.errors == []
    assert any("3.00x the previous year" in w for w in report.warnings)
    gap = [{"period": "2021-01-01"}, {"period": "2024-01-01", "value": 900_000.0}]
    assert validate(gap).warnings == []  # no previous year to compare with


def test_jump_check_on_activity_table_only_looks_at_total() -> None:
    def rows(category: str) -> pd.DataFrame:
        table = make_table(
            [
                {"indicator": "wage_median", "period": "2023-01-01", "value": 100_000.0},
                {"indicator": "wage_median", "period": "2024-01-01", "value": 400_000.0},
            ]
        )
        table["category"] = category
        return table

    assert (
        validate_table(
            rows("Real estate"), extra_columns=("category",), check_coverage=False
        ).warnings
        == []
    )
    total = validate_table(rows("Total"), extra_columns=("category",), check_coverage=False)
    assert len(total.warnings) == 1


def test_raise_if_failed() -> None:
    report = validate([{"value": 1.0}])
    with pytest.raises(ValidationError, match="outside"):
        report.raise_if_failed()
