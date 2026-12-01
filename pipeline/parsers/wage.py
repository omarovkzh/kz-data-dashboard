"""Parser for "Average monthly wage by regions" (BNS element 56526)."""

from pathlib import Path

import pandas as pd

from pipeline.parsers.common import parse_wide_regional_table

INDICATOR = "wage_nominal"
UNIT = "KZT per month"
SOURCE_ID = "wage_region"
# The sheet named "quarter" holds months (2010-2014), quarters (2015+) and yearly values.
# The "period" sheet holds cumulative periods (Jan-Mar, Jan-Jun...) and is not used.
SHEET = "quarter"


def parse_wage_region(path: Path) -> pd.DataFrame:
    """Read the BNS wage workbook and return the long-format table."""
    raw = pd.read_excel(path, sheet_name=SHEET, header=None)
    return parse_wide_regional_table(raw, indicator=INDICATOR, unit=UNIT, source_id=SOURCE_ID)
