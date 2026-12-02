"""Paths the dashboard reads from. It never imports from `pipeline/` (see CLAUDE.md)."""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("KZ_DATA_DIR", REPO_ROOT / "data"))
PROCESSED_DIR = DATA_DIR / "processed"
REFERENCE_DIR = DATA_DIR / "reference"  # region names; small hand-maintained table

INDICATORS_FILE = PROCESSED_DIR / "indicators.parquet"
MEDIAN_FILE = PROCESSED_DIR / "median_wage_by_activity.parquet"
METADATA_FILE = PROCESSED_DIR / "metadata.json"
GEOJSON_FILE = PROCESSED_DIR / "regions.geojson"
REGIONS_FILE = REFERENCE_DIR / "regions.csv"

CONTENT_DIR = Path(__file__).resolve().parent / "content"  # methodology texts (RU/EN markdown)
REPO_URL = "https://github.com/omarovkzh/kz-data-dashboard"
