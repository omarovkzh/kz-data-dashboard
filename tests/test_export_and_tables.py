import io
import json
import re

import pandas as pd
import pytest

from dashboard import config, export, tables
from dashboard.i18n import LANGUAGES
from dashboard.logic import Filters, select


@pytest.fixture(scope="module")
def metadata() -> dict:
    return json.loads(config.METADATA_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def regions() -> pd.DataFrame:
    return pd.read_csv(config.REGIONS_FILE, dtype=str, keep_default_na=False)


@pytest.fixture(scope="module")
def indicators() -> pd.DataFrame:
    return pd.read_parquet(config.INDICATORS_FILE)


# --- CSV export --------------------------------------------------------------------------


def read_back(payload: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(payload), encoding="utf-8-sig", dtype=str, keep_default_na=False)


def test_csv_has_attribution_names_and_empty_cells_for_missing_values(
    indicators: pd.DataFrame, regions: pd.DataFrame, metadata: dict
) -> None:
    filters = Filters("wage_nominal", "year", (2015, 2025), ("KZ-10",))
    payload = export.build_csv(select(indicators, filters), regions, tables.source_titles(metadata))
    assert payload.startswith(b"\xef\xbb\xbf")  # BOM, so Excel reads Cyrillic
    csv = read_back(payload)
    assert list(csv.columns) == export.BASE_COLUMNS
    assert set(csv["region_code"]) == {"KZ", "KZ-10"}
    abai = csv[csv["region_code"] == "KZ-10"]
    assert (abai["region_name_ru"] == "Абайская область").all()
    assert abai["region_name_en"].iloc[0] == "Abai"
    assert (csv["source"].str.contains("stat.gov.kz")).all()
    # Abai did not exist before 2022: empty value, status missing (never 0)
    early = abai[abai["period"] == "2015-01-01"].iloc[0]
    assert early["value"] == "" and early["status"] == "missing"
    late = abai[abai["period"] == "2025-01-01"].iloc[0]
    assert float(late["value"]) > 0 and late["status"] in {"ok", "estimate"}
    assert late["period_type"] == "year"


def test_derived_rows_are_attributed_as_derived(
    indicators: pd.DataFrame, regions: pd.DataFrame, metadata: dict
) -> None:
    filters = Filters("wage_to_subsistence", "year", (2020, 2025), ())
    csv = read_back(
        export.build_csv(select(indicators, filters), regions, tables.source_titles(metadata))
    )
    assert csv["source"].str.startswith("Derived by this dashboard").all()


def test_category_column_is_kept_for_the_activity_table(
    regions: pd.DataFrame, metadata: dict
) -> None:
    median = pd.read_parquet(config.MEDIAN_FILE).head(3)
    csv = read_back(export.build_csv(median, regions, tables.source_titles(metadata)))
    assert list(csv.columns) == [*export.BASE_COLUMNS, "category"]


def test_filename_describes_the_selection() -> None:
    filters = Filters("wage_nominal", "quarter", (2015, 2026), ())
    assert export.csv_filename(filters) == "kz_wages_wage_nominal_quarter_2015-2026.csv"


def test_full_export_round_trips_every_row(
    indicators: pd.DataFrame, regions: pd.DataFrame, metadata: dict
) -> None:
    csv = read_back(export.build_csv(indicators, regions, tables.source_titles(metadata)))
    assert len(csv) == len(indicators)
    assert (csv["value"] == "").sum() == indicators["value"].isna().sum()  # gaps stay empty


# --- methodology tables --------------------------------------------------------------------


@pytest.mark.parametrize("lang", LANGUAGES)
def test_indicator_table_lists_every_indicator_with_coverage(metadata: dict, lang: str) -> None:
    table = tables.indicators_table(metadata, lang)
    assert len(table) == len(metadata["indicators"]) + len(metadata["median_wage_by_activity"])
    assert not table.isna().any().any()
    wage = table[table.iloc[:, 0].str.contains("зарплата|wage", case=False)].iloc[0]
    assert any(str(cell).startswith("2010–") for cell in wage.tolist())  # coverage from 2010


@pytest.mark.parametrize("lang", LANGUAGES)
def test_sources_table_has_hash_prefix_and_utc_time(metadata: dict, lang: str) -> None:
    table = tables.sources_table(metadata, lang)
    assert len(table) == 6
    assert table.iloc[:, 2].str.fullmatch(r"[0-9a-f]{12}").all()
    assert table.iloc[:, 1].str.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC").all()


def test_build_date_is_readable(metadata: dict) -> None:
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC", tables.build_date(metadata))


# --- methodology content files ------------------------------------------------------------


def test_split_content_keeps_text_order_and_marker_positions() -> None:
    text = "intro\n<!-- files-table -->\nmiddle\n<!--indicators-table-->\nend\n"
    assert tables.split_content(text) == [
        ("markdown", "intro\n"),
        ("files-table", ""),
        ("markdown", "\nmiddle\n"),
        ("indicators-table", ""),
        ("markdown", "\nend\n"),
    ]


def test_split_content_drops_empty_text_parts() -> None:
    assert tables.split_content("<!-- files-table -->") == [("files-table", "")]


def read_content(lang: str) -> str:
    return (config.CONTENT_DIR / f"methodology_{lang}.md").read_text(encoding="utf-8")


def test_both_languages_have_the_same_structure() -> None:
    def outline(lang: str) -> tuple[int, list[str], int]:
        text = read_content(lang)
        headings = len(re.findall(r"^## ", text, flags=re.MULTILINE))
        markers = [kind for kind, _ in tables.split_content(text) if kind != "markdown"]
        bullets = len(re.findall(r"^- \*\*", text, flags=re.MULTILINE))
        return headings, markers, bullets

    assert outline("ru") == outline("en")
    assert outline("en")[1] == ["files-table", "indicators-table"]


@pytest.mark.parametrize(("lang", "taldau"), [("ru", "Талдау"), ("en", "Taldau")])
def test_content_names_the_sources_licenses_and_the_taldau_exclusion(
    lang: str, taldau: str
) -> None:
    text = read_content(lang)
    for needle in ("stat.gov.kz/en/description", "ODbL", "openstreetmap.org/copyright", taldau):
        assert needle in text, needle
    assert "robots.txt" in text


def test_every_stored_unit_has_a_russian_label(metadata: dict, indicators: pd.DataFrame) -> None:
    from dashboard.i18n import UNITS_RU, unit_label

    stored = set(indicators["unit"]) | set(pd.read_parquet(config.MEDIAN_FILE)["unit"])
    assert stored <= set(UNITS_RU)
    assert unit_label("KZT per month", "en") == "KZT per month"
    table = tables.indicators_table(metadata, "ru")
    assert not table.iloc[:, 1].str.contains("KZT").any()  # no English units in the Russian table
