import json
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import pytest

from dashboard import charts, config
from dashboard.logic import (
    COUNTRY,
    INDICATORS,
    Filters,
    Snapshot,
    compute_kpi,
    current_unit_codes,
    period_types_for,
    snapshot,
    year_bounds,
)

NAMES = {
    "KZ": "Republic",
    "KZ-1": "Alpha",
    "KZ-2": "Beta",
    "KZ-3": "Gamma",
    "KZ-9": "Cityville",
}
SQUARE = [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]  # counter-clockwise exterior ring


def signed_area(ring: list[list[float]]) -> float:
    """Shoelace formula: positive for counter-clockwise rings."""
    return (
        sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True))
        / 2
    )


def make_geojson() -> dict[str, Any]:
    def feature(code: str, kind: str, x: float, size: float) -> dict[str, Any]:
        ring = [[x, 0], [x + size, 0], [x + size, size], [x, size], [x, 0]]
        return {
            "type": "Feature",
            "id": code,
            "properties": {"iso_code": code, "kind": kind},
            "geometry": {"type": "MultiPolygon", "coordinates": [[ring]]},
        }

    return {
        "type": "FeatureCollection",
        "features": [
            feature("KZ-1", "region", 0, 1),
            feature("KZ-2", "region", 1, 1),
            feature("KZ-3", "region", 2, 1),
            feature("KZ-9", "city", 3, 0.1),
        ],
    }


def make_df(indicator: str = "wage_nominal", period_type: str = "year") -> pd.DataFrame:
    rows = []
    for year in (2018, 2019, 2020):
        for code, base in (("KZ", 100), ("KZ-1", 90), ("KZ-2", 110), ("KZ-3", 80), ("KZ-9", 120)):
            value = None if (code == "KZ-3" and year == 2018) else base + (year - 2018) * 10
            rows.append((indicator, period_type, f"{year}-01-01", code, value))
    df = pd.DataFrame(rows, columns=["indicator", "period_type", "period", "region_code", "value"])
    df["period"] = pd.to_datetime(df["period"])
    df["value"] = df["value"].astype(float)
    return df


def filters(indicator: str = "wage_nominal", years: tuple[int, int] = (2018, 2020)) -> Filters:
    return Filters(indicator, "year", years, ("KZ-1", "KZ-3"))


# --- time series ---------------------------------------------------------------------------


def test_time_series_has_the_country_plus_each_selected_region() -> None:
    fig = charts.time_series_figure(make_df(), filters(), NAMES, "en")
    assert [trace.name for trace in fig.data] == ["Republic", "Alpha", "Gamma"]
    assert fig.data[0].line.dash == "dash"  # the country stands out as a dashed line
    assert fig.data[1].line.dash == "solid"


def test_gaps_are_not_bridged_and_hover_uses_formatted_values() -> None:
    fig = charts.time_series_figure(make_df(), filters(), NAMES, "en")
    gamma = fig.data[2]
    assert gamma.connectgaps is False
    assert pd.isna(gamma.y[0])  # 2018 is missing for Gamma and stays missing
    assert "2019: 90&nbsp;₸".replace("&nbsp;", " ") in gamma.text[1]
    assert "<b>Gamma</b>" in gamma.text[1]
    assert gamma.text[0].endswith("—")


def test_hover_and_separators_follow_the_language() -> None:
    fig = charts.time_series_figure(make_df(), filters(), NAMES, "ru")
    assert fig.layout.separators == ", "
    assert charts.time_series_figure(make_df(), filters(), NAMES, "en").layout.separators == ".,"


def test_boundary_lines_are_drawn_only_for_years_inside_the_range() -> None:
    def lines(years: tuple[int, int]) -> int:
        fig = charts.time_series_figure(make_df(), filters(years=years), NAMES, "en")
        return len(fig.layout.shapes)

    # make_df covers 2018-2020, but the lines depend on the selected range only
    assert lines((2010, 2025)) == 2  # 2018 and 2022
    assert lines((2018, 2025)) == 1  # 2018 is the first year shown: nothing to mark
    assert lines((2019, 2020)) == 0


def test_index_charts_get_a_reference_line_at_100() -> None:
    df = make_df("real_wage_index_yoy")
    fig = charts.time_series_figure(df, filters("real_wage_index_yoy", (2019, 2020)), NAMES, "en")
    assert [shape.y0 for shape in fig.layout.shapes] == [100]


# --- bar chart -----------------------------------------------------------------------------


