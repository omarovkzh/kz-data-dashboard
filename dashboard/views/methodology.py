"""Data & Methodology page: sources, update dates, cleaning steps and known limitations."""

import streamlit as st

from dashboard import config, data
from dashboard.export import build_csv
from dashboard.i18n import t
from dashboard.tables import (
    build_date,
    indicators_table,
    source_titles,
    sources_table,
    split_content,
)


def render() -> None:
    lang = st.session_state["lang"]
    metadata = data.load_metadata()

    st.title(t("nav_methodology"))
    st.caption(t("meth_updated", date=build_date(metadata)))

    # Static prose lives in markdown files (one per language); the tables are drawn where the
    # files contain a marker, so the text and the live numbers stay in the right order.
    text = (config.CONTENT_DIR / f"methodology_{lang}.md").read_text(encoding="utf-8")
    for kind, part in split_content(text):
        if kind == "markdown":
            st.markdown(part)
        elif kind == "files-table":
            st.subheader(t("meth_files_header"))
            st.dataframe(
                sources_table(metadata, lang),
                hide_index=True,
                width="stretch",
                column_config={
                    t("col_link"): st.column_config.LinkColumn(display_text="stat.gov.kz")
                },
            )
        else:
            st.subheader(t("meth_indicators_header"))
            st.dataframe(indicators_table(metadata, lang), hide_index=True, width="stretch")

    st.subheader(t("meth_warnings_header"))
    warnings = [w for group in metadata["warnings"].values() for w in group]
    if warnings:
        st.caption(t("meth_warnings_intro"))
        with st.expander(t("meth_show_warnings", n=len(warnings))):
            st.markdown("\n".join(f"- {warning}" for warning in warnings))
    else:
        st.caption(t("meth_no_warnings"))

    st.subheader(t("meth_download_header"))
    indicators = data.load_indicators()
    st.download_button(
        t("download_all"),
        data=build_csv(indicators, data.load_regions(), source_titles(metadata)),
        file_name="kz_wages_all_indicators.csv",
        mime="text/csv",
        help=t("download_help"),
    )
    st.markdown(f"[{t('meth_code')}]({config.REPO_URL})")
