import pandas as pd
import pytest

from dashboard import config
from dashboard.formatting import format_delta, format_number, format_period, format_value
from dashboard.i18n import LANGUAGES, STRINGS, translate
from dashboard.logic import (
    Filters,
    Kpi,
    compute_kpi,
    current_unit_codes,
    period_types_for,
    rank_of,
    rank_regions,
    select,
    year_bounds,
)

UNITS = [f"KZ-{n}" for n in range(1, 21)]  # 20 fake units


def make_df(rows: list[tuple[str, str, str, str, float | None]]) -> pd.DataFrame:
    """Rows are (indicator, period_type, period, region, value)."""
    df = pd.DataFrame(rows, columns=["indicator", "period_type", "period", "region_code", "value"])
    df["period"] = pd.to_datetime(df["period"])
    df["value"] = df["value"].astype(float)
    return df


# --- i18n and formatting -----------------------------------------------------------------


def test_both_languages_have_exactly_the_same_keys() -> None:
    assert set(STRINGS["ru"]) == set(STRINGS["en"])
    assert set(LANGUAGES) == set(STRINGS)


def test_translate_formats_placeholders_and_rejects_unknown_keys() -> None:
    assert translate("kpi_highest", "en", region="Atyrau") == "Highest: Atyrau"
    with pytest.raises(KeyError):
        translate("no_such_key", "en")


def test_every_indicator_has_a_label_in_both_languages() -> None:
    from dashboard.logic import INDICATORS

    for info in INDICATORS:
        for lang in LANGUAGES:
            assert translate(f"ind_{info.key}", lang)


def test_number_formatting_follows_the_language() -> None:
    assert format_number(443315, "ru") == "443 315"
    assert format_number(443315, "en") == "443,315"
    assert format_number(98.24, "ru", 1) == "98,2"
    assert format_number(1234.5, "en", 1) == "1,234.5"


def test_value_and_delta_formatting() -> None:
    assert format_value(443315, "level", "en") == "443,315 ₸"
    assert format_value(98.2, "index", "en") == "98.2 %"
    assert format_value(None, "level", "en") == "—"
    assert format_delta(9.34, "%", "en") == "+9.3 %"
    assert format_delta(-1.3, "pp", "ru") == "-1,3 п.п."
    assert format_delta(None, "%", "en") is None


def test_period_formatting() -> None:
    assert format_period(pd.Timestamp("2025-01-01"), "year", "ru") == "2025"
    assert format_period(pd.Timestamp("2026-04-01"), "quarter", "en") == "Q2 2026"
    assert format_period(pd.Timestamp("2026-04-01"), "quarter", "ru") == "2 кв. 2026"
    assert format_period(pd.Timestamp("2014-03-01"), "month", "ru") == "мар 2014"
    assert format_period(pd.Timestamp("2014-03-01"), "month", "en") == "Mar 2014"


# --- filtering ---------------------------------------------------------------------------


def test_current_units_are_17_regions_and_3_cities() -> None:
    regions = pd.read_csv(config.REGIONS_FILE, dtype=str, keep_default_na=False)
    codes = current_unit_codes(regions)
    assert len(codes) == 20
    assert "KZ" not in codes and "KZ-YUZ" not in codes


def test_period_types_hide_a_series_that_ended_long_ago() -> None:
    df = make_df(
        [
            ("w", "year", "2025-01-01", "KZ", 1),
            ("w", "quarter", "2026-04-01", "KZ", 1),
            ("w", "month", "2014-12-01", "KZ", 1),
        ]
    )
    assert period_types_for(df, "w") == ["year", "quarter"]
    assert period_types_for(df, "other") == []


def test_year_bounds_ignore_missing_values() -> None:
    df = make_df(
        [
            ("w", "year", "2000-01-01", "KZ", None),
            ("w", "year", "2005-01-01", "KZ", 1),
            ("w", "year", "2020-01-01", "KZ", 2),
        ]
    )
    assert year_bounds(df, "w", "year") == (2005, 2020)


def test_select_filters_by_indicator_period_years_and_regions() -> None:
    df = make_df(
        [
            ("w", "year", "2019-01-01", "KZ", 1),
            ("w", "year", "2020-01-01", "KZ", 2),
            ("w", "year", "2020-01-01", "KZ-1", 3),
            ("w", "year", "2020-01-01", "KZ-2", 4),
            ("w", "quarter", "2020-01-01", "KZ-1", 5),
            ("x", "year", "2020-01-01", "KZ-1", 6),
        ]
    )
    filters = Filters("w", "year", (2020, 2021), ("KZ-1",))
    assert sorted(select(df, filters)["value"]) == [2, 3]  # country is always included
    assert list(select(df, filters, include_country=False)["value"]) == [3]


# --- KPIs --------------------------------------------------------------------------------


def test_level_change_is_relative_and_uses_the_previous_year() -> None:
    df = make_df(
        [
            ("wage_nominal", "year", "2024-01-01", "KZ", 400.0),
            ("wage_nominal", "year", "2025-01-01", "KZ", 440.0),
        ]
    )
    kpi = compute_kpi(df, "wage_nominal", "year", "KZ")
    assert kpi.value == 440 and kpi.period == pd.Timestamp("2025-01-01")
    assert kpi.delta == pytest.approx(10.0) and kpi.delta_unit == "%"