def make_snapshot() -> Snapshot:
    values = pd.DataFrame(
        {
            "region_code": ["KZ-1", "KZ-2", "KZ-3"],
            "value": [90.0, 110.0, 80.0],
            "status": "ok",
        }
    )
    return Snapshot(pd.Timestamp("2025-01-01"), values)


def test_bars_are_sorted_with_the_largest_on_top_and_selected_regions_highlighted() -> None:
    fig = charts.regional_bar_figure(make_snapshot(), 100.0, filters(), NAMES, "en")
    bar = fig.data[0]
    assert list(bar.y) == ["Gamma", "Alpha", "Beta"]  # ascending, so Beta is drawn on top
    assert list(bar.marker.color) == [
        charts.SELECTED_BAR_COLOR,  # Gamma: selected
        charts.SELECTED_BAR_COLOR,  # Alpha: selected
        charts.OTHER_BAR_COLOR,  # Beta: not selected
    ]
    assert "Republic" in fig.layout.title.text and "100" in fig.layout.title.text
    assert len(fig.layout.shapes) == 1  # dashed line at the national value
    assert list(fig.layout.xaxis.range)[0] == 0


def test_index_bars_start_at_100_instead_of_zero() -> None:
    fig = charts.regional_bar_figure(
        make_snapshot(), 98.0, filters("real_wage_index_yoy"), NAMES, "en"
    )
    bar = fig.data[0]
    assert bar.base == 100
    assert list(bar.x) == [-20, -10, 10]  # deviations from 100
    low, high = fig.layout.xaxis.range
    assert low < 80 and high > 110


def test_bar_chart_without_a_national_value_has_no_reference_line() -> None:
    fig = charts.regional_bar_figure(make_snapshot(), None, filters(), NAMES, "en")
    assert len(fig.layout.shapes) == 0


# --- map -----------------------------------------------------------------------------------


def map_snapshot(skip: str | None = None) -> Snapshot:
    codes = [c for c in ("KZ-1", "KZ-2", "KZ-3", "KZ-9") if c != skip]
    values = pd.DataFrame({"region_code": codes, "value": range(100, 100 + len(codes))})
    values["status"] = "ok"
    return Snapshot(pd.Timestamp("2025-01-01"), values)


def test_rewinding_reverses_rings_without_touching_the_original() -> None:
    original = make_geojson()
    rewound = charts.rewind_for_plotly(original)
    ring_before = original["features"][0]["geometry"]["coordinates"][0][0]
    ring_after = rewound["features"][0]["geometry"]["coordinates"][0][0]
    assert signed_area(ring_before[:-1]) > 0  # RFC 7946: counter-clockwise
    assert signed_area(ring_after[:-1]) < 0  # d3-geo / Plotly: clockwise
    assert ring_after == ring_before[::-1]


def test_map_has_a_grey_base_layer_a_data_layer_and_city_markers() -> None:
    fig = charts.regional_map_figure(map_snapshot(), filters(), NAMES, "en", make_geojson())
    base, data, cities = fig.data
    assert isinstance(base, go.Choropleth) and len(base.locations) == 4
    assert list(data.locations) == ["KZ-1", "KZ-2", "KZ-3", "KZ-9"]
    assert isinstance(cities, go.Scattergeo) and len(cities.lon) == 1  # only the city
    assert 3.0 <= cities.lon[0] <= 3.1
    assert data.featureidkey == "id"
    # the geometry handed to Plotly is the rewound copy
    ring = data.geojson["features"][0]["geometry"]["coordinates"][0][0]
    assert signed_area(ring[:-1]) < 0


def test_region_without_data_stays_in_the_grey_layer_only() -> None:
    fig = charts.regional_map_figure(
        map_snapshot(skip="KZ-2"), filters(), NAMES, "en", make_geojson()
    )
    base, data, _ = fig.data
    assert "KZ-2" in base.locations
    assert "KZ-2" not in data.locations


def test_map_colour_scale_is_diverging_for_indices_and_sequential_for_levels() -> None:
    index = charts.regional_map_figure(
        map_snapshot(), filters("real_wage_index_yoy"), NAMES, "en", make_geojson()
    )
    level = charts.regional_map_figure(map_snapshot(), filters(), NAMES, "en", make_geojson())
    assert index.layout.coloraxis.cmid == 100
    assert level.layout.coloraxis.cmid is None


