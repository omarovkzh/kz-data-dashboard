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
