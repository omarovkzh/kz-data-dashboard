"""Tables for the methodology page, built from data/processed/metadata.json (pure functions)."""

import re
from typing import Any

import pandas as pd

from dashboard.i18n import translate, unit_label


def source_titles(metadata: dict[str, Any]) -> dict[str, str]:
    """Map source table key -> BNS table title."""
    return {source["key"]: source["title"] for source in metadata["sources"]}


def sources_table(metadata: dict[str, Any], lang: str) -> pd.DataFrame:
    """Downloaded files: title, retrieval time and a short hash for verification."""
    rows = [
        {
            translate("col_table", lang): source["title"],
            translate("col_retrieved", lang): source["retrieved_at"].replace("T", " ")[:16]
            + " UTC",
            translate("col_sha", lang): source["sha256"][:12],
            translate("col_link", lang): source["final_url"],
        }
        for source in metadata["sources"]
    ]
    return pd.DataFrame(rows)


def _source_name(source_id: str, titles: dict[str, str], lang: str) -> str:
    if source_id == "derived":
        return translate("source_derived", lang)
    return titles.get(source_id, source_id)


def indicators_table(metadata: dict[str, Any], lang: str) -> pd.DataFrame:
    """One row per indicator: unit, source, coverage and how many values are missing."""
    titles = source_titles(metadata)
    items = [*metadata["indicators"], *metadata["median_wage_by_activity"]]
    rows = []
    for item in items:
        frequency = ", ".join(translate(f"period_{pt}", lang) for pt in item["period_types"])
        rows.append(
            {
                translate("col_indicator", lang): translate(f"ind_{item['indicator']}", lang),
                translate("col_unit", lang): unit_label(item["unit"], lang),
                translate("col_source", lang): _source_name(item["source_id"], titles, lang),
                translate(
                    "col_coverage", lang
                ): f"{item['first_period'][:4]}–{item['last_period'][:4]}",
                translate("col_frequency", lang): frequency,
                translate("col_values", lang): item["values"],
                translate("col_missing", lang): item["missing"],
                translate("col_estimates", lang): item["estimates"],
            }
        )
    return pd.DataFrame(rows)


def build_date(metadata: dict[str, Any]) -> str:
    """When the processed data was built, e.g. '2026-12-02 01:22 UTC'."""
    return metadata["built_at"].replace("T", " ")[:16] + " UTC"


MARKER_PATTERN = re.compile(r"<!--\s*(files-table|indicators-table)\s*-->")


def split_content(text: str) -> list[tuple[str, str]]:
    """Split a methodology markdown file at its table markers.

    Returns ("markdown", text) and ("files-table" | "indicators-table", "") parts in order, so
    the page can draw the dynamic tables exactly where the author put the markers.
    """
    parts: list[tuple[str, str]] = []
    position = 0
    for match in MARKER_PATTERN.finditer(text):
        parts.append(("markdown", text[position : match.start()]))
        parts.append((match.group(1), ""))
        position = match.end()
    parts.append(("markdown", text[position:]))
    return [part for part in parts if part[0] != "markdown" or part[1].strip()]