def test_the_map_is_fixed_so_page_scrolling_cannot_pan_or_zoom_it() -> None:
    fig = charts.regional_map_figure(map_snapshot(), filters(), NAMES, "en", make_geojson())
    assert fig.layout.dragmode is False


def test_centroid_lies_inside_the_polygon_bounds() -> None:
    geometry = {"type": "Polygon", "coordinates": SQUARE}
    lon, lat = charts._centroid(geometry)
    assert 0 < lon < 1 and 0 < lat < 1


# --- snapshot logic and the real data -----------------------------------------------------


def test_snapshot_uses_the_latest_period_inside_the_selected_years() -> None:
    units = [f"KZ-{n}" for n in range(1, 21)]
    rows = [
        ("wage_nominal", "year", f"{year}-01-01", code, 100.0)
        for year in (2019, 2020, 2021)
        for code in units
    ]
    df = pd.DataFrame(rows, columns=["indicator", "period_type", "period", "region_code", "value"])
    df["period"] = pd.to_datetime(df["period"])
    df["status"] = "ok"
    snap = snapshot(df, Filters("wage_nominal", "year", (2019, 2020), ()), units)
    assert snap is not None and snap.period == pd.Timestamp("2020-01-01")
    assert len(snap.values) == 20
    assert snapshot(df, Filters("wage_nominal", "year", (2010, 2018), ()), units) is None


@pytest.fixture(scope="module")
def real() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, str]]:
    df = pd.read_parquet(config.INDICATORS_FILE)
    regions = pd.read_csv(config.REGIONS_FILE, dtype=str, keep_default_na=False)
    geojson = json.loads(config.GEOJSON_FILE.read_text(encoding="utf-8"))
    names = dict(zip(regions["iso_code"], regions["name_en"], strict=True))
    return df, regions, geojson, names


def test_every_indicator_and_period_type_builds_all_three_figures(real) -> None:  # type: ignore[no-untyped-def]
    df, regions, geojson, names = real
    units = current_unit_codes(regions)
    for info in INDICATORS:
        for period_type in period_types_for(df, info.key):
            first, last = year_bounds(df, info.key, period_type)
            f = Filters(info.key, period_type, (first, last), ("KZ-71", "KZ-75"))
            for lang in ("ru", "en"):
                line = charts.time_series_figure(df, f, names, lang)
                assert len(line.data) == 3
                snap = snapshot(df, f, units)
                assert snap is not None, (info.key, period_type)
                national = compute_kpi(df, info.key, period_type, COUNTRY, period=snap.period)
                bars = charts.regional_bar_figure(snap, national.value, f, names, lang)
                assert len(bars.data[0].y) == 20
                fig_map = charts.regional_map_figure(snap, f, names, lang, geojson)
                assert len(fig_map.data[1].locations) == 20
                assert len(fig_map.data[2].lon) == 3  # Astana, Almaty city, Shymkent


# --- region profile figures ----------------------------------------------------------------


def profile_df() -> pd.DataFrame:
    rows = []
    for year in (2017, 2018, 2019, 2020):
        for code, scale in (("KZ", 1.0), ("KZ-1", 2.0)):
            for indicator, value in (
                ("wage_nominal", 400.0 * scale),
                ("income_per_capita", 200.0 * scale),
                ("subsistence_minimum", 50.0),
                ("wage_to_subsistence", 8.0 * scale),
                ("real_wage_index_yoy", 104.0 if year % 2 else 97.0),
            ):
                missing = indicator == "income_per_capita" and year == 2018 and code == "KZ-1"
                rows.append((indicator, "year", f"{year}-01-01", code, None if missing else value))
    df = pd.DataFrame(rows, columns=["indicator", "period_type", "period", "region_code", "value"])
    df["period"] = pd.to_datetime(df["period"])
    df["value"] = df["value"].astype(float)
    return df


def test_wage_vs_subsistence_has_three_labelled_series_and_keeps_gaps() -> None:
    fig = charts.wage_vs_subsistence_figure(profile_df(), "KZ-1", NAMES, "en")
    assert [t.name for t in fig.data] == [
        "Average wage",
        "Per capita income",
        "Subsistence minimum",
    ]
    income = fig.data[1]
    assert pd.isna(income.y[1]) and income.connectgaps is False  # 2018 is missing
    assert len(fig.layout.shapes) == 1  # 2018 boundary line; 2022 is outside the data


