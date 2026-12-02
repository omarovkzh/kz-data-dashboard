"""Plotly figure builders for the overview page (pure functions, no Streamlit).

Colours: the line palette is the Okabe-Ito set (distinguishable with colour-vision
deficiencies) without black and light yellow, so it reads on both light and dark themes.
Layout colours are left to Streamlit's theme (`theme="streamlit"` in st.plotly_chart).
"""

import copy
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from dashboard.formatting import format_period, format_value
from dashboard.i18n import translate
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
        start, end = filters.year_range
        for year in BOUNDARY_CHANGE_YEARS:
            if start < year <= end:  # a line at the first year of data adds nothing
                fig.add_vline(
                    x=pd.Timestamp(year, 1, 1).timestamp() * 1000,
                    line={"width": 1, "dash": "dot", "color": NATIONAL_COLOR},
                    annotation_text=str(year),
                    annotation_position="top left",
                    annotation_font={"size": 11, "color": NATIONAL_COLOR},
                )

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
        axis_range = [0, values["value"].max() * 1.25]
    _base_layout(fig, lang, title, 620)
    fig.update_xaxes(gridcolor=GRID_COLOR, range=axis_range)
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
    return fig
