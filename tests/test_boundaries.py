import itertools
import json
from typing import Any

import pandas as pd
import pytest
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

from pipeline import boundaries, config
from pipeline.regions import load_regions

# --- synthetic data -------------------------------------------------------------------------


def wiggly_edge(x: float, wiggle: float = 0.0005, points: int = 20) -> list[tuple[float, float]]:
    """A vertical border from (x, 0) to (x, 1) with tiny zig-zags that simplification removes."""
    return [(x + (wiggle if i % 2 else -wiggle), i / points) for i in range(1, points)]


def two_neighbours_raw() -> dict[str, Any]:
    border = wiggly_edge(1.0)
    left = Polygon([(0, 0), (1, 0), *border, (1, 1), (0, 1)])
    right = Polygon([(1, 0), (2, 0), (2, 1), (1, 1), *reversed(border)])
    return {
        "features": [
            {"properties": {"osm_id": 1}, "geometry": left.__geo_interface__},
            {"properties": {"osm_id": 2}, "geometry": right.__geo_interface__},
        ]
    }


def units(ids: list[str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "iso_code": [f"KZ-{i}" for i in ids],
            "name_en": [f"Region {i}" for i in ids],
            "name_ru": [f"Регион {i}" for i in ids],
            "kind": "region",
            "osm_relation_id": ids,
        }
    )


# --- build_geojson ---------------------------------------------------------------------------


def test_neighbours_keep_sharing_one_border_after_simplification() -> None:
    result = boundaries.build_geojson(two_neighbours_raw(), units(["1", "2"]), tolerance=0.01)
    left, right = (shape(f["geometry"]) for f in result["features"])
    assert left.intersection(right).area == 0  # no overlap
    assert left.union(right).area == pytest.approx(left.area + right.area, abs=1e-9)  # no gap
    original = Polygon(two_neighbours_raw()["features"][0]["geometry"]["coordinates"][0])
    # at least half of the vertices (mostly the zig-zags) are removed
    assert len(left.geoms[0].exterior.coords) <= len(original.exterior.coords) / 2


def test_output_format_ids_properties_and_attribution() -> None:
    result = boundaries.build_geojson(
        two_neighbours_raw(), units(["1", "2"]), retrieved_at="2026-12-02T00:00:00+00:00"
    )
    assert "OpenStreetMap" in result["attribution"] and "ODbL" in result["attribution"]
    assert result["retrieved_at"] == "2026-12-02T00:00:00+00:00"
    first = result["features"][0]
    assert first["id"] == "KZ-1" == first["properties"]["iso_code"]
    assert first["properties"]["name_ru"] == "Регион 1"
    assert first["geometry"]["type"] == "MultiPolygon"  # one geometry type for every feature


def test_exterior_rings_are_counter_clockwise_and_coordinates_rounded() -> None:
    raw = two_neighbours_raw()
    raw["features"][0]["geometry"] = Polygon(
        [(0.123456789, 0), (0.123456789, 1), (1, 1), (1, 0)]  # clockwise on purpose
    ).__geo_interface__
    result = boundaries.build_geojson(raw, units(["1", "2"]))
    polygon = shape(result["features"][0]["geometry"]).geoms[0]
    assert polygon.exterior.is_ccw
    xs = [x for x, _ in polygon.exterior.coords]
    assert 0.1235 in xs and all(round(x, 4) == x for x in xs)


def test_missing_or_unexpected_relation_is_an_error() -> None:
    with pytest.raises(boundaries.BoundaryError, match="missing"):
        boundaries.build_geojson(two_neighbours_raw(), units(["1", "2", "3"]))
    with pytest.raises(boundaries.BoundaryError, match="unexpected"):
        boundaries.build_geojson(two_neighbours_raw(), units(["1"]))


def test_simplification_that_changes_the_area_too_much_is_rejected() -> None:
    bump = Polygon([(0, 0), (1, 0), (1, 1), (0.5, 1.4), (0, 1)])
    raw = {"features": [{"properties": {"osm_id": 1}, "geometry": bump.__geo_interface__}]}
    with pytest.raises(boundaries.BoundaryError, match="total area"):
        boundaries.build_geojson(raw, units(["1"]), tolerance=0.5)


def test_invalid_geometry_is_rejected() -> None:
    bowtie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])
    raw = {"features": [{"properties": {"osm_id": 1}, "geometry": bowtie.__geo_interface__}]}
    with pytest.raises(boundaries.BoundaryError, match="invalid"):
        boundaries.build_geojson(raw, units(["1"]))


# --- fetching --------------------------------------------------------------------------------


class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict[str, Any] | None = None):
        self.status_code = status_code
        self._payload = payload or {"features": []}

    def json(self) -> dict[str, Any]:
        return self._payload


class FakeSession:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, Any], timeout: float) -> FakeResponse:
        self.calls.append({"url": url, "params": params})
        return self.response


def test_fetch_makes_a_single_lookup_request_with_all_relations() -> None:
    session = FakeSession(FakeResponse())
    boundaries.fetch_boundaries(session, ["10", "20"])  # type: ignore[arg-type]
    assert len(session.calls) == 1
    assert session.calls[0]["params"]["osm_ids"] == "R10,R20"
    assert session.calls[0]["url"] == boundaries.NOMINATIM_LOOKUP_URL


def test_fetch_error_status_raises() -> None:
    with pytest.raises(boundaries.BoundaryError, match="HTTP 429"):
        boundaries.fetch_boundaries(FakeSession(FakeResponse(429)), ["10"])  # type: ignore[arg-type]


# --- reference table and the committed result ----------------------------------------------


def test_every_current_unit_has_a_unique_osm_relation() -> None:
    current = boundaries.current_units(load_regions())
    assert len(current) == 20
    assert current["osm_relation_id"].is_unique
    assert set(current["kind"]) == {"region", "city"}


@pytest.fixture(scope="module")
def committed() -> dict[str, Any]:
    path = config.PROCESSED_DIR / boundaries.PROCESSED_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def test_committed_geojson_matches_the_region_table(committed: dict[str, Any]) -> None:
    expected = set(boundaries.current_units(load_regions())["iso_code"])
    assert {f["id"] for f in committed["features"]} == expected
    assert "OpenStreetMap" in committed["attribution"]
    size = (config.PROCESSED_DIR / boundaries.PROCESSED_FILE).stat().st_size
    assert size < 300_000  # stays small enough for fast map rendering


def test_committed_geometries_are_valid_with_negligible_gaps_and_overlaps(
    committed: dict[str, Any],
) -> None:
    geoms = {f["id"]: shape(f["geometry"]) for f in committed["features"]}
    assert all(g.is_valid for g in geoms.values())
    total = sum(g.area for g in geoms.values())
    overlap = sum(a.intersection(b).area for a, b in itertools.combinations(geoms.values(), 2))
    union = unary_union(list(geoms.values()))
    parts = union.geoms if hasattr(union, "geoms") else [union]
    gaps = sum(Polygon(hole).area for part in parts for hole in part.interiors)
    # The raw OSM data already has tiny slivers (about 0.0001% of the area); guard against more.
    assert (overlap + gaps) / total < 1e-5
