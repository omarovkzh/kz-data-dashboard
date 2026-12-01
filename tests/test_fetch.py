import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pipeline import fetch
from pipeline.sources import SOURCE_TABLES, SourceTable

XLSX_BYTES = b"PK\x03\x04" + b"fake-xlsx-body"
XLS_BYTES = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"fake-xls-body"
TABLE = SourceTable("demo", 123, "Demo table")
NOW = datetime(2026, 12, 2, 10, 30, tzinfo=UTC)


class FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200, url: str = "https://x/final"):
        self.content = content
        self.status_code = status_code
        self.url = url


class FakeSession:
    """Stands in for requests.Session so tests never touch the network."""

    def __init__(self, responses: dict[str, FakeResponse]):
        self.responses = responses
        self.headers: dict[str, str] = {}
        self.requested: list[str] = []

    def get(self, url: str, timeout: float) -> FakeResponse:
        self.requested.append(url)
        return self.responses[url]


def test_detect_format_by_signature() -> None:
    assert fetch.detect_format(XLSX_BYTES) == "xlsx"
    assert fetch.detect_format(XLS_BYTES) == "xls"


def test_detect_format_rejects_html_error_pages() -> None:
    with pytest.raises(fetch.FetchError):
        fetch.detect_format(b"<html>Service unavailable</html>")


def test_build_entry_records_provenance() -> None:
    entry = fetch.build_entry(TABLE, XLS_BYTES, "https://final/file.xls", NOW)
    assert entry.file == "demo.xls"  # real format wins over any ".xlsx" name in the URL
    assert entry.sha256 == hashlib.sha256(XLS_BYTES).hexdigest()
    assert entry.bytes == len(XLS_BYTES)
    assert entry.retrieved_at == "2026-12-02T10:30:00+00:00"
    assert entry.final_url == "https://final/file.xls"
    assert "stat.gov.kz" in entry.attribution


def test_fetch_all_saves_files_and_manifest(tmp_path: Path) -> None:
    second = SourceTable("other", 456, "Other table")
    session = FakeSession(
        {TABLE.url: FakeResponse(XLSX_BYTES), second.url: FakeResponse(XLS_BYTES)}
    )
    entries = fetch.fetch_all((TABLE, second), raw_dir=tmp_path, session=session, pause=0)

    assert session.headers["User-Agent"] == fetch.USER_AGENT
    assert session.requested == [TABLE.url, second.url]  # sequential, in order
    assert (tmp_path / "demo.xlsx").read_bytes() == XLSX_BYTES
    assert (tmp_path / "other.xls").read_bytes() == XLS_BYTES
    manifest = json.loads((tmp_path / fetch.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert [t["key"] for t in manifest["tables"]] == ["demo", "other"]
    assert len(entries) == 2


def test_refetch_replaces_file_saved_under_other_extension(tmp_path: Path) -> None:
    (tmp_path / "demo.xls").write_bytes(b"old")
    session = FakeSession({TABLE.url: FakeResponse(XLSX_BYTES)})
    fetch.fetch_all((TABLE,), raw_dir=tmp_path, session=session, pause=0)
    assert not (tmp_path / "demo.xls").exists()
    assert (tmp_path / "demo.xlsx").exists()


def test_http_error_raises_and_writes_no_manifest(tmp_path: Path) -> None:
    session = FakeSession({TABLE.url: FakeResponse(b"", status_code=503)})
    with pytest.raises(fetch.FetchError, match="HTTP 503"):
        fetch.fetch_all((TABLE,), raw_dir=tmp_path, session=session, pause=0)
    assert not (tmp_path / fetch.MANIFEST_NAME).exists()


def test_registry_has_unique_keys_and_only_bns_urls() -> None:
    keys = [table.key for table in SOURCE_TABLES]
    assert len(keys) == len(set(keys))
    assert all(table.url.startswith("https://stat.gov.kz/") for table in SOURCE_TABLES)
    assert not any("taldau" in table.url for table in SOURCE_TABLES)
