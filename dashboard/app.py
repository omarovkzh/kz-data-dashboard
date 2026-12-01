"""Streamlit entry point.

Every click reruns this script, so it draws what all pages share (language switch and
filters) and then runs the page picked in the navigation menu.
"""

import sys
from pathlib import Path

# Make `import dashboard...` work however the app is launched (locally or on Streamlit Cloud).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from dashboard import data
from dashboard.components.sidebar import filter_sidebar, language_selector
from dashboard.i18n import t
from dashboard.state import set_filters
from dashboard.views import methodology, overview


def main() -> None:
    st.set_page_config(page_title="KZ Wages", page_icon="📊", layout="wide")
    lang = language_selector()
    data.require_processed_data()
    set_filters(filter_sidebar(data.load_indicators(), lang))

    pages = [
        st.Page(
            overview.render, title=t("nav_overview"), icon="📊", url_path="overview", default=True
        ),
        st.Page(methodology.render, title=t("nav_methodology"), icon="📚", url_path="methodology"),
    ]
    st.navigation(pages).run()


main()
