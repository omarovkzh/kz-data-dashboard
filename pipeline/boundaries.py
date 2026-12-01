"""Region boundaries for the choropleth map, from OpenStreetMap.

Run with `python -m pipeline.boundaries` (or `make boundaries`). This is separate from the
data refresh because borders change very rarely; the result is committed.

Source: OpenStreetMap contributors, Open Database License (ODbL) 1.0
https://www.openstreetmap.org/copyright. We fetch the 20 current units (17 regions and
3 cities of republican significance) by their OSM relation id (stored in regions.csv) with
one Nominatim lookup request, simplify them *together* (so neighbours keep sharing the same
border) and write a small GeoJSON. Under the ODbL the derived GeoJSON stays under the ODbL
and must keep the attribution below.
"""

import json
import logging
from datetime import UTC, datetime
from typing import Any

import pandas as pd
import requests
import shapely
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient

from pipeline import config
from pipeline.fetch import USER_AGENT
from pipeline.regions import load_regions

logger = logging.getLogger(__name__)

NOMINATIM_LOOKUP_URL = "https://nominatim.openstreetmap.org/lookup"
RAW_FILE = "osm_boundaries.json"
PROCESSED_FILE = "regions.geojson"
ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)"
# Nominatim pre-simplifies each polygon on its own (in degrees, about 200 m here) ...
SERVER_THRESHOLD = 0.002
# ... and we simplify the whole coverage together, about 1 km: enough for a national map.
SIMPLIFY_TOLERANCE = 0.01
COORDINATE_DECIMALS = 4  # about 10 m


class BoundaryError(RuntimeError):
    """Raised when the downloaded boundaries do not match our region table."""


def current_units(regions: pd.DataFrame) -> pd.DataFrame:
    """The regions and cities that have an OSM relation id (i.e. exist today)."""
    units = regions[regions["osm_relation_id"] != ""]
    return units.reset_index(drop=True)


def fetch_boundaries(session: requests.Session, relation_ids: list[str]) -> dict[str, Any]:
    """Download all boundaries in a single Nominatim lookup request (GeoJSON)."""
    response = session.get(
        NOMINATIM_LOOKUP_URL,
        params={
            "osm_ids": ",".join(f"R{rid}" for rid in relation_ids),
            "format": "geojson",
            "polygon_geojson": 1,
            "polygon_threshold": SERVER_THRESHOLD,
        },
        timeout=240,
    )
    if response.status_code != 200:
        raise BoundaryError(f"Nominatim returned HTTP {response.status_code}")
    return response.json()


def _round_coordinates(value: Any, decimals: int) -> Any:
    if isinstance(value, float | int):
        return round(value, decimals)
    return [_round_coordinates(item, decimals) for item in value]


def build_geojson(
    raw: dict[str, Any],
    units: pd.DataFrame,
    *,
    tolerance: float = SIMPLIFY_TOLERANCE,
    retrieved_at: str | None = None,
) -> dict[str, Any]:
    """Match features to regions, simplify them as one coverage and return the final GeoJSON."""
    by_relation = {str(f["properties"]["osm_id"]): f for f in raw["features"]}
    expected = set(units["osm_relation_id"])
    if set(by_relation) != expected:
        raise BoundaryError(
            f"Relation ids differ: missing {sorted(expected - set(by_relation))}, "
            f"unexpected {sorted(set(by_relation) - expected)}"
        )

    geometries = [shape(by_relation[rid]["geometry"]) for rid in units["osm_relation_id"]]
    if not all(g.is_valid for g in geometries):
        raise BoundaryError("Downloaded geometry is invalid")
    original_area = sum(g.area for g in geometries)
    # coverage_simplify keeps shared borders identical on both sides (no gaps or overlaps).
    simplified = shapely.coverage_simplify(geometries, tolerance)
    area_change = abs(sum(g.area for g in simplified) - original_area) / original_area
    if area_change > 0.01:
        raise BoundaryError(f"Simplification changed the total area by {area_change:.1%}")

    features = []
    for row, geometry in zip(units.itertuples(), simplified, strict=True):
        # RFC 7946: exterior rings counter-clockwise, holes clockwise.
        polygons = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
        oriented = shapely.MultiPolygon([orient(p, sign=1.0) for p in polygons])
        geo = mapping(oriented)
        geo["coordinates"] = _round_coordinates(geo["coordinates"], COORDINATE_DECIMALS)
        features.append(
            {
                "type": "Feature",
                "id": row.iso_code,
                "properties": {
                    "iso_code": row.iso_code,
                    "name_en": row.name_en,
                    "name_ru": row.name_ru,
                    "kind": row.kind,
                },
                "geometry": geo,
            }
        )
    return {
        "type": "FeatureCollection",
        "attribution": ATTRIBUTION,
        "retrieved_at": retrieved_at,
        "features": features,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    units = current_units(load_regions())
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    raw = fetch_boundaries(session, list(units["osm_relation_id"]))

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    (config.RAW_DIR / RAW_FILE).write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")

    retrieved = datetime.now(UTC).isoformat(timespec="seconds")
    geojson = build_geojson(raw, units, retrieved_at=retrieved)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    path = config.PROCESSED_DIR / PROCESSED_FILE
    path.write_text(
        json.dumps(geojson, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    logger.info(
        "Saved %d features (%d KB) to %s",
        len(geojson["features"]),
        path.stat().st_size // 1024,
        path,
    )


if __name__ == "__main__":
    main()
