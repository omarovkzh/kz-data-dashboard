"""Download raw source files and record where they came from (a manifest).

Run with `python -m pipeline.fetch` (or `make fetch`). Politeness rules: one request at a
time, a pause between requests, a descriptive User-Agent. We only download the documented
file links; taldau.stat.gov.kz is never used because its robots.txt disallows crawlers.
"""

import hashlib
import json
import logging
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import requests

from pipeline import config
from pipeline.sources import ATTRIBUTION, SOURCE_TABLES, SourceTable

logger = logging.getLogger(__name__)

USER_AGENT = "kz-wages-dashboard/0.1 (open-data portfolio project)"
MANIFEST_NAME = "manifest.json"
REQUEST_PAUSE_SECONDS = 1.0
TIMEOUT_SECONDS = 60

# BNS serves some legacy .xls files under an ".xlsx" name, so we detect the real format
# from the first bytes instead of trusting names or Content-Type headers.
_XLSX_MAGIC = b"PK\x03\x04"  # zip container
_XLS_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # OLE2 container


class FetchError(RuntimeError):
    """Raised when a download fails or does not look like a spreadsheet."""


@dataclass(frozen=True)
class ManifestEntry:
    """Provenance of one downloaded file."""

    key: str
    title: str
    element_id: int
    requested_url: str
    final_url: str
    file: str
    format: str
    bytes: int
    sha256: str
    retrieved_at: str
    attribution: str


def detect_format(content: bytes) -> str:
    """Return 'xlsx' or 'xls' based on file signature; raise if it is neither."""
    if content.startswith(_XLSX_MAGIC):
        return "xlsx"
    if content.startswith(_XLS_MAGIC):
        return "xls"
    raise FetchError(f"Not an Excel file (starts with {content[:12]!r})")


def build_entry(
    table: SourceTable, content: bytes, final_url: str, retrieved_at: datetime
) -> ManifestEntry:
    """Describe a downloaded file; pure function, no I/O."""
    file_format = detect_format(content)
    return ManifestEntry(
        key=table.key,
        title=table.title,
        element_id=table.element_id,
        requested_url=table.url,
        final_url=final_url,
        file=f"{table.key}.{file_format}",
        format=file_format,
        bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        retrieved_at=retrieved_at.isoformat(timespec="seconds"),
        attribution=ATTRIBUTION,
    )


def fetch_table(session: requests.Session, table: SourceTable, raw_dir: Path) -> ManifestEntry:
    """Download one table into `raw_dir` and return its manifest entry."""
    response = session.get(table.url, timeout=TIMEOUT_SECONDS)
    if response.status_code != 200:
        raise FetchError(f"{table.key}: HTTP {response.status_code} from {table.url}")
    entry = build_entry(table, response.content, response.url, datetime.now(UTC))
    # Drop a previous copy saved under the other extension, so only one file per table remains.
    for stale in raw_dir.glob(f"{table.key}.*"):
        stale.unlink()
    (raw_dir / entry.file).write_bytes(response.content)
    logger.info("Saved %s (%d bytes)", entry.file, entry.bytes)
    return entry


def write_manifest(entries: list[ManifestEntry], raw_dir: Path) -> Path:
    """Write the manifest next to the raw files."""
    path = raw_dir / MANIFEST_NAME
    payload = {"tables": [asdict(entry) for entry in entries]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def fetch_all(
    tables: tuple[SourceTable, ...] = SOURCE_TABLES,
    raw_dir: Path | None = None,
    session: requests.Session | None = None,
    pause: float = REQUEST_PAUSE_SECONDS,
) -> list[ManifestEntry]:
    """Download every table sequentially and write the manifest."""
    raw_dir = raw_dir or config.RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)
    session = session or requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    entries: list[ManifestEntry] = []
    for index, table in enumerate(tables):
        if index:
            time.sleep(pause)
        entries.append(fetch_table(session, table, raw_dir))
    write_manifest(entries, raw_dir)
    return entries


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    entries = fetch_all()
    logger.info("Done: %d files, manifest at %s", len(entries), config.RAW_DIR / MANIFEST_NAME)


if __name__ == "__main__":
    main()
