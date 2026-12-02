"""Indicators computed from the published tables (clearly marked as derived).

The only derived indicator is the average wage expressed in subsistence minimums:

    wage_to_subsistence = average monthly nominal wage / subsistence minimum (same region, year)

It answers "how many subsistence minimums does the average wage cover?". Both inputs are
yearly values in tenge per month, so the ratio has no unit. It is not an official statistic:
the wage is per employee while the subsistence minimum is per person, so a household with
dependents covers fewer minimums than this ratio suggests.
"""

import pandas as pd

from pipeline.parsers.wage import INDICATOR as WAGE
from pipeline.parsers.yearly import SUBSISTENCE_INDICATOR as SUBSISTENCE

INDICATOR = "wage_to_subsistence"
UNIT = "x subsistence minimum"
SOURCE_ID = "derived"
INPUTS = (WAGE, SUBSISTENCE)
FORMULA = "wage_nominal (yearly) / subsistence_minimum (yearly)"


def derive_wage_to_subsistence(indicators: pd.DataFrame) -> pd.DataFrame:
    """Compute the ratio for every region and year where both inputs have a row.

    A missing input gives a missing ratio (never a guess). The ratio is an estimate when
    either input is an estimate. Rows exist only where both source tables have a row.
    """
    keys = ["region_code", "period"]
    yearly = indicators[indicators["period_type"] == "year"]
    wage = yearly[yearly["indicator"] == WAGE][[*keys, "value", "status"]]
    subsistence = yearly[yearly["indicator"] == SUBSISTENCE][[*keys, "value", "status"]]
    both = wage.merge(subsistence, on=keys, suffixes=("_wage", "_sub"))

    ratio = both["value_wage"] / both["value_sub"]
    has_value = ratio.notna()
    estimate = (both["status_wage"] == "estimate") | (both["status_sub"] == "estimate")
    status = pd.Series("missing", index=both.index)
    status[has_value] = "ok"
    status[has_value & estimate] = "estimate"
    return pd.DataFrame(
        {
            "region_code": both["region_code"],
            "indicator": INDICATOR,
            "period": both["period"],
            "period_type": "year",
            "value": ratio.astype(float),
            "unit": UNIT,
            "status": status,
            "source_id": SOURCE_ID,
        }
    ).reset_index(drop=True)
