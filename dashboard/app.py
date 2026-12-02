"""Streamlit entry point.

Every click reruns this script, so it draws what all pages share (language switch) and then
runs the page picked in the navigation menu. The indicator/region filters belong to the
Overview page only; the profile page has its own region selector.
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
from dashboard.views import methodology, overview, profile


def main() -> None:
    st.set_page_config(page_title="KZ Wages", page_icon="📊", layout="wide")
    lang = language_selector()
    data.require_processed_data()

    overview_page = st.Page(
        overview.render, title=t("nav_overview"), icon="📊", url_path="overview", default=True
    )
    pages = [
        overview_page,
        st.Page(profile.render, title=t("nav_profile"), icon="📍", url_path="region"),
        st.Page(methodology.render, title=t("nav_methodology"), icon="📚", url_path="methodology"),
    ]
    page = st.navigation(pages)
    # (The default page's `url_path` is empty, so compare the page object itself.)
    if page is overview_page:
        set_filters(filter_sidebar(data.load_indicators(), lang))
    page.run()


main()
