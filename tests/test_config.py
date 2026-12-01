from pipeline import config


def test_data_paths_live_under_data_dir() -> None:
    assert config.RAW_DIR.parent == config.DATA_DIR
    assert config.PROCESSED_DIR.parent == config.DATA_DIR
    assert config.REFERENCE_DIR.parent == config.DATA_DIR


def test_repo_root_contains_pyproject() -> None:
    assert (config.REPO_ROOT / "pyproject.toml").is_file()
