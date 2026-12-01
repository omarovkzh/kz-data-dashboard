import pandas as pd
import pytest

from pipeline.regions import (
    UnknownRegionError,
    _alias_lookup,
    load_regions,
    normalize_name,
    resolve_region,
)

# Region labels exactly as they appear in the BNS wage table. Escapes are used on purpose:
# А is CYRILLIC А, е is CYRILLIC е, etc. They look like Latin letters in the source.
BNS_WAGE_TABLE_NAMES = {
    "Republic of Kazakhstan": "KZ",
    "Abay": "KZ-10",
    "Akmola": "KZ-11",
    "Аktobе": "KZ-15",
    "Аlmaty": "KZ-19",
    "Аtyrau oblysy": "KZ-23",
    "Batys Kazakhstan": "KZ-27",
    "Zhambyl": "KZ-31",
    "Zhetisu ": "KZ-33",  # trailing space in the source file
    "Кaragandy": "KZ-35",
    "Коstanay": "KZ-39",
    "Кyzylorda": "KZ-43",
    "Мangystau": "KZ-47",
    "Ontustik Kazakhstan": "KZ-YUZ",
    "Pavlodar": "KZ-55",
    "Soltustik Кazakhstan": "KZ-59",
    "Turkistan": "KZ-61",
    "Ulytau": "KZ-62",
    "Shygys Kazakhstan": "KZ-63",
    "Astana city": "KZ-71",
    "Almaty city": "KZ-75",
    "Shymkent city": "KZ-79",
}


@pytest.mark.parametrize(("raw", "expected"), BNS_WAGE_TABLE_NAMES.items())
def test_resolves_every_name_from_the_wage_table(raw: str, expected: str) -> None:
    assert resolve_region(raw) == expected


def test_cyrillic_lookalikes_match_latin_spelling() -> None:
    assert resolve_region("Аktobе") == resolve_region("Aktobe") == "KZ-15"


@pytest.mark.parametrize("variant", ["Abay", "Abai", "ABAY", "  abay  ", "Абайская область"])
def test_spelling_variants_resolve_to_one_region(variant: str) -> None:
    assert resolve_region(variant) == "KZ-10"


def test_diacritics_are_ignored() -> None:
    assert resolve_region("Aqtöbe") == "KZ-15"  # spelling used by OpenStreetMap


def test_almaty_region_and_almaty_city_are_different() -> None:
    assert resolve_region("Almaty") == "KZ-19"
    assert resolve_region("Almaty city") == "KZ-75"


def test_unknown_name_raises_instead_of_guessing() -> None:
    with pytest.raises(UnknownRegionError):
        resolve_region("Atlantis")


def test_normalize_name_collapses_punctuation_and_case() -> None:
    assert normalize_name("  West-Kazakhstan,  Region ") == "west kazakhstan region"


def test_region_table_has_expected_shape() -> None:
    regions = load_regions()
    assert regions["iso_code"].is_unique
    assert regions["kato_code"].is_unique
    counts = regions["kind"].value_counts().to_dict()
    # 17 regions + 3 cities of republican significance = 20 current units (Astana, Almaty,
    # Shymkent are the cities); plus the country row and one legacy region.
    assert counts == {"region": 17, "city": 3, "country": 1, "legacy": 1}
    assert not regions[["name_ru", "name_en"]].isna().any().any()


def test_aliases_only_point_to_known_regions() -> None:
    known = set(load_regions()["iso_code"])
    assert set(_alias_lookup().values()) <= known


def test_every_region_is_reachable_by_its_canonical_names() -> None:
    regions: pd.DataFrame = load_regions()
    for row in regions.itertuples():
        assert resolve_region(row.name_ru) == row.iso_code
        assert resolve_region(row.name_en) == row.iso_code
