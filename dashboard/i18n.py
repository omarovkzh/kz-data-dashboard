"""UI texts in Russian (default) and English.

`translate` is a pure function (easy to test); `t` reads the language chosen in the sidebar.
Every key must exist in both languages: a test enforces it.
"""

DEFAULT_LANG = "ru"
LANGUAGES = ("ru", "en")

STRINGS: dict[str, dict[str, str]] = {
    "ru": {
        "app_title": "Зарплаты по регионам Казахстана",
        "nav_overview": "Обзор",
        "nav_methodology": "Данные и методология",
        "sidebar_language": "Язык / Language",
        "filters_header": "Фильтры",
        "filter_indicator": "Показатель",
        "filter_period_type": "Периодичность",
        "filter_years": "Период (годы)",
        "filter_regions": "Регионы",
        "filter_regions_help": "Республика в целом показывается всегда.",
        "period_year": "Год",
        "period_quarter": "Квартал",
        "period_month": "Месяц",
        "ind_wage_nominal": "Средняя номинальная зарплата",
        "ind_real_wage_index_yoy": "Индекс реальной зарплаты (к тому же периоду прошлого года)",
        "ind_income_per_capita": "Среднедушевые номинальные денежные доходы",
        "ind_subsistence_minimum": "Прожиточный минимум",
        "ind_consumption_spending": "Доходы домохозяйств, используемые на потребление (на душу)",
        "unit_kzt_month": "₸ в месяц",
        "unit_pct": "%",
        "unit_pp": "п.п.",
        "kpi_national": "Республика Казахстан",
        "kpi_highest": "Максимум: {region}",
        "kpi_lowest": "Минимум: {region}",
        "kpi_median": "Медиана по регионам",
        "kpi_period": "за {period}",
        "kpi_vs_previous": "к предыдущему периоду",
        "kpi_no_data": "нет данных",
        "preview_header": "Данные по выбранным фильтрам",
        "col_region": "Регион",
        "col_period": "Период",
        "col_value": "Значение",
        "col_status": "Статус",
        "no_data_message": "Нет данных для выбранных фильтров.",
        "missing_data_error": "Данные не найдены. Выполните `make fetch` и `make process`.",
        "source_caption": "Источник: Бюро национальной статистики РК (stat.gov.kz).",
        "quarter_label": "{q} кв. {year}",
        "chart_trend_title": "Динамика: {indicator}",
        "chart_bar_title": "Сравнение регионов, {period}",
        "chart_map_title": "Карта регионов, {period}",
        "chart_bar_national": "Пунктир: {region}, {value}",
        "chart_boundary_caption": (
            "Пунктир: годы создания новых регионов (2018, 2022). Ряды регионов до и после "
            "этих лет несопоставимы; пропуски не соединяются линией."
        ),
        "chart_map_credit": "Границы: © участники OpenStreetMap, ODbL 1.0.",
        "table_expander": "Таблица данных",
    },
    "en": {
        "app_title": "Wages by Region of Kazakhstan",
        "nav_overview": "Overview",
        "nav_methodology": "Data & Methodology",
        "sidebar_language": "Язык / Language",
        "filters_header": "Filters",
        "filter_indicator": "Indicator",
        "filter_period_type": "Frequency",
        "filter_years": "Period (years)",
        "filter_regions": "Regions",
        "filter_regions_help": "The country total is always shown.",
        "period_year": "Year",
        "period_quarter": "Quarter",
        "period_month": "Month",
        "ind_wage_nominal": "Average nominal wage",
        "ind_real_wage_index_yoy": "Real wage index (vs same period of previous year)",
        "ind_income_per_capita": "Average per capita nominal monetary income",
        "ind_subsistence_minimum": "Subsistence minimum",
        "ind_consumption_spending": "Household income used for consumption (per capita)",
        "unit_kzt_month": "KZT per month",
        "unit_pct": "%",
        "unit_pp": "pp",
        "kpi_national": "Republic of Kazakhstan",
        "kpi_highest": "Highest: {region}",
        "kpi_lowest": "Lowest: {region}",
        "kpi_median": "Median across regions",
        "kpi_period": "for {period}",
        "kpi_vs_previous": "vs previous period",
        "kpi_no_data": "no data",
        "preview_header": "Data for the selected filters",
        "col_region": "Region",
        "col_period": "Period",
        "col_value": "Value",
        "col_status": "Status",
        "no_data_message": "No data for the selected filters.",
        "missing_data_error": "Processed data not found. Run `make fetch` and `make process`.",
        "source_caption": "Source: Bureau of National Statistics of Kazakhstan (stat.gov.kz).",
        "quarter_label": "Q{q} {year}",
        "chart_trend_title": "Trend: {indicator}",
        "chart_bar_title": "Regional comparison, {period}",
        "chart_map_title": "Map of regions, {period}",
        "chart_bar_national": "Dashed line: {region}, {value}",
        "chart_boundary_caption": (
            "Dotted lines: years when new regions were created (2018, 2022). Regional series "
            "before and after these years are not comparable; gaps are not joined by a line."
        ),
        "chart_map_credit": "Boundaries: © OpenStreetMap contributors, ODbL 1.0.",
        "table_expander": "Data table",
    },
}


def translate(key: str, lang: str = DEFAULT_LANG, **values: object) -> str:
    """Return the text for `key` in `lang`; raises KeyError for unknown keys (no silent gaps)."""
    return STRINGS[lang][key].format(**values)


def t(key: str, **values: object) -> str:
    """Translate using the language selected in the sidebar (Streamlit session state)."""
    import streamlit as st

    return translate(key, st.session_state.get("lang", DEFAULT_LANG), **values)
