"""Canonical list of Kazakhstan regions and a robust region-name resolver.

Source files spell the same region many ways ("Abay"/"Abai", "Batys Kazakhstan"/"West
Kazakhstan") and some contain Cyrillic letters that look like Latin ones ("Аktobе" with
Cyrillic А and е). We therefore never join on raw names: every name is normalized, looked up
in an explicit alias table and mapped to an ISO 3166-2:KZ code.
"""

import re
import unicodedata
from functools import cache
from pathlib import Path

import pandas as pd

from pipeline import config

# Cyrillic letters that are visually identical (or near) to a Latin letter. Applied after
# casefolding, so only lowercase forms are needed.
_HOMOGLYPHS = str.maketrans(
    {
        "а": "a",
        "в": "b",
        "е": "e",
        "к": "k",
        "м": "m",
        "н": "h",
        "о": "o",
        "р": "p",
        "с": "c",
        "т": "t",
        "у": "y",
        "х": "x",
    }
)


class UnknownRegionError(ValueError):
    """Raised when a region name is not in the alias table (never guess a mapping)."""


def normalize_name(name: str) -> str:
    """Return a comparison key: no accents, homoglyphs folded to Latin, lowercase, single spaces.

    The key is only used for lookups, never shown to users. Russian names are folded the same
    way, which keeps lookups consistent (collisions are checked in the tests).
    """
    decomposed = unicodedata.normalize("NFKD", name)
    no_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    folded = no_marks.casefold().translate(_HOMOGLYPHS)
    return re.sub(r"[\W_]+", " ", folded).strip()


@cache
def load_regions(reference_dir: Path | None = None) -> pd.DataFrame:
    """Load the canonical region table (one row per region, city, country or legacy region)."""
    path = (reference_dir or config.REFERENCE_DIR) / "regions.csv"
    return pd.read_csv(path, dtype=str, keep_default_na=False)


@cache
def _alias_lookup(reference_dir: Path | None = None) -> dict[str, str]:
    path = (reference_dir or config.REFERENCE_DIR) / "region_aliases.csv"
    aliases = pd.read_csv(path, dtype=str, keep_default_na=False)
    lookup: dict[str, str] = {}
    for alias, iso_code in zip(aliases["alias"], aliases["iso_code"], strict=True):
        key = normalize_name(alias)
        if lookup.setdefault(key, iso_code) != iso_code:
            raise ValueError(f"Alias {alias!r} maps to two different regions")
    # Canonical RU/EN names are valid aliases too; explicit aliases above win on conflict.
    regions = load_regions(reference_dir)
    for iso_code, name_ru, name_en in zip(
        regions["iso_code"], regions["name_ru"], regions["name_en"], strict=True
    ):
        for name in (name_ru, name_en):
            lookup.setdefault(normalize_name(name), iso_code)
    return lookup


def resolve_region(name: str) -> str:
    """Map any known spelling of a region to its ISO 3166-2:KZ code (KZ for the country)."""
    try:
        return _alias_lookup()[normalize_name(name)]
    except KeyError:
        raise UnknownRegionError(f"Unknown region name: {name!r}") from None
