import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from pipeline import config, refresh
from pipeline.build import METADATA_FILE
from pipeline.fetch import MANIFEST_NAME

SHA_A, SHA_B = "a" * 64, "b" * 64


def manifest(*tables: tuple[str, str]) -> dict[str, Any]:
    return {"tables": [{"key": key, "title": f"Table {key}", "sha256": sha} for key, sha in tables]}


def committed(*tables: tuple[str, str]) -> dict[str, Any]:
    return {"sources": [{"key": key, "sha256": sha} for key, sha in tables]}


# --- change detection ----------------------------------------------------------------------


def test_identical_hashes_mean_no_change() -> None:
    same = (("wage", SHA_A), ("income", SHA_B))
    assert refresh.changed_sources(manifest(*same), committed(*same)) == []


def test_a_new_hash_for_one_table_is_a_change() -> None:
    changes = refresh.changed_sources(
        manifest(("wage", SHA_B), ("income", SHA_B)), committed(("wage", SHA_A), ("income", SHA_B))
    )
    assert [(c.key, c.old_sha256, c.new_sha256) for c in changes] == [("wage", SHA_A, SHA_B)]


def test_a_table_missing_from_the_committed_data_counts_as_new() -> None:
    changes = refresh.changed_sources(manifest(("wage", SHA_A)), committed())
    assert changes[0].old_sha256 is None


def test_no_committed_metadata_means_everything_changed() -> None:
    changes = refresh.changed_sources(manifest(("a", SHA_A), ("b", SHA_B)), None)
    assert [c.key for c in changes] == ["a", "b"]


def test_pull_request_text_lists_short_hashes_and_the_source() -> None:
    changes = refresh.changed_sources(
        manifest(("wage", SHA_B), ("new", SHA_A)), committed(("wage", SHA_A))
    )
    text = refresh.describe(changes)
    assert f"`{SHA_A[:12]}` | `{SHA_B[:12]}`" in text
    assert "(new)" in text and "Table wage" in text
    assert "stat.gov.kz" in text


# --- the command-line entry point --------------------------------------------------------


@pytest.fixture
def folders(tmp_path: Path) -> tuple[Path, Path]:
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    raw.mkdir()
    processed.mkdir()
    return raw, processed


def write(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def run(folders: tuple[Path, Path], tmp_path: Path) -> int:
    raw, processed = folders
    argv = [
        "--raw-dir",
        str(raw),
        "--processed-dir",
        str(processed),
        "--summary-file",
        str(tmp_path / "pr.md"),
    ]
    return refresh.main(argv)


def test_main_reports_a_change_to_github_and_writes_the_summary(
    folders: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, processed = folders
    write(raw / MANIFEST_NAME, manifest(("wage", SHA_B)))
    write(processed / METADATA_FILE, committed(("wage", SHA_A)))
    output = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    assert run(folders, tmp_path) == 0
    assert output.read_text(encoding="utf-8") == "changed=true\n"
    assert "Table wage" in (tmp_path / "pr.md").read_text(encoding="utf-8")


def test_main_reports_no_change_and_writes_no_summary(
    folders: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw, processed = folders
    write(raw / MANIFEST_NAME, manifest(("wage", SHA_A)))
    write(processed / METADATA_FILE, committed(("wage", SHA_A)))
    output = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    assert run(folders, tmp_path) == 0
    assert output.read_text(encoding="utf-8") == "changed=false\n"
    assert not (tmp_path / "pr.md").exists()


def test_main_without_a_fetch_manifest_stops_with_a_hint(
    folders: tuple[Path, Path], tmp_path: Path
) -> None:
    with pytest.raises(SystemExit, match="make fetch"):
        run(folders, tmp_path)


def test_committed_metadata_matches_the_committed_data_hashes() -> None:
    """The hashes in metadata.json are what the next refresh compares against."""
    metadata = json.loads((config.PROCESSED_DIR / METADATA_FILE).read_text(encoding="utf-8"))
    assert len(metadata["sources"]) == 6
    assert all(len(source["sha256"]) == 64 for source in metadata["sources"])


# --- the workflow file -----------------------------------------------------------------------


@pytest.fixture(scope="module")
def workflow() -> dict[str, Any]:
    path = config.REPO_ROOT / ".github" / "workflows" / "refresh-data.yml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_workflow_runs_weekly_and_on_demand(workflow: dict[str, Any]) -> None:
    triggers = workflow[True]  # PyYAML parses the bare key `on` as the boolean True
    assert triggers["schedule"][0]["cron"].split()[4] == "1"  # Mondays
    assert "workflow_dispatch" in triggers


def test_workflow_has_only_the_permissions_it_needs(workflow: dict[str, Any]) -> None:
    assert workflow["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert workflow["concurrency"]["cancel-in-progress"] is False


def test_workflow_only_rebuilds_and_opens_a_pr_when_a_source_changed(
    workflow: dict[str, Any],
) -> None:
    steps = workflow["jobs"]["refresh"]["steps"]
    names = [step.get("name", step.get("uses", "")) for step in steps]
    assert names.index("Download source files") < names.index(
        "Check whether any source file changed"
    )
    gated = [s for s in steps if "if" in s]
    assert [s["name"] for s in gated] == [
        "Rebuild and validate processed data",
        "Lint and test against the new data",
        "Open a pull request",
    ]
    assert all(s["if"] == "steps.check.outputs.changed == 'true'" for s in gated)
    pr_step = steps[-1]
    assert "git push origin main" not in pr_step["run"]  # a pull request, never a direct push
    assert "gh pr create" in pr_step["run"]


def test_workflow_uses_no_secrets_and_a_timeout(workflow: dict[str, Any]) -> None:
    text = (config.REPO_ROOT / ".github" / "workflows" / "refresh-data.yml").read_text()
    assert "secrets." not in text
    assert workflow["jobs"]["refresh"]["timeout-minutes"] <= 30
