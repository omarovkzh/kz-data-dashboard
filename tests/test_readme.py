"""Guards so the README cannot silently drift away from the repository."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def makefile_targets() -> set[str]:
    text = (ROOT / "Makefile").read_text(encoding="utf-8")
    return set(re.findall(r"^([a-z][a-z-]*):", text, flags=re.MULTILINE))


def local_links() -> list[str]:
    """Targets of markdown links and images that point inside the repository."""
    found = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)\)", README)
    return [link.split("#")[0] for link in found if not link.startswith(("http", "#")) and link]


def test_every_local_link_and_image_exists() -> None:
    assert local_links(), "the README should link to docs and screenshots"
    missing = [link for link in local_links() if not (ROOT / link).exists()]
    assert missing == []


def test_screenshots_are_small_enough_to_keep_the_repository_light() -> None:
    images = [link for link in local_links() if link.startswith("docs/screenshots/")]
    assert len(images) >= 6
    for image in images:
        assert (ROOT / image).stat().st_size < 150_000, image


def test_every_screenshot_in_the_folder_is_used() -> None:
    used = {Path(link).name for link in local_links()}
    on_disk = {p.name for p in (ROOT / "docs" / "screenshots").glob("*.jpg")}
    assert on_disk <= used, on_disk - used


def test_every_make_command_in_the_readme_exists_in_the_makefile() -> None:
    mentioned = set(re.findall(r"`make ([a-z][a-z-]*)`|^make ([a-z][a-z-]*)", README, re.MULTILINE))
    names = {name for pair in mentioned for name in pair if name}
    assert {"install", "run", "test", "refresh", "boundaries"} <= names
    assert names <= makefile_targets(), names - makefile_targets()


def test_the_three_command_quick_start_is_present() -> None:
    block = re.search(r"```bash\n(git clone .*?)```", README, re.DOTALL)
    assert block is not None
    lines = [line for line in block.group(1).splitlines() if line.strip()]
    assert len(lines) == 3
    assert lines[0].startswith("git clone https://github.com/omarovkzh/kz-data-dashboard")
    assert lines[1:] == ["make install", "make run"]


@pytest.mark.parametrize(
    "heading",
    [
        "Why this project",
        "Screenshots",
        "Data sources and licenses",
        "How it works",
        "Quick start",
        "Refreshing the data",
        "Limitations",
        "Ideas for the future",
        "Deployment",
        "License and attribution",
    ],
)
def test_required_sections_are_present(heading: str) -> None:
    assert re.search(rf"^##+ {re.escape(heading)}", README, re.MULTILINE), heading


def test_live_demo_line_exists_and_is_easy_to_update() -> None:
    assert re.search(r"^\*\*Live demo:\*\* ", README, re.MULTILINE)


def test_sources_licenses_and_the_taldau_exclusion_are_stated() -> None:
    for needle in ("stat.gov.kz/en/description", "ODbL", "openstreetmap.org/copyright", "Taldau"):
        assert needle in README, needle
    assert "robots.txt" in README


def test_the_ci_badge_points_at_the_real_workflow() -> None:
    workflow = ROOT / ".github" / "workflows" / "ci.yml"
    assert workflow.is_file()
    assert "omarovkzh/kz-data-dashboard/actions/workflows/ci.yml/badge.svg" in README


def test_the_license_file_exists_and_matches_the_badge() -> None:
    assert "license-MIT" in README
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License")
    assert "NOT covered" in text  # the data keeps its publishers' terms


def test_quoted_figures_match_the_committed_data() -> None:
    """The 'what the data shows' numbers come from data/processed; keep them in sync."""
    import pandas as pd

    data = pd.read_parquet(ROOT / "data" / "processed" / "indicators.parquet")
    year = data[(data["period_type"] == "year") & (data["period"].dt.year == 2025)]
    wage = year[year["indicator"] == "wage_nominal"].set_index("region_code")["value"]
    assert f"{wage['KZ']:,.0f} ₸" in README
    units = wage.drop(["KZ", "KZ-YUZ"], errors="ignore").dropna()
    assert f"{units.max():,.0f} ₸" in README and f"{units.min():,.0f} ₸" in README
    real = year[year["indicator"] == "real_wage_index_yoy"].set_index("region_code")["value"]
    assert f"{real['KZ']:.1f}%" in README