def test_index_change_is_a_difference_in_percentage_points() -> None:
    df = make_df(
        [
            ("real_wage_index_yoy", "year", "2024-01-01", "KZ", 104.0),
            ("real_wage_index_yoy", "year", "2025-01-01", "KZ", 98.2),
        ]
    )
    kpi = compute_kpi(df, "real_wage_index_yoy", "year", "KZ")
    assert kpi.delta == pytest.approx(-5.8) and kpi.delta_unit == "pp"


def test_quarterly_change_compares_with_the_previous_quarter() -> None:
    df = make_df(
        [
            ("wage_nominal", "quarter", "2026-01-01", "KZ", 100.0),
            ("wage_nominal", "quarter", "2026-04-01", "KZ", 110.0),
        ]
    )
    assert compute_kpi(df, "wage_nominal", "quarter", "KZ").delta == pytest.approx(10.0)


def test_no_change_is_reported_when_the_previous_period_is_missing() -> None:
    df = make_df(
        [
            ("wage_nominal", "year", "2022-01-01", "KZ", 300.0),  # a gap year follows
            ("wage_nominal", "year", "2024-01-01", "KZ", 400.0),
            ("wage_nominal", "year", "2023-01-01", "KZ", None),
        ]
    )
    kpi = compute_kpi(df, "wage_nominal", "year", "KZ")
    assert kpi.value == 400 and kpi.delta is None  # gaps are never bridged


def test_kpi_for_a_region_without_data_is_empty() -> None:
    df = make_df([("wage_nominal", "year", "2024-01-01", "KZ", 1.0)])
    assert compute_kpi(df, "wage_nominal", "year", "KZ-1") == Kpi()


def test_ranking_picks_highest_lowest_and_median_at_the_latest_complete_period() -> None:
    rows = []
    for year, scale in ((2024, 1.0), (2025, 1.1)):
        for n, code in enumerate(UNITS, start=1):
            rows.append(("income_per_capita", "year", f"{year}-01-01", code, n * 100 * scale))
    # a newer period where too few regions report must not become the ranking period
    rows += [("income_per_capita", "year", "2026-01-01", UNITS[0], 1.0)]
    ranking = rank_regions(make_df(rows), "income_per_capita", "year", UNITS)
    assert ranking is not None
    assert ranking.period == pd.Timestamp("2025-01-01")
    assert (ranking.highest_code, ranking.lowest_code) == ("KZ-20", "KZ-1")
    assert ranking.highest.value == pytest.approx(2200)
    assert ranking.highest.delta == pytest.approx(10.0)
    assert ranking.median.value == pytest.approx(1155)  # median of 110..2200 step 110
    assert ranking.median.delta == pytest.approx(10.0)


def test_ranking_is_none_when_too_few_regions_have_data() -> None:
    df = make_df([("income_per_capita", "year", "2025-01-01", "KZ-1", 1.0)])
    assert rank_regions(df, "income_per_capita", "year", UNITS) is None


# --- ratio indicator and ranking -----------------------------------------------------------


def test_ratio_values_are_formatted_as_multiples() -> None:
    assert format_value(7.76, "ratio", "en") == "7.8 ×"
    assert format_value(7.76, "ratio", "ru") == "7,8 ×"


def test_ratio_change_is_relative_like_levels() -> None:
    df = make_df(
        [
            ("wage_to_subsistence", "year", "2024-01-01", "KZ", 7.0),
            ("wage_to_subsistence", "year", "2025-01-01", "KZ", 7.7),
        ]
    )
    kpi = compute_kpi(df, "wage_to_subsistence", "year", "KZ")
    assert kpi.delta == pytest.approx(10.0) and kpi.delta_unit == "%"
    lonely = make_df([("wage_to_subsistence", "year", "2025-01-01", "KZ", 7.7)])
    assert compute_kpi(lonely, "wage_to_subsistence", "year", "KZ").delta_unit == "%"


def test_rank_counts_regions_with_a_higher_value() -> None:
    rows = [("wage_nominal", "year", "2025-01-01", code, float(n)) for n, code in enumerate(UNITS)]
    df = make_df(rows)
    top = rank_of(df, "wage_nominal", "year", "KZ-20", UNITS)
    bottom = rank_of(df, "wage_nominal", "year", "KZ-1", UNITS)
    assert (top.position, top.total) == (1, 20)  # type: ignore[union-attr]
    assert bottom.position == 20  # type: ignore[union-attr]


def test_rank_is_none_for_the_country_and_for_too_little_data() -> None:
    rows = [("wage_nominal", "year", "2025-01-01", code, 1.0) for code in [*UNITS, "KZ"]]
    assert rank_of(make_df(rows), "wage_nominal", "year", "KZ", UNITS) is None
    few = make_df([("wage_nominal", "year", "2025-01-01", "KZ-1", 1.0)])
    assert rank_of(few, "wage_nominal", "year", "KZ-1", UNITS) is None


def test_ties_share_a_rank() -> None:
    rows = [("wage_nominal", "year", "2025-01-01", code, 5.0) for code in UNITS]
    assert rank_of(make_df(rows), "wage_nominal", "year", "KZ-7", UNITS).position == 1  # type: ignore[union-attr]
