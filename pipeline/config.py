"""Central place for filesystem paths, so no other module hardcodes them."""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# KZ_DATA_DIR lets tests and CI point the pipeline at a different data folder.
DATA_DIR = Path(os.environ.get("KZ_DATA_DIR", REPO_ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REFERENCE_DIR = DATA_DIR / "reference"
