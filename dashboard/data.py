"""Cached loaders for the processed data (Streamlit reruns the script on every click)."""

import json
from typing import Any

import pandas as pd
import streamlit as st

from dashboard import config
from dashboard.i18n import t


def require_processed_data() -> None:
    """Stop the app with a helpful message if the pipeline has not been run."""
    if not config.INDICATORS_FILE.exists():
        st.error(t("missing_data_error"))
        st.stop()


@st.cache_data
def load_indicators() -> pd.DataFrame:
    return pd.read_parquet(config.INDICATORS_FILE)


@st.cache_data
def load_median() -> pd.DataFrame:
    return pd.read_parquet(config.MEDIAN_FILE)


@st.cache_data
def load_regions() -> pd.DataFrame:
    return pd.read_csv(config.REGIONS_FILE, dtype=str, keep_default_na=False)


@st.cache_data
def load_geojson() -> dict[str, Any]:
    return json.loads(config.GEOJSON_FILE.read_text(encoding="utf-8"))


@st.cache_data
def load_metadata() -> dict[str, Any]:
    return json.loads(config.METADATA_FILE.read_text(encoding="utf-8"))


def region_names(lang: str) -> dict[str, str]:
    """Map ISO code -> display name in the chosen language."""
    regions = load_regions()
    column = "name_ru" if lang == "ru" else "name_en"
    return dict(zip(regions["iso_code"], regions[column], strict=True))
