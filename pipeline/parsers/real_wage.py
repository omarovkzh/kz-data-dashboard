"""Parser for "Index of real wage by region" (BNS element 101416)."""

from pathlib import Path

import pandas as pd

from pipeline.parsers.common import parse_wide_regional_table

INDICATOR = "real_wage_index_yoy"
UNIT = "% of same period of previous year"
SOURCE_ID = "real_wage_index"
SHEET = "quarter"
# The sheet stacks two tables: (1) % of the previous month and (2) % of the same period of
# the previous year. We use (2): it is unambiguous for months, quarters and years alike.
YEAR_ROW, LABEL_ROW, FIRST_DATA_ROW = 29, 30, 32


def parse_real_wage_index(path: Path) -> pd.DataFrame:
    """Read the BNS real wage index workbook and return the long-format table."""
    raw = pd.read_excel(path, sheet_name=SHEET, header=None)
    return parse_wide_regional_table(
        raw,
        indicator=INDICATOR,
        unit=UNIT,
        source_id=SOURCE_ID,
        year_row=YEAR_ROW,
        label_row=LABEL_ROW,
        first_data_row=FIRST_DATA_ROW,
    )
