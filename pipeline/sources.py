"""Registry of the source tables the pipeline downloads (Bureau of National Statistics)."""

from dataclasses import dataclass

BNS_FILE_URL = "https://stat.gov.kz/api/iblock/element/{element_id}/file/en/"

ATTRIBUTION = (
    "Bureau of National Statistics of the Agency for Strategic planning and reforms of the "
    "Republic of Kazakhstan (stat.gov.kz). Free reuse with a reference to the source: "
    "https://stat.gov.kz/en/description/"
)


@dataclass(frozen=True)
class SourceTable:
    """One downloadable BNS table. `element_id` is stable; the file behind it is replaced."""

    key: str
    element_id: int
    title: str

    @property
    def url(self) -> str:
        return BNS_FILE_URL.format(element_id=self.element_id)


SOURCE_TABLES: tuple[SourceTable, ...] = (
    SourceTable("wage_region", 56526, "Average monthly wage by regions (2010-2026)"),
    SourceTable("real_wage_index", 101416, "Index of real wage by region (2010-2026)"),
    SourceTable("median_wage", 472676, "Median wage by types of economic activity and regions"),
    SourceTable("income", 48510, "Average per capita nominal monetary income (year)"),
    SourceTable("subsistence_minimum", 53779, "The average subsistence level per capita"),
    SourceTable("expenditure", 84748, "Household income used for consumption by region"),
)
