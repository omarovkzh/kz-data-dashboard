"""Regenerate the test fixtures from the real files in data/raw (run `make fetch` first).

    .venv/bin/python tests/fixtures/make_fixtures.py

Each fixture keeps every row of the sheet (so row positions match the real layout) and only a
handful of columns. No values are edited.
"""

import warnings
from pathlib import Path

import pandas as pd

from pipeline.config import RAW_DIR

OUT = Path(__file__).parent
warnings.filterwarnings("ignore")


def cols_by_header(raw: pd.DataFrame, header_row: int, wanted: set[str]) -> list[int]:
    """Columns whose header cell (as text, trimmed of '.0') is in `wanted`."""
    found = []
    for col in range(1, raw.shape[1]):
        text = str(raw.iloc[header_row, col]).removesuffix(".0")
        if text in wanted:
            found.append(col)
    return found


def monthly_quarterly(name: str, sheet: str, year_row: int, label_row: int) -> None:
    raw = pd.read_excel(RAW_DIR / f"{name}.xlsx", sheet_name=sheet, header=None)
    years = raw.iloc[year_row].ffill().astype(str).str.removesuffix(".0")
    labels = raw.iloc[label_row].astype(str).str.split().str.join(" ").str.casefold()
    wanted = {
        ("2010", "january"),
        ("2010", "february"),
        ("2010", "year"),
        ("2025", "first quarter"),
        ("2025", "year"),
        ("2026", "first quarter"),
    }
    keep = [0] + [c for c in range(1, raw.shape[1]) if (years[c], labels[c]) in wanted]
    raw.iloc[:, keep].to_excel(
        OUT / f"{name}_sample.xlsx", sheet_name=sheet, header=False, index=False
    )


def yearly(name: str, path: Path, sheet: str | int, header_row: int, years: set[str], first: int):
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    keep = list(range(first)) + cols_by_header(raw, header_row, years)
    out = OUT / f"{name}_sample.xlsx"
    sheet_name = sheet if isinstance(sheet, str) else "Sheet1"
    raw.iloc[:, keep].to_excel(out, sheet_name=sheet_name, header=False, index=False)


def main() -> None:
    monthly_quarterly("wage_region", "quarter", 1, 2)
    monthly_quarterly("real_wage_index", "quarter", 29, 30)  # second block: YoY index
    yearly("income", RAW_DIR / "income.xlsx", "Indicator", 3, {"2001", "2021", "20221)", "2025"}, 2)
    yearly("subsistence_minimum", RAW_DIR / "subsistence_minimum.xls", "ВПМ", 3,
           {"1997", "2017", "2018", "2019", "2025"}, 1)  # fmt: skip
    yearly(
        "expenditure",
        RAW_DIR / "expenditure.xlsx",
        0,
        3,
        {"2001", "2017", "2018*", "2022*", "2025"},
        1,
    )
    median = pd.read_excel(RAW_DIR / "median_wage.xls", header=None)
    median.iloc[:, list(range(0, 13))].to_excel(  # Abay + Akmola groups
        OUT / "median_wage_sample.xlsx", header=False, index=False
    )


if __name__ == "__main__":
    main()
