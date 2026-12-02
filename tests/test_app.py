"""End-to-end smoke tests: run the real app headlessly on the committed processed data."""

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import config

APP = str(config.REPO_ROOT / "dashboard" / "app.py")
REAL_WAGE_RU = "Индекс реальной зарплаты (к тому же периоду прошлого года)"


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=60).run()


def test_app_starts_in_russian_with_four_kpi_cards(app: AppTest) -> None:
    assert not app.exception
    assert app.title[0].value == "Зарплаты по регионам Казахстана"
    assert len(app.metric) == 4
    assert app.metric[0].label == "Республика Казахстан"
    assert app.metric[0].value.endswith("₸")


def test_language_toggle_switches_the_interface_to_english(app: AppTest) -> None:
    app.radio(key="lang").set_value("en").run()
    assert not app.exception
    assert app.title[0].value == "Wages by Region of Kazakhstan"
    assert app.metric[0].label == "Republic of Kazakhstan"


def test_language_toggle_relabels_widgets_and_keeps_the_selection(app: AppTest) -> None:
    box = app.selectbox(key="indicator_ru")
    box.select_index(box.options.index(REAL_WAGE_RU)).run()
    app.multiselect(key="regions_ru").set_value(["KZ-47"]).run()

    app.radio(key="lang").set_value("en").run()

    assert not app.exception
    indicator = app.selectbox(key="indicator_en")
    assert indicator.value == "real_wage_index_yoy"  # the choice survived the switch
    assert "Real wage index (vs same period of previous year)" in indicator.options  # relabelled
    assert app.multiselect(key="regions_en").value == ["KZ-47"]  # choice survived the switch


def test_every_indicator_renders(app: AppTest) -> None:
    for index in range(len(app.selectbox(key="indicator_ru").options)):
        app.selectbox(key="indicator_ru").select_index(index).run()
        assert not app.exception, index
        assert len(app.metric) >= 1


def test_real_wage_index_shows_percent_values(app: AppTest) -> None:
    box = app.selectbox(key="indicator_ru")
    box.select_index(box.options.index(REAL_WAGE_RU)).run()
    assert not app.exception
    assert app.metric[0].value.endswith("%")


def test_empty_region_selection_still_renders(app: AppTest) -> None:
    app.multiselect(key="regions_ru").set_value([]).run()
    assert not app.exception
    assert len(app.metric) == 4


# --- region profile page -----------------------------------------------------------------


def profile_script() -> None:
    import streamlit as st

    from dashboard.views import profile

    st.session_state["lang"] = "ru"
    profile.render()


@pytest.fixture
def profile_app() -> AppTest:
    return AppTest.from_function(profile_script, default_timeout=60).run()


def test_profile_page_shows_four_cards_for_the_default_region(profile_app: AppTest) -> None:
    assert not profile_app.exception
    assert profile_app.title[0].value == "Астана"
    assert [m.label for m in profile_app.metric] == [
        "Средняя зарплата",
        "Индекс реальной зарплаты",
        "Зарплата в прожиточных минимумах",
        "Место по средней зарплате",
    ]
    assert profile_app.metric[3].value.endswith("из 20")
    assert profile_app.metric[2].value.endswith("×")


def test_profile_page_handles_every_region_including_the_country(profile_app: AppTest) -> None:
    box = profile_app.selectbox(key="profile_region_ru")
    for index in range(len(box.options)):
        profile_app.selectbox(key="profile_region_ru").select_index(index).run()
        assert not profile_app.exception, index
    profile_app.selectbox(key="profile_region_ru").select_index(0).run()  # the country
    assert profile_app.title[0].value == "Республика Казахстан"
    assert profile_app.metric[3].value == "—"  # a country has no rank


def test_overview_offers_the_derived_ratio_indicator(app: AppTest) -> None:
    box = app.selectbox(key="indicator_ru")
    box.select_index(len(box.options) - 1).run()
    assert not app.exception
    assert app.metric[0].value.endswith("×")


# --- methodology page and downloads --------------------------------------------------------


def methodology_script(lang: str) -> None:
    import streamlit as st

    from dashboard.views import methodology

    st.session_state["lang"] = lang
    methodology.render()


def run_methodology(lang: str) -> AppTest:
    script = AppTest.from_function(methodology_script, args=(lang,), default_timeout=60)
    return script.run()


@pytest.mark.parametrize(
    ("lang", "title"), [("ru", "Данные и методология"), ("en", "Data & Methodology")]
)
def test_methodology_page_renders_in_both_languages(lang: str, title: str) -> None:
    page = run_methodology(lang)
    assert not page.exception
    assert page.title[0].value == title
    assert any("stat.gov.kz" in md.value for md in page.markdown)  # the sources table
    assert len(page.dataframe) == 2  # downloaded files + indicators
    assert page.caption[0].value.startswith(("Данные собраны", "Data built"))


def test_overview_offers_a_csv_download_of_the_filtered_data(app: AppTest) -> None:
    assert len(app.get("download_button")) == 1
    app.multiselect(key="regions_ru").set_value([]).run()
    assert not app.exception
    assert len(app.get("download_button")) == 1


def test_changing_filters_after_a_language_switch_still_works(app: AppTest) -> None:
    """Regression: format functions must not depend on session state when tests call them."""
    app.radio(key="lang").set_value("en").run()
    for index in range(len(app.selectbox(key="indicator_en").options)):
        app.selectbox(key="indicator_en").select_index(index).run()
        assert not app.exception, index
    assert app.title[0].value == "Wages by Region of Kazakhstan"
    app.radio(key="lang").set_value("ru").run()  # and back again
    assert not app.exception
    assert app.title[0].value == "Зарплаты по регионам Казахстана"
