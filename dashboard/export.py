"""CSV export of the filtered data (pure functions, no Streamlit).

Every exported row names its source, so the attribution travels with the file.
"""

import pandas as pd

from dashboard.logic import Filters

BNS_TERMS_URL = "https://stat.gov.kz/en/description/"
SOURCE_DERIVED = (
    "Derived by this dashboard: average monthly wage / subsistence minimum "
    f"(both from the Bureau of National Statistics of Kazakhstan, {BNS_TERMS_URL})"
)

BASE_COLUMNS = [
    "region_code",
    "region_name_ru",
    "region_name_en",
    "indicator",
    "period",
    "period_type",
    "value",
    "unit",
    "status",
    "source",
]


def source_label(source_id: str, titles: dict[str, str]) -> str:
    """Attribution text for one source table id."""
    if source_id == "derived":
        return SOURCE_DERIVED
    title = titles.get(source_id, source_id)
    return (
        f"Bureau of National Statistics of Kazakhstan (stat.gov.kz), table: {title}; "
        f"{BNS_TERMS_URL}"
    )


def build_csv(table: pd.DataFrame, regions: pd.DataFrame, titles: dict[str, str]) -> bytes:
    """Return the table as CSV bytes (UTF-8 with BOM so Excel reads Cyrillic correctly).

    `table` is a long table as in data/processed (an optional `category` column is kept).
    Missing values are written as empty cells, never as zeros.
    """
    names = regions.set_index("iso_code")[["name_ru", "name_en"]]
    out = table.copy()
    out["region_name_ru"] = out["region_code"].map(names["name_ru"])
    out["region_name_en"] = out["region_code"].map(names["name_en"])
    out["source"] = out["source_id"].map(lambda source_id: source_label(source_id, titles))
    out["period"] = out["period"].dt.strftime("%Y-%m-%d")
    columns = BASE_COLUMNS + (["category"] if "category" in out.columns else [])
    return out[columns].to_csv(index=False).encode("utf-8-sig")


def csv_filename(filters: Filters) -> str:
    """e.g. kz_wages_wage_nominal_year_2010-2025.csv"""
    start, end = filters.year_range
    return f"kz_wages_{filters.indicator}_{filters.period_type}_{start}-{end}.csv"
