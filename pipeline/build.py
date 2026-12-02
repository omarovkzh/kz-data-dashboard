"""Turn raw BNS files into validated tables in data/processed.

Run with `python -m pipeline.build` (or `make process`) after `make fetch`.

Outputs:
    indicators.parquet               region x period table for five indicators
    median_wage_by_activity.parquet  median wage by economic activity (extra `category` column)
    metadata.json                    sources (hashes, dates), indicator summary, warnings
"""

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from pipeline import config, derive
from pipeline.fetch import MANIFEST_NAME
from pipeline.parsers.median_wage import parse_median_wage
from pipeline.parsers.real_wage import parse_real_wage_index
from pipeline.parsers.wage import parse_wage_region
from pipeline.parsers.yearly import (
    parse_consumption_spending,
    parse_income,
    parse_subsistence_minimum,
)
from pipeline.sources import ATTRIBUTION
from pipeline.validate import validate_table

logger = logging.getLogger(__name__)

INDICATORS_FILE = "indicators.parquet"
MEDIAN_FILE = "median_wage_by_activity.parquet"
METADATA_FILE = "metadata.json"

# Raw file key (see pipeline.sources) -> parser. Order decides nothing; output is sorted.
INDICATOR_PARSERS: dict[str, Callable[[Path], pd.DataFrame]] = {
    "wage_region": parse_wage_region,
    "real_wage_index": parse_real_wage_index,
    "income": parse_income,
    "subsistence_minimum": parse_subsistence_minimum,
    "expenditure": parse_consumption_spending,
}
MEDIAN_KEY = "median_wage"


def raw_file(key: str, raw_dir: Path) -> Path:
    """Find the downloaded file for a source key (extension depends on the real format)."""
    matches = [p for p in raw_dir.glob(f"{key}.*") if p.suffix in {".xlsx", ".xls"}]
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected one raw file for {key!r} in {raw_dir}; run `make fetch`")
    return matches[0]


def build_tables(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse all raw files; return (indicators, median wage by activity)."""
    parts = [parser(raw_file(key, raw_dir)) for key, parser in INDICATOR_PARSERS.items()]
    indicators = pd.concat(parts, ignore_index=True)
    indicators = pd.concat([indicators, derive.derive_wage_to_subsistence(indicators)])
    indicators = indicators.sort_values(
        ["indicator", "region_code", "period_type", "period"], ignore_index=True
    )
    median = parse_median_wage(raw_file(MEDIAN_KEY, raw_dir))
    return indicators, median


def summarize(table: pd.DataFrame) -> list[dict[str, object]]:
    """One summary row per indicator, for metadata.json and the methodology page."""
    summary = []
    for indicator, group in table.groupby("indicator"):
        with_values = group.dropna(subset=["value"])
        summary.append(
            {
                "indicator": indicator,
                "unit": group["unit"].iloc[0],
                "source_id": group["source_id"].iloc[0],
                "period_types": sorted(group["period_type"].unique()),
                "first_period": with_values["period"].min().date().isoformat(),
                "last_period": with_values["period"].max().date().isoformat(),
                "rows": len(group),
                "values": len(with_values),
                "missing": int((group["status"] == "missing").sum()),
                "estimates": int((group["status"] == "estimate").sum()),
            }
        )
    return summary


def build_all(
    raw_dir: Path | None = None,
    processed_dir: Path | None = None,
    *,
    check_coverage: bool = True,
) -> dict[str, object]:
    """Parse, validate and save everything; returns the metadata that was written."""
    raw_dir = raw_dir or config.RAW_DIR
    processed_dir = processed_dir or config.PROCESSED_DIR
    indicators, median = build_tables(raw_dir)

    reports = {
        "indicators": validate_table(indicators, check_coverage=check_coverage),
        "median_wage_by_activity": validate_table(
            median, extra_columns=("category",), check_coverage=check_coverage
        ),
    }
    for name, report in reports.items():
        for warning in report.warnings:
            logger.warning("%s: %s", name, warning)
        report.raise_if_failed()  # nothing is written if any table is invalid

    processed_dir.mkdir(parents=True, exist_ok=True)
    indicators.to_parquet(processed_dir / INDICATORS_FILE, index=False)
    median.to_parquet(processed_dir / MEDIAN_FILE, index=False)

    manifest_path = raw_dir / MANIFEST_NAME
    sources = (
        json.loads(manifest_path.read_text(encoding="utf-8"))["tables"]
        if manifest_path.exists()
        else []
    )
    metadata = {
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "attribution": ATTRIBUTION,
        "sources": [
            {k: s[k] for k in ("key", "title", "element_id", "final_url", "retrieved_at", "sha256")}
            for s in sources
        ],
        "derived": [
            {
                "indicator": derive.INDICATOR,
                "formula": derive.FORMULA,
                "inputs": list(derive.INPUTS),
            }
        ],
        "indicators": summarize(indicators),
        "median_wage_by_activity": summarize(median),
        "warnings": {name: report.warnings for name, report in reports.items()},
    }
    (processed_dir / METADATA_FILE).write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return metadata


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    metadata = build_all()
    for item in metadata["indicators"]:  # type: ignore[attr-defined]
        logger.info(
            "%-22s %5d rows, %s to %s",
            item["indicator"],
            item["rows"],
            item["first_period"],
            item["last_period"],
        )
    logger.info("Saved to %s", config.PROCESSED_DIR)


if __name__ == "__main__":
    main()
