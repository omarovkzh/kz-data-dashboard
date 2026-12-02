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
        "ind_wage_to_subsistence": "Зарплата в прожиточных минимумах (расчёт)",
        "unit_ratio": "× прожиточного минимума",
        "nav_profile": "Профиль региона",
        "profile_region": "Регион",
        "profile_median_year": "Год (медианная зарплата)",
        "kpi_wage": "Средняя зарплата",
        "kpi_real_wage": "Индекс реальной зарплаты",
        "kpi_ratio": "Зарплата в прожиточных минимумах",
        "kpi_rank": "Место по средней зарплате",
        "kpi_rank_value": "{position} из {total}",
        "series_wage": "Средняя зарплата",
        "series_income": "Доходы на душу населения",
        "series_subsistence": "Прожиточный минимум",
        "chart_wage_vs_sub_title": "Зарплата, доходы и прожиточный минимум",
        "chart_ratio_title": "Зарплата в прожиточных минимумах",
        "chart_real_title": "Реальная зарплата: к предыдущему году, %",
        "real_growth": "Рост",
        "real_fall": "Снижение",
        "chart_median_title": "Медианная зарплата по видам деятельности, {year}",
        "chart_median_total": "Всего по региону: {value}",
        "profile_ratio_note": (
            "Расчёт панели: средняя зарплата одного работника / прожиточный минимум на одного "
            "человека. Для семьи с иждивенцами покрытие ниже. Это не официальный показатель."
        ),
        "profile_median_note": (
            "Без учёта малых предприятий. «Промышленность» включает четыре строки под ней. "
            "Пропуски: данных нет или они скрыты."
        ),
        "no_median_data": "Нет данных о медианной зарплате для выбранного региона и года.",
        "no_profile_data": "Нет данных по этому региону.",
        "ind_wage_median": "Медианная зарплата по видам деятельности",
        "source_derived": "Расчёт панели",
        "meth_updated": "Данные собраны: {date}",
        "meth_files_header": "Загруженные файлы",
        "meth_indicators_header": "Показатели",
        "meth_warnings_header": "Предупреждения проверки данных",
        "meth_warnings_intro": (
            "Эти значения выглядят необычно, но опубликованы источником и сохранены как есть."
        ),
        "meth_no_warnings": "Предупреждений нет.",
        "meth_show_warnings": "Показать ({n})",
        "meth_download_header": "Скачать данные",
        "download_filtered": "Скачать выбранные данные (CSV)",
        "download_all": "Скачать все данные (CSV)",
        "download_help": "UTF-8, значения без данных пусты; в каждой строке указан источник.",
        "meth_code": "Исходный код проекта",
        "col_table": "Таблица",
        "col_retrieved": "Загружено",
        "col_sha": "SHA-256 (начало)",
        "col_link": "Ссылка",
        "col_indicator": "Показатель",
        "col_unit": "Единица",
        "col_source": "Источник",
        "col_coverage": "Годы",
        "col_frequency": "Периодичность",
        "col_values": "Значений",
        "col_missing": "Пропусков",
        "col_estimates": "Оценок",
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
        "ind_wage_to_subsistence": "Wage in subsistence minimums (derived)",
        "unit_ratio": "x subsistence minimum",
        "nav_profile": "Region profile",
        "profile_region": "Region",
        "profile_median_year": "Year (median wage)",
        "kpi_wage": "Average wage",
        "kpi_real_wage": "Real wage index",
        "kpi_ratio": "Wage in subsistence minimums",
        "kpi_rank": "Rank by average wage",
        "kpi_rank_value": "{position} of {total}",
        "series_wage": "Average wage",
        "series_income": "Per capita income",
        "series_subsistence": "Subsistence minimum",
        "chart_wage_vs_sub_title": "Wage, income and subsistence minimum",
        "chart_ratio_title": "Wage in subsistence minimums",
        "chart_real_title": "Real wage: vs previous year, %",
        "real_growth": "Growth",
        "real_fall": "Decline",
        "chart_median_title": "Median wage by economic activity, {year}",
        "chart_median_total": "Region total: {value}",
        "profile_ratio_note": (
            "Dashboard calculation: average wage of one employee / subsistence minimum of one "
            "person. A family with dependents is covered less. Not an official statistic."
        ),
        "profile_median_note": (
            "Excludes small enterprises. 'Industry' includes the four rows below it. "
            "Gaps: no data, or the value is withheld."
        ),
        "no_median_data": "No median wage data for the selected region and year.",
        "no_profile_data": "No data for this region.",
        "ind_wage_median": "Median wage by economic activity",
        "source_derived": "Dashboard calculation",
        "meth_updated": "Data built: {date}",
        "meth_files_header": "Downloaded files",
        "meth_indicators_header": "Indicators",
        "meth_warnings_header": "Data validation warnings",
        "meth_warnings_intro": (
            "These values look unusual but were published by the source and are kept as is."
        ),
        "meth_no_warnings": "No warnings.",
        "meth_show_warnings": "Show ({n})",
        "meth_download_header": "Download data",
        "download_filtered": "Download selected data (CSV)",
        "download_all": "Download all data (CSV)",
        "download_help": "UTF-8; cells without data are empty; every row names its source.",
        "meth_code": "Project source code",
        "col_table": "Table",
        "col_retrieved": "Downloaded",
        "col_sha": "SHA-256 (start)",
        "col_link": "Link",
        "col_indicator": "Indicator",
        "col_unit": "Unit",
        "col_source": "Source",
        "col_coverage": "Years",
        "col_frequency": "Frequency",
        "col_values": "Values",
        "col_missing": "Missing",
        "col_estimates": "Estimates",
    },
}


