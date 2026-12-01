"""Parser for "Median wage by types of economic activity and regions" (BNS element 472676).

Layout: regions are column groups (one name above each group), years are in the next row,
economic activities are rows. This does not fit the shared region-by-period schema, so the
output has one extra column, `category` (the economic activity), and is saved separately.
"""

from pathlib import Path

import pandas as pd

from pipeline.parsers.common import COLUMNS, parse_value, parse_year, to_long_table
from pipeline.regions import resolve_region

INDICATOR = "wage_median"
UNIT = "KZT per month"
SOURCE_ID = "median_wage"
REGION_ROW, YEAR_ROW, FIRST_DATA_ROW = 3, 4, 5
# The last column of every group (2026) has no stated period (full year? part of it?), so it
# is excluded instead of being presented as a yearly value.
EXCLUDED_YEARS = frozenset({2026})
# The table covers the 17 regions and 3 cities, but has no whole-country column.


def parse_median_wage(path: Path) -> pd.DataFrame:
    """Read the BNS median wage workbook and return a long table with a `category` column."""
    raw = pd.read_excel(path, header=None)
    region_names = raw.iloc[REGION_ROW].ffill()

    columns: list[tuple[int, str, int]] = []
    for col in range(1, raw.shape[1]):
        year = parse_year(raw.iloc[YEAR_ROW, col])
        if year not in EXCLUDED_YEARS:
            columns.append((col, resolve_region(str(region_names.iloc[col])), year))

    rows: list[dict[str, object]] = []
    for row in range(FIRST_DATA_ROW, raw.shape[0]):
        activity = raw.iloc[row, 0]
        if pd.isna(activity) or str(activity).startswith("*"):
            break  # footnotes follow the last activity
        for col, region_code, year in columns:
            value, status = parse_value(raw.iloc[row, col])
            rows.append(
                {
                    "region_code": region_code,
                    "indicator": INDICATOR,
                    "period": pd.Timestamp(year, 1, 1),
                    "period_type": "year",
                    "value": value,
                    "unit": UNIT,
                    "status": status,
                    "source_id": SOURCE_ID,
                    "category": " ".join(str(activity).split()),
                }
            )
    return to_long_table(rows, extra_columns=["category"])[[*COLUMNS, "category"]]
