"""Parsers for the yearly regional tables: income, subsistence minimum, consumption spending."""

from pathlib import Path

import pandas as pd

from pipeline.parsers.common import parse_yearly_regional_table

# --- Average per capita nominal monetary income (BNS element 48510) ---------------------------
# Footnote 1 on the 2022 column: "data recalculated due to updates from data sources", so the
# 2021 -> 2022 jump is partly a revision, not only growth.


def parse_income(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="Indicator", header=None)
    return parse_yearly_regional_table(
        raw,
        indicator="income_per_capita",
        unit="KZT per month",
        source_id="income",
        name_col=1,
        first_value_col=2,
        kato_col=0,
    )


SUBSISTENCE_INDICATOR = "subsistence_minimum"

# --- Subsistence minimum (BNS element 53779) -------------------------------------------------
# The sheet stacks two tables; we read the first (tenge). The second ("as a percentage of the
# previous year") is derivable and is skipped. Footnote 3: "1997 - 2018 data for the South
# Kazakhstan region" is printed on the Turkistan row, so those years go to the legacy region.


def parse_subsistence_minimum(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name="ВПМ", header=None)
    return parse_yearly_regional_table(
        raw,
        indicator=SUBSISTENCE_INDICATOR,
        unit="KZT per month (annual average)",
        source_id="subsistence_minimum",
        legacy_until={"KZ-61": (2018, "KZ-YUZ")},
    )


# --- Household income used for consumption (BNS element 84748) -------------------------------
# Listed by BNS as "cash expenditures of households"; the sheet itself is titled "Household
# income used for consumption". Footnotes mark estimated values for specific regions only.

CONSUMPTION_ESTIMATES = {
    2018: frozenset({"KZ-61", "KZ-79"}),  # Turkistan, Shymkent
    2022: frozenset({"KZ-10", "KZ-19", "KZ-33", "KZ-35", "KZ-62", "KZ-63"}),
}


def parse_consumption_spending(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=0, header=None)
    return parse_yearly_regional_table(
        raw,
        indicator="consumption_spending",
        unit="KZT per capita per month",
        source_id="expenditure",
        estimate_cells=CONSUMPTION_ESTIMATES,
    )
