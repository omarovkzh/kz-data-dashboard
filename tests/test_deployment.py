"""Guards for the files Streamlit Community Cloud uses (see docs/deployment.md)."""

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement

from dashboard import config

ROOT = config.REPO_ROOT
# Packages the app needs at runtime without importing them by name.
IMPLICIT_RUNTIME = {"pyarrow"}  # parquet engine behind pandas.read_parquet


def read_requirements() -> dict[str, Requirement]:
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    requirements = [re.sub(r"\s+#.*$", "", line).strip() for line in lines]
    parsed = [Requirement(line) for line in requirements if line and not line.startswith("#")]
    return {requirement.name.lower(): requirement for requirement in parsed}


def pyproject_dependencies() -> dict[str, Requirement]:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    parsed = [Requirement(line) for line in data["project"]["dependencies"]]
    return {requirement.name.lower(): requirement for requirement in parsed}


def dashboard_imports() -> dict[str, set[str]]:
    """Top-level module names imported by each file of the dashboard package."""
    found: dict[str, set[str]] = {}
    for path in (ROOT / "dashboard").rglob("*.py"):
        names: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.add(node.module.split(".")[0])
        found[str(path.relative_to(ROOT))] = names
    return found


def test_requirements_are_exactly_pinned() -> None:
    for name, requirement in read_requirements().items():
        specifiers = list(requirement.specifier)
        assert len(specifiers) == 1 and specifiers[0].operator == "==", name


def test_pins_satisfy_the_ranges_in_pyproject() -> None:
    allowed = pyproject_dependencies()
    for name, requirement in read_requirements().items():
        assert name in allowed, f"{name} is pinned in requirements.txt but not in pyproject.toml"
        version = next(iter(requirement.specifier)).version
        assert allowed[name].specifier.contains(version), (name, version)


def test_requirements_match_what_the_dashboard_really_imports() -> None:
    third_party: set[str] = set()
    for names in dashboard_imports().values():
        third_party |= {n for n in names if n not in sys.stdlib_module_names and n != "dashboard"}
    assert set(read_requirements()) == third_party | IMPLICIT_RUNTIME


def test_the_dashboard_never_imports_the_pipeline() -> None:
    """Architecture rule from CLAUDE.md; also what keeps the deployed app small."""
    offenders = [f for f, names in dashboard_imports().items() if "pipeline" in names]
    assert offenders == []


def test_pipeline_only_packages_are_not_installed_on_the_server() -> None:
    server = set(read_requirements())
    assert not server & {"requests", "openpyxl", "xlrd", "shapely", "pytest", "ruff"}


def test_entry_point_and_data_the_app_needs_are_committed() -> None:
    assert (ROOT / "dashboard" / "app.py").is_file()
    for path in (
        config.INDICATORS_FILE,
        config.MEDIAN_FILE,
        config.METADATA_FILE,
        config.GEOJSON_FILE,
        config.REGIONS_FILE,
    ):
        assert path.is_file(), path
    processed_bytes = sum(p.stat().st_size for p in config.PROCESSED_DIR.glob("*") if p.is_file())
    assert processed_bytes < 2_000_000  # tiny next to Cloud's memory limits


def test_streamlit_config_is_valid_and_hides_developer_menus() -> None:
    settings = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert settings["client"]["toolbarMode"] == "viewer"
    assert settings["client"]["showErrorDetails"] in {"type", "none"}  # never full stack traces
    assert settings["browser"]["gatherUsageStats"] is False
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", settings["theme"]["primaryColor"])


def test_deployment_guide_names_the_entry_point_and_python_version() -> None:
    text = Path(ROOT / "docs" / "deployment.md").read_text(encoding="utf-8")
    assert "dashboard/app.py" in text and "3.12" in text
    assert "requirements.txt" in text and "share.streamlit.io" in text


def test_the_workflow_and_the_ci_use_the_python_version_the_guide_recommends() -> None:
    for name in ("ci.yml", "refresh-data.yml"):
        workflow = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        assert 'python-version: "3.12"' in workflow, name


@pytest.mark.parametrize("name", ["pandas", "plotly", "streamlit"])
def test_every_directly_imported_package_is_pinned(name: str) -> None:
    assert name in read_requirements()
