"""Plotly figure builders for the overview page (pure functions, no Streamlit).

Colours: the line palette is the Okabe-Ito set (distinguishable with colour-vision
deficiencies) without black and light yellow, so it reads on both light and dark themes.
Layout colours are left to Streamlit's theme (`theme="streamlit"` in st.plotly_chart).
"""

import copy
import textwrap
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from dashboard.formatting import format_period, format_value
from dashboard.i18n import activity_label, translate
from dashboard.logic import (
    COUNTRY,
    INDICATOR_BY_KEY,
    Filters,
    Snapshot,
    select,
)

PALETTE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"]
NATIONAL_COLOR = "#8a8f98"
SELECTED_BAR_COLOR = "#0072B2"
OTHER_BAR_COLOR = "rgba(138, 143, 152, 0.55)"
NO_DATA_FILL = "rgba(138, 143, 152, 0.25)"
GRID_COLOR = "rgba(138, 143, 152, 0.25)"
# Years in which regions were created, so their series start (see the methodology page).
BOUNDARY_CHANGE_YEARS = (2018, 2022)
LABEL_WRAP_WIDTH = 38  # characters per line in long axis labels


def _separators(lang: str) -> str:
    """Plotly separators: decimal point then thousands separator."""
    return ", " if lang == "ru" else ".,"


def _base_layout(fig: go.Figure, lang: str, title: str, height: int) -> None:
    fig.update_layout(
        title={"text": title, "x": 0, "font": {"size": 16}},
        height=height,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        separators=_separators(lang),
        hoverlabel={"namelength": -1},
    )


def _add_boundary_lines(fig: go.Figure, first_year: int, last_year: int) -> None:
    """Dotted vertical lines at the years new regions appear (inside the shown range)."""
    for year in BOUNDARY_CHANGE_YEARS:
        if first_year < year <= last_year:  # a line at the first year of data adds nothing
            fig.add_vline(
                x=pd.Timestamp(year, 1, 1).timestamp() * 1000,
                line={"width": 1, "dash": "dot", "color": NATIONAL_COLOR},
                annotation_text=str(year),
                annotation_position="top left",
                annotation_font={"size": 11, "color": NATIONAL_COLOR},
            )


def _yearly(df: pd.DataFrame, indicator: str, region_code: str) -> pd.DataFrame:
    """Yearly rows of one indicator and region, oldest first (missing values kept)."""
    rows = df[
        (df["indicator"] == indicator)
        & (df["period_type"] == "year")
        & (df["region_code"] == region_code)
    ]
    return rows.sort_values("period")


def _line(
    rows: pd.DataFrame, name: str, kind: str, lang: str, color: str, *, dash: str = "solid"
) -> go.Scatter:
    """A yearly line; gaps stay gaps and the hover text is formatted like the KPI cards."""
    hover = [
        f"<b>{name}</b><br>{format_period(p, 'year', lang)}: {format_value(v, kind, lang)}"
        for p, v in zip(rows["period"], rows["value"], strict=True)
    ]
    return go.Scatter(
        x=rows["period"],
        y=rows["value"],
        name=name,
        mode="lines+markers",
        connectgaps=False,
        line={"width": 3 if dash == "dash" else 2.5, "dash": dash, "color": color},
        marker={"size": 5},
        text=hover,
        hovertemplate="%{text}<extra></extra>",
    )


def _line_layout(fig: go.Figure, lang: str, title: str, unit: str, height: int = 400) -> None:
    _base_layout(fig, lang, title, height)
    fig.update_yaxes(title_text=unit, gridcolor=GRID_COLOR, zeroline=False)
    fig.update_xaxes(gridcolor=GRID_COLOR)
    fig.update_layout(legend={"orientation": "h", "yanchor": "top", "y": -0.18, "x": 0})