# English source names of the economic activities (rows of the median wage table) -> Russian.
ACTIVITIES_RU: dict[str, str] = {
    "Total": "Всего",
    "Agriculture, forestry and fisheries": "Сельское, лесное и рыбное хозяйство",
    "Industry": "Промышленность",
    "Mining and quarrying": "Горнодобывающая промышленность и разработка карьеров",
    "Manufacturing industry": "Обрабатывающая промышленность",
    "Electricity, gas, steam, hot water and air conditioning supply": (
        "Электроснабжение, подача газа, пара и воздушное кондиционирование"
    ),
    "Water supply; sanitation; waste collection, treatment and disposal, pollution elimination "
    "activities": "Водоснабжение; сбор, обработка и удаление отходов, ликвидация загрязнений",
    "Construction": "Строительство",
    "Wholesale and retail trade; repair of cars and motorcycles": (
        "Оптовая и розничная торговля; ремонт автомобилей и мотоциклов"
    ),
    "Transport and storage": "Транспорт и складирование",
    "Provision of accommodation and meals": "Предоставление услуг по проживанию и питанию",
    "Information and communication": "Информация и связь",
    "Financial and insurance activities": "Финансовая и страховая деятельность",
    "Real estate operations": "Операции с недвижимым имуществом",
    "Professional, scientific and technical activities": (
        "Профессиональная, научная и техническая деятельность"
    ),
    "Administrative and support activities": (
        "Деятельность в области административного и вспомогательного обслуживания"
    ),
    "Public administration and defense; compulsory social security": (
        "Государственное управление и оборона; обязательное социальное обеспечение"
    ),
    "Education": "Образование",
    "Health and social services": "Здравоохранение и социальные услуги",
    "Arts, entertainment and recreation": "Искусство, развлечения и отдых",
    "Provision of other types of services": "Предоставление прочих видов услуг",
}


def activity_label(name: str, lang: str = DEFAULT_LANG) -> str:
    """Display name of an economic activity; English is the source language."""
    return ACTIVITIES_RU[name] if lang == "ru" else name


# Units as stored in the processed data (English) -> Russian display labels.
UNITS_RU: dict[str, str] = {
    "KZT per month": "₸ в месяц",
    "KZT per month (annual average)": "₸ в месяц (среднее за год)",
    "KZT per capita per month": "₸ на душу в месяц",
    "% of same period of previous year": "% к тому же периоду прошлого года",
    "x subsistence minimum": "× прожиточного минимума",
}


def unit_label(unit: str, lang: str = DEFAULT_LANG) -> str:
    """Display name of a unit stored in the data; English is the stored language."""
    return UNITS_RU[unit] if lang == "ru" else unit


def translate(key: str, lang: str = DEFAULT_LANG, **values: object) -> str:
    """Return the text for `key` in `lang`; raises KeyError for unknown keys (no silent gaps)."""
    return STRINGS[lang][key].format(**values)


def t(key: str, **values: object) -> str:
    """Translate using the language selected in the sidebar (Streamlit session state)."""
    import streamlit as st

    return translate(key, st.session_state.get("lang", DEFAULT_LANG), **values)