def test_ratio_chart_shows_region_and_country_or_only_the_country() -> None:
    region = charts.ratio_figure(profile_df(), "KZ-1", NAMES, "en")
    assert [t.name for t in region.data] == ["Alpha", "Republic"]
    assert region.data[1].line.dash == "dash"
    assert "16.0 ×" in region.data[0].text[0]
    only_country = charts.ratio_figure(profile_df(), "KZ", NAMES, "en")
    assert [t.name for t in only_country.data] == ["Republic"]


def test_real_wage_bars_start_at_100_and_colour_growth_and_decline() -> None:
    fig = charts.real_wage_figure(profile_df(), "KZ-1", NAMES, "en")
    bar, national = fig.data
    assert bar.base == 100
    assert list(bar.y) == [4.0, -3.0, 4.0, -3.0]  # 2017..2020: deviations from 100
    assert list(bar.marker.color) == [
        charts.PALETTE[0],
        charts.PALETTE[1],
        charts.PALETTE[0],
        charts.PALETTE[1],
    ]
    assert list(national.y) == [104.0, 97.0, 104.0, 97.0]  # actual values on the same axis
    assert len(charts.real_wage_figure(profile_df(), "KZ", NAMES, "en").data) == 1


def median_df() -> pd.DataFrame:
    rows = [
        ("KZ-1", "Total", 300.0),
        ("KZ-1", "Education", 200.0),
        ("KZ-1", "Construction", 500.0),
        ("KZ-1", "Mining and quarrying", float("nan")),
        ("KZ-2", "Education", 999.0),
    ]
    df = pd.DataFrame(rows, columns=["region_code", "category", "value"])
    df["period"] = pd.Timestamp("2025-01-01")
    return df


def test_median_by_activity_sorts_translates_and_reports_the_total() -> None:
    fig = charts.median_by_activity_figure(median_df(), "KZ-1", 2025, "ru")
    assert fig is not None
    bar = fig.data[0]
    assert list(bar.y) == ["Образование", "Строительство"]  # ascending; Total and gaps excluded
    assert list(bar.x) == [200.0, 500.0]
    assert "300" in fig.layout.title.text and "2025" in fig.layout.title.text


def test_long_activity_names_are_wrapped_onto_two_lines() -> None:
    median = pd.DataFrame(
        {
            "region_code": "KZ-1",
            "category": [
                "Public administration and defense; compulsory social security",
                "Education",
            ],
            "value": [300.0, 200.0],
            "period": pd.Timestamp("2025-01-01"),
        }
    )
    fig = charts.median_by_activity_figure(median, "KZ-1", 2025, "en")
    assert fig is not None
    labels = list(fig.data[0].y)
    assert labels[0] == "Education"  # short names stay on one line
    assert labels[1].count("<br>") == 1
    assert all(len(line) <= charts.LABEL_WRAP_WIDTH for line in labels[1].split("<br>"))


def test_bar_labels_have_a_fixed_right_margin_so_they_are_not_clipped() -> None:
    """Regression: labels printed after the longest bars were cut off in narrow columns."""
    median = charts.median_by_activity_figure(median_df(), "KZ-1", 2025, "en")
    bars = charts.regional_bar_figure(make_snapshot(), 100.0, filters(), NAMES, "en")
    assert median is not None
    assert median.layout.margin.r >= 80 and bars.layout.margin.r >= 80


def test_median_by_activity_is_none_without_data() -> None:
    assert charts.median_by_activity_figure(median_df(), "KZ-3", 2025, "en") is None
    assert charts.median_by_activity_figure(median_df(), "KZ-1", 2019, "en") is None


def test_every_real_activity_has_a_russian_label() -> None:
    from dashboard.i18n import ACTIVITIES_RU

    median = pd.read_parquet(config.MEDIAN_FILE)
    assert set(median["category"]) == set(ACTIVITIES_RU)


def test_profile_figures_build_for_every_region_on_the_real_data(real) -> None:  # type: ignore[no-untyped-def]
    df, regions, _, names = real
    median = pd.read_parquet(config.MEDIAN_FILE)
    for code in ["KZ", *current_unit_codes(regions)]:
        for lang in ("ru", "en"):
            assert len(charts.wage_vs_subsistence_figure(df, code, names, lang).data) == 3
            assert len(charts.ratio_figure(df, code, names, lang).data) >= 1
            assert len(charts.real_wage_figure(df, code, names, lang).data) >= 1
            figure = charts.median_by_activity_figure(median, code, 2025, lang)
            if code != "KZ":  # the median table has no country-wide column
                assert figure is not None and len(figure.data[0].y) >= 10