def wage_vs_subsistence_figure(
    df: pd.DataFrame, region_code: str, names: dict[str, str], lang: str
) -> go.Figure:
    """Average wage, per capita income and the subsistence minimum of one region, by year."""
    del names  # series are labelled by indicator, not by region (the page title names the region)
    fig = go.Figure()
    series = (
        ("wage_nominal", "series_wage", PALETTE[0]),
        ("income_per_capita", "series_income", PALETTE[2]),
        ("subsistence_minimum", "series_subsistence", PALETTE[1]),
    )
    years = []
    for indicator, label_key, color in series:
        rows = _yearly(df, indicator, region_code)
        years.extend(rows.loc[rows["value"].notna(), "period"].dt.year)
        fig.add_trace(_line(rows, translate(label_key, lang), "level", lang, color))
    if years:
        _add_boundary_lines(fig, min(years), max(years))
    _line_layout(
        fig, lang, translate("chart_wage_vs_sub_title", lang), translate("unit_kzt_month", lang)
    )
    return fig


def ratio_figure(df: pd.DataFrame, region_code: str, names: dict[str, str], lang: str) -> go.Figure:
    """Wage in subsistence minimums: the region against the country."""
    fig = go.Figure()
    if region_code != COUNTRY:
        rows = _yearly(df, "wage_to_subsistence", region_code)
        fig.add_trace(_line(rows, names[region_code], "ratio", lang, PALETTE[0]))
    national = _yearly(df, "wage_to_subsistence", COUNTRY)
    fig.add_trace(_line(national, names[COUNTRY], "ratio", lang, NATIONAL_COLOR, dash="dash"))
    _line_layout(fig, lang, translate("chart_ratio_title", lang), translate("unit_ratio", lang))
    return fig


def real_wage_figure(
    df: pd.DataFrame, region_code: str, names: dict[str, str], lang: str
) -> go.Figure:
    """Real wage index by year: bars from the 100 line (growth up, decline down) vs the country."""
    rows = _yearly(df, "real_wage_index_yoy", region_code)
    rows = rows[rows["value"].notna()]
    growth = rows["value"] >= 100
    fig = go.Figure(
        go.Bar(
            x=rows["period"],
            y=rows["value"] - 100,
            base=100,  # a bar spans from 100 to the index value
            marker={"color": [PALETTE[0] if g else PALETTE[1] for g in growth]},
            text=[format_value(v, "index", lang) for v in rows["value"]],
            textposition="none",  # the text is only for the hover label, not printed on the bars
            hovertemplate=f"<b>{names[region_code]}</b><br>%{{text}}<extra></extra>",
            name=names[region_code],
            showlegend=False,
        )
    )
    if region_code != COUNTRY:
        national = _yearly(df, "real_wage_index_yoy", COUNTRY)
        fig.add_trace(_line(national, names[COUNTRY], "index", lang, NATIONAL_COLOR, dash="dash"))
    fig.add_hline(y=100, line={"width": 1, "color": NATIONAL_COLOR})
    _line_layout(fig, lang, translate("chart_real_title", lang), translate("unit_pct", lang))
    return fig


