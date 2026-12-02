import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from pipeline import build
from pipeline.validate import ValidationError, ValidationReport

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_KEYS = [
    "wage_region",
    "real_wage_index",
    "income",
    "subsistence_minimum",
    "expenditure",
    "median_wage",
]


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """A raw folder laid out like `make fetch` output, filled with the small fixtures."""
    raw = tmp_path / "raw"
    raw.mkdir()
    for key in FIXTURE_KEYS:
        shutil.copy(FIXTURES / f"{key}_sample.xlsx", raw / f"{key}.xlsx")
    return raw


def test_build_writes_parquet_and_metadata(raw_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "processed"
    metadata = build.build_all(raw_dir, out, check_coverage=False)

    indicators = pd.read_parquet(out / build.INDICATORS_FILE)
    median = pd.read_parquet(out / build.MEDIAN_FILE)
    assert set(indicators["indicator"]) == {
        "wage_nominal",
        "real_wage_index_yoy",
        "income_per_capita",
        "subsistence_minimum",
        "consumption_spending",
        "wage_to_subsistence",  # derived from wage and subsistence minimum
    }
    assert set(indicators.loc[indicators["indicator"] == "wage_to_subsistence", "source_id"]) == {
        "derived"
    }
    assert "category" in median.columns and "category" not in indicators.columns
    assert pd.api.types.is_datetime64_any_dtype(indicators["period"])

    saved = json.loads((out / build.METADATA_FILE).read_text(encoding="utf-8"))
    assert saved["indicators"] == metadata["indicators"]
    assert "stat.gov.kz" in saved["attribution"]
    wage = next(i for i in saved["indicators"] if i["indicator"] == "wage_nominal")
    assert wage["unit"] == "KZT per month"
    assert wage["period_types"] == ["month", "quarter", "year"]
    assert wage["first_period"] == "2010-01-01"


def test_build_is_deterministic_for_the_data_files(raw_dir: Path, tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    build.build_all(raw_dir, first, check_coverage=False)
    build.build_all(raw_dir, second, check_coverage=False)
    for name in (build.INDICATORS_FILE, build.MEDIAN_FILE):
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_metadata_lists_sources_from_the_fetch_manifest(raw_dir: Path, tmp_path: Path) -> None:
    entry = {
        "key": "wage_region",
        "title": "t",
        "element_id": 1,
        "final_url": "https://x",
        "retrieved_at": "2026-12-02T00:00:00+00:00",
        "sha256": "abc",
    }
    (raw_dir / "manifest.json").write_text(json.dumps({"tables": [entry]}), encoding="utf-8")
    metadata = build.build_all(raw_dir, tmp_path / "out", check_coverage=False)
    assert metadata["sources"] == [{k: v for k, v in entry.items()}]


def test_missing_raw_file_points_to_make_fetch(raw_dir: Path, tmp_path: Path) -> None:
    (raw_dir / "income.xlsx").unlink()
    with pytest.raises(FileNotFoundError, match="make fetch"):
        build.build_all(raw_dir, tmp_path / "out")


def test_invalid_data_writes_nothing(
    raw_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    failing = ValidationReport(errors=["boom"])
    monkeypatch.setattr(build, "validate_table", lambda *args, **kwargs: failing)
    out = tmp_path / "out"
    with pytest.raises(ValidationError, match="boom"):
        build.build_all(raw_dir, out)
    assert not out.exists()
