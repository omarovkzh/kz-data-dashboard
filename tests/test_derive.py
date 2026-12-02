import math

import pandas as pd
import pytest

from pipeline import derive


def make(rows: list[tuple[str, str, str, str, float, str]]) -> pd.DataFrame:
    """Rows: (indicator, period_type, period, region, value, status)."""
    df = pd.DataFrame(
        rows, columns=["indicator", "period_type", "period", "region_code", "value", "status"]
    )
    df["period"] = pd.to_datetime(df["period"])
    return df


def test_ratio_is_wage_divided_by_subsistence_minimum() -> None:
    df = make(
        [
            ("wage_nominal", "year", "2025-01-01", "KZ", 400.0, "ok"),
            ("subsistence_minimum", "year", "2025-01-01", "KZ", 50.0, "ok"),
        ]
    )
    result = derive.derive_wage_to_subsistence(df)
    row = result.iloc[0]
    assert row["value"] == 8.0 and row["status"] == "ok"
    assert row["indicator"] == "wage_to_subsistence" and row["source_id"] == "derived"
    assert row["period_type"] == "year"


def test_missing_input_gives_a_missing_ratio_not_a_guess() -> None:
    df = make(
        [
            ("wage_nominal", "year", "2025-01-01", "KZ-10", math.nan, "missing"),
            ("subsistence_minimum", "year", "2025-01-01", "KZ-10", 50.0, "ok"),
        ]
    )
    row = derive.derive_wage_to_subsistence(df).iloc[0]
    assert math.isnan(row["value"]) and row["status"] == "missing"


def test_estimate_status_propagates_from_either_input() -> None:
    df = make(
        [
            ("wage_nominal", "year", "2025-01-01", "KZ", 400.0, "ok"),
            ("subsistence_minimum", "year", "2025-01-01", "KZ", 50.0, "estimate"),
        ]
    )
    assert derive.derive_wage_to_subsistence(df).iloc[0]["status"] == "estimate"


def test_only_matching_yearly_rows_are_used() -> None:
    df = make(
        [
            ("wage_nominal", "year", "2024-01-01", "KZ", 400.0, "ok"),
            ("wage_nominal", "year", "2025-01-01", "KZ", 440.0, "ok"),
            ("wage_nominal", "quarter", "2025-01-01", "KZ", 999.0, "ok"),  # not yearly
            ("subsistence_minimum", "year", "2025-01-01", "KZ", 55.0, "ok"),
            ("subsistence_minimum", "year", "2025-01-01", "KZ-1", 55.0, "ok"),  # no wage row
            ("income_per_capita", "year", "2025-01-01", "KZ", 1.0, "ok"),  # other indicator
        ]
    )
    result = derive.derive_wage_to_subsistence(df)
    assert len(result) == 1  # no row without both inputs
    assert result.iloc[0]["value"] == pytest.approx(8.0)
    assert result.iloc[0]["period"] == pd.Timestamp("2025-01-01")
