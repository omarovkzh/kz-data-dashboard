"""Decide whether freshly downloaded source files differ from the committed data.

Used by the scheduled workflow (.github/workflows/refresh-data.yml) after `pipeline.fetch`.
`metadata.json` always changes on a rebuild (timestamps), so we compare the SHA-256 hashes of
the raw files with the hashes recorded in the committed `metadata.json` instead. Only a real
change in a source file leads to a rebuild and a pull request.

Run with `python -m pipeline.refresh [--summary-file PATH]`. When running on GitHub Actions it
writes `changed=true|false` to $GITHUB_OUTPUT.
"""

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pipeline import config
from pipeline.build import METADATA_FILE
from pipeline.fetch import MANIFEST_NAME


@dataclass(frozen=True)
class Change:
    """A source file whose content differs from the committed data."""

    key: str
    title: str
    old_sha256: str | None  # None: the table is new
    new_sha256: str


def changed_sources(manifest: dict[str, Any], committed: dict[str, Any] | None) -> list[Change]:
    """Compare the fresh download manifest with the committed metadata."""
    known = {s["key"]: s["sha256"] for s in (committed or {}).get("sources", [])}
    return [
        Change(table["key"], table["title"], known.get(table["key"]), table["sha256"])
        for table in manifest["tables"]
        if known.get(table["key"]) != table["sha256"]
    ]


def describe(changes: list[Change]) -> str:
    """Markdown body for the pull request."""
    lines = [
        "Automated data refresh: the Bureau of National Statistics published changes.",
        "",
        "| Table | Before | After |",
        "|---|---|---|",
    ]
    for change in changes:
        before = change.old_sha256[:12] if change.old_sha256 else "(new)"
        lines.append(f"| {change.title} | `{before}` | `{change.new_sha256[:12]}` |")
    lines += [
        "",
        "The processed data was rebuilt with `make process`, validated, and the test suite",
        "passed on it. Review the validation warnings in `data/processed/metadata.json` and the",
        "`Data & Methodology` page before merging.",
        "",
        "Source: Bureau of National Statistics of Kazakhstan (stat.gov.kz).",
    ]
    return "\n".join(lines) + "\n"


def _load(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=config.RAW_DIR)
    parser.add_argument("--processed-dir", type=Path, default=config.PROCESSED_DIR)
    parser.add_argument("--summary-file", type=Path, help="write the pull request text here")
    args = parser.parse_args(argv)

    manifest = _load(args.raw_dir / MANIFEST_NAME)
    if manifest is None:
        raise SystemExit(f"No {MANIFEST_NAME} in {args.raw_dir}: run `make fetch` first")
    changes = changed_sources(manifest, _load(args.processed_dir / METADATA_FILE))

    if changes and args.summary_file:
        args.summary_file.write_text(describe(changes), encoding="utf-8")
    print(f"{len(changes)} source file(s) changed: {[c.key for c in changes]}")
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"changed={'true' if changes else 'false'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