def median_by_activity_figure(
    median: pd.DataFrame, region_code: str, year: int, lang: str
) -> go.Figure | None:
    """Median wage by economic activity for one region and year (None if nothing to show)."""
    rows = median[
        (median["region_code"] == region_code) & (median["period"].dt.year == year)
    ].dropna(subset=["value"])
    total = rows[rows["category"] == "Total"]
    activities = rows[rows["category"] != "Total"].sort_values("value")
    if activities.empty:
        return None
    # Long activity names are wrapped onto two lines (Plotly shows <br> in axis labels),
    # otherwise they are cut off at the left edge of the figure.
    labels = [
        "<br>".join(textwrap.wrap(activity_label(name, lang), LABEL_WRAP_WIDTH))
        for name in activities["category"]
    ]
    fig = go.Figure(
        go.Bar(
            x=activities["value"],
            y=labels,
            orientation="h",
            marker={"color": SELECTED_BAR_COLOR},
            text=[format_value(v, "level", lang) for v in activities["value"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
        )
    )
    title = translate("chart_median_title", lang, year=year)
    if not total.empty:
        subtitle = translate(
            "chart_median_total",
            lang,
            value=format_value(float(total["value"].iloc[0]), "level", lang),
        )
        title = f"{title}<br><sup>{subtitle}</sup>"
    _base_layout(fig, lang, title, 140 + 38 * len(activities))  # room for two-line labels
    fig.update_layout(margin={"l": 10, "r": 85, "t": 50, "b": 10})  # room for the bar labels
    fig.update_xaxes(gridcolor=GRID_COLOR, range=[0, activities["value"].max() * 1.1])
    fig.update_yaxes(automargin=True)
    return fig


def time_series_figure(
    df: pd.DataFrame, filters: Filters, names: dict[str, str], lang: str
) -> go.Figure:
    """Lines for the country and the selected regions. Missing values stay gaps."""
    info = INDICATOR_BY_KEY[filters.indicator]
    data = select(df, filters)
    fig = go.Figure()
    order = [COUNTRY, *sorted(filters.regions, key=lambda code: names[code])]
    for position, code in enumerate(order):
        rows = data[data["region_code"] == code]
        national = code == COUNTRY
        hover = [
            f"<b>{names[code]}</b><br>{format_period(p, filters.period_type, lang)}: "
            f"{format_value(v, info.kind, lang)}"
            for p, v in zip(rows["period"], rows["value"], strict=True)
        ]
        fig.add_trace(
            go.Scatter(
                x=rows["period"],
                y=rows["value"],
                name=names[code],
                mode="lines+markers",
                connectgaps=False,  # never draw a line across years without data
                line={
                    "width": 4 if national else 2.5,
                    "dash": "dash" if national else "solid",
                    "color": NATIONAL_COLOR if national else PALETTE[(position - 1) % len(PALETTE)],
                },
                marker={"size": 5 if filters.period_type == "year" else 3},
                text=hover,
                hovertemplate="%{text}<extra></extra>",
            )
        )

    if info.kind == "index":
        fig.add_hline(y=100, line={"width": 1, "color": GRID_COLOR})
    if filters.period_type in ("year", "quarter"):
        _add_boundary_lines(fig, *filters.year_range)

    title = translate("chart_trend_title", lang, indicator=translate(f"ind_{info.key}", lang))
    _base_layout(fig, lang, title, 480)
    fig.update_yaxes(
        title_text=translate(info.unit_key, lang), gridcolor=GRID_COLOR, zeroline=False
    )
    fig.update_xaxes(gridcolor=GRID_COLOR)
    fig.update_layout(
        hovermode="closest",
        legend={"orientation": "h", "yanchor": "top", "y": -0.18, "x": 0},
    )
    return fig


def regional_bar_figure(
    snap: Snapshot,
    national_value: float | None,
    filters: Filters,
    names: dict[str, str],
    lang: str,
) -> go.Figure:
    """Horizontal bars for all regions at one period, selected regions highlighted."""
    info = INDICATOR_BY_KEY[filters.indicator]
    values = snap.values.sort_values("value")  # ascending: the largest bar ends up on top
    colors = [
        SELECTED_BAR_COLOR if code in filters.regions else OTHER_BAR_COLOR
        for code in values["region_code"]
    ]
    labels = [format_value(v, info.kind, lang) for v in values["value"]]
    is_index = info.kind == "index"
    # Indices (100 = no change) are drawn as deviations from 100; levels start at zero.
    fig = go.Figure(
        go.Bar(
            x=values["value"] - 100 if is_index else values["value"],
            base=100 if is_index else None,
            y=[names[code] for code in values["region_code"]],
            orientation="h",
            marker={"color": colors},
            text=labels,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
        )
    )
    title = translate(
        "chart_bar_title", lang, period=format_period(snap.period, filters.period_type, lang)
    )
    if national_value is not None:
        fig.add_vline(x=national_value, line={"width": 2, "dash": "dash", "color": NATIONAL_COLOR})
        subtitle = translate(
            "chart_bar_national",
            lang,
            region=names[COUNTRY],
            value=format_value(national_value, info.kind, lang),
        )
        title = f"{title}<br><sup>{subtitle}</sup>"
    if is_index:
        low, high = min(values["value"].min(), 100), max(values["value"].max(), 100)
        padding = (high - low) * 0.3  # room for the value labels outside the bars
        axis_range = [low - padding, high + padding]
    else:
        axis_range = [0, values["value"].max() * 1.1]
    _base_layout(fig, lang, title, 620)
    # A fixed right margin holds the labels printed after the bars; axis headroom alone
    # clipped them in narrow columns. Few, horizontal ticks keep the narrow axis readable.
    fig.update_layout(margin={"l": 10, "r": 85, "t": 50, "b": 10})
    fig.update_xaxes(gridcolor=GRID_COLOR, range=axis_range, nticks=4, tickangle=0)
    fig.update_yaxes(automargin=True)
    return fig


def rewind_for_plotly(geojson: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with every ring reversed.

    Our file follows RFC 7946 (exterior rings counter-clockwise). Plotly's map engine uses
    d3-geo's convention, the opposite one, and would draw each region inside-out (filling
    everything except the region). Reversing the rings only for drawing keeps the data file
    standards-compliant.
    """
    result = copy.deepcopy(geojson)
    for feature in result["features"]:
        geometry = feature["geometry"]
        polygons = (
            geometry["coordinates"]
            if geometry["type"] == "MultiPolygon"
            else [geometry["coordinates"]]
        )
        for polygon in polygons:
            for ring in polygon:
                ring.reverse()
    return result


def _centroid(geometry: dict[str, Any]) -> tuple[float, float]:
    """Vertex average of the largest outer ring: good enough to place a marker."""
    polygons = (
        geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    )

    def span(ring: list[list[float]]) -> float:
        xs, ys = zip(*ring, strict=True)
        return (max(xs) - min(xs)) * (max(ys) - min(ys))

    ring = max((polygon[0] for polygon in polygons), key=span)
    return (
        sum(point[0] for point in ring) / len(ring),
        sum(point[1] for point in ring) / len(ring),
    )


def regional_map_figure(
    snap: Snapshot,
    filters: Filters,
    names: dict[str, str],
    lang: str,
    geojson: dict[str, Any],
) -> go.Figure:
    """Choropleth of all regions; the three cities (tiny on a country map) get marker dots."""
    info = INDICATOR_BY_KEY[filters.indicator]
    values = snap.values.set_index("region_code")["value"]
    all_codes = [feature["id"] for feature in geojson["features"]]
    drawable = rewind_for_plotly(geojson)
    codes = [code for code in all_codes if code in values.index]
    hover = {
        code: f"<b>{names[code]}</b><br>{format_value(values[code], info.kind, lang)}"
        for code in codes
    }

    fig = go.Figure()
    # Base layer: every unit in grey, so a region without data is visibly "no data".
    fig.add_trace(
        go.Choropleth(
            geojson=drawable,
            locations=all_codes,
            z=[0] * len(all_codes),
            featureidkey="id",
            colorscale=[[0, NO_DATA_FILL], [1, NO_DATA_FILL]],
            showscale=False,
            hoverinfo="skip",
            marker={"line": {"width": 0.6, "color": NATIONAL_COLOR}},
        )
    )
    fig.add_trace(
        go.Choropleth(
            geojson=drawable,
            locations=codes,
            z=[values[code] for code in codes],
            featureidkey="id",
            coloraxis="coloraxis",
            text=[hover[code] for code in codes],
            hovertemplate="%{text}<extra></extra>",
            marker={"line": {"width": 0.6, "color": NATIONAL_COLOR}},
        )
    )

    cities = [f for f in geojson["features"] if f["properties"]["kind"] == "city"]
    cities = [f for f in cities if f["id"] in values.index]
    centroids = [_centroid(f["geometry"]) for f in cities]
    fig.add_trace(
        go.Scattergeo(
            lon=[c[0] for c in centroids],
            lat=[c[1] for c in centroids],
            mode="markers",
            marker={
                "size": 13,
                "color": [values[f["id"]] for f in cities],
                "coloraxis": "coloraxis",
                "line": {"width": 1.5, "color": "white"},
            },
            text=[hover[f["id"]] for f in cities],
            hovertemplate="%{text}<extra></extra>",
            showlegend=False,
        )
    )

    # Indices are centred on 100 (no change) with a diverging scale; levels use a sequential one.
    scale = {"colorscale": "RdBu", "cmid": 100} if info.kind == "index" else {"colorscale": "Blues"}
    period = format_period(snap.period, filters.period_type, lang)
    _base_layout(fig, lang, translate("chart_map_title", lang, period=period), 480)
    fig.update_layout(
        coloraxis={
            **scale,
            "colorbar": {"title": {"text": translate(info.unit_key, lang)}, "len": 0.6},
        },
    )
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(dragmode=False)  # a fixed map: no accidental panning or zooming
    return fig
