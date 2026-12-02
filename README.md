# Kazakhstan Regional Wages Dashboard

[![CI](https://github.com/omarovkzh/kz-data-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/omarovkzh/kz-data-dashboard/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

An interactive dashboard that shows how wages, incomes and living costs differ across the
regions of Kazakhstan, and how they have changed since 2010. It is built on official open data,
with a reproducible pipeline, tests, automated data refresh and a Russian / English interface.

**Live demo:** _not deployed yet_. Deployment takes a few minutes, see [docs/deployment.md](docs/deployment.md).

![Wages by region: KPI cards and trend chart](docs/screenshots/overview-trend.jpg)

## Why this project

Kazakhstan's statistics bureau publishes excellent regional data, but as spreadsheets with merged
multi-row headers, inconsistent region spellings (some containing Cyrillic letters that look
exactly like Latin ones), footnote markers inside year headers, and administrative boundaries
that changed in 2018 and 2022. Comparing regions, or asking "where does a salary go furthest?",
means hours of cleaning first.

This project does that cleaning once, in a tested pipeline, and puts the result in front of
anyone who wants to explore it: filter by indicator, period and region, compare regions on a
map, open a profile of a single region, and download the data with its sources attached.

### What the data shows (data for 2025)

- The national average wage was **443,315 ₸** a month, **+9.3%** on 2024.
- It ranged from **623,059 ₸** in Mangystau to **318,990 ₸** in Turkistan region, a factor of 1.95.
- The official real wage index was **98.2%**: nominal growth did not keep up with prices.
- The average wage covered **7.8 subsistence minimums** nationally, from **5.8** (North
  Kazakhstan) to **11.6** (Atyrau). This ratio is the dashboard's own calculation (see
  [Limitations](#limitations)).

_Figures are from the data committed in this repository at the time of writing and change when
the data is refreshed._

## Screenshots

**Map** of all 17 regions and 3 cities (the cities are drawn as dots):

![Choropleth map of regions](docs/screenshots/overview-map.jpg)

**Comparison** of every region in the latest period, with the selected regions highlighted:

![Regional comparison bars](docs/screenshots/overview-bars.jpg)

**Region profile:** average wage, income and subsistence minimum, the wage in subsistence
minimums against the country, and the real wage index:

![Region profile](docs/screenshots/region-profile.jpg)

**Median wage by economic activity** for a region:

![Median wage by economic activity](docs/screenshots/region-activities.jpg)

**Data & Methodology:** sources, licenses, cleaning steps, limitations and the downloaded files:

![Data and methodology page](docs/screenshots/methodology.jpg)

**English interface** (Russian is the default; the switch keeps your selections):

![English interface](docs/screenshots/english-ui.jpg)

## Features

- **Three pages:** Overview, Region profile, Data & Methodology.
- **Filters** in the sidebar: indicator (6), frequency, years and regions.
- **KPI cards** with the latest value and the change against the previous period, for the
  country, the median region, and the highest and lowest region.
- **Charts:** time series with boundary-change markers, regional bar comparison, choropleth map.
- **CSV download** of the filtered data (or of everything). Every row names its source, and gaps
  stay empty cells, never zeros.
- **Russian and English** interface; your selections survive switching language.
- **Fast:** the app reads about 0.2 MB of pre-processed Parquet files, cached in memory.

## Data sources and licenses

| Source | Used for | Terms |
|---|---|---|
| [Bureau of National Statistics of Kazakhstan](https://stat.gov.kz) | wages, real wage index, per capita income, subsistence minimum, household spending, median wage (six xls/xlsx tables) | Free reuse, including repeated use, with a reference to the source: [terms of use](https://stat.gov.kz/en/description/) |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | region boundaries for the map | ODbL 1.0, © OpenStreetMap contributors. The derived boundary file `data/processed/regions.geojson` stays under the ODbL |

**Deliberately not used:** the Bureau's Taldau database, because its `robots.txt` disallows
automated access. The pipeline downloads only the documented file links, one request at a time.
The data.egov.kz portal, the National Bank and the World Bank were researched and set aside for
this topic.

## How it works

```mermaid
flowchart LR
    BNS["stat.gov.kz<br/>6 XLS / XLSX tables"] -->|make fetch| RAW["data/raw<br/>files + manifest with SHA-256"]
    OSM["OpenStreetMap"] -->|make boundaries| PROC
    RAW -->|parse, normalize regions,<br/>validate, derive| PROC["data/processed<br/>Parquet, GeoJSON, metadata"]
    PROC --> APP["Streamlit app<br/>3 pages, RU / EN"]
    GH["GitHub Actions<br/>weekly refresh"] -.->|pull request<br/>only if a source changed| PROC
```

```
pipeline/    fetch, parsers/, regions, validate, derive, build, boundaries, refresh
dashboard/   app.py, views/ (pages), components/, charts, logic, formatting, i18n, export, tables
data/        raw/ (git-ignored), processed/ (committed), reference/ (region table)
tests/       200+ tests with small fixtures cut from the real files
docs/        screenshots and the deployment guide
```

The pipeline and the app are separate: the app only reads `data/processed/` and never imports the
pipeline (a test enforces it).

## Quick start

Needs Python 3.11 or newer (the default is `python3.12`; use `PYTHON=python3.11 make install`
otherwise). The processed data is committed, so you do not need to download anything.

```bash
git clone https://github.com/omarovkzh/kz-data-dashboard.git && cd kz-data-dashboard
make install
make run
```

The app opens at <http://localhost:8501>.

| Command | What it does |
|---|---|
| `make run` | start the dashboard |
| `make test` | run the test suite |
| `make lint` / `make format` | ruff check and format |
| `make refresh` | download the latest source files and rebuild `data/processed` |
| `make fetch` / `make process` | the two halves of `make refresh` |
| `make boundaries` | rebuild the map boundaries from OpenStreetMap (rarely needed) |

## Refreshing the data

```bash
make refresh
```

This downloads the six tables, records their SHA-256 hashes in `data/raw/manifest.json`, parses
and validates them, and writes `data/processed/`. A validation error stops the build and nothing
is written.

It also runs automatically: the **Refresh data** workflow checks the Bureau's files every Monday
and, only if a file really changed (it compares hashes, not timestamps), rebuilds, tests and
opens a pull request. Merging that pull request updates the data. One-time setup: in the
repository settings enable "Allow GitHub Actions to create and approve pull requests"
(see the note at the top of `.github/workflows/refresh-data.yml`).

## Quality

- **Tests:** 200+ tests: parsers on real file fixtures, validation rules, change detection,
  figure contents, deployment-file consistency, and end-to-end runs of every page with
  Streamlit's `AppTest`. No test needs the network.
- **Lint and format:** ruff, enforced in CI (`.github/workflows/ci.yml`).
- **Type hints** and short docstrings throughout; no hardcoded paths.

## Design decisions

- **Never invent data.** Missing values stay missing, with a status (`ok`, `estimate`, `missing`,
  `confidential`). Nothing is interpolated or backfilled, and charts do not draw lines across gaps.
- **Regions have one identity.** Every name is mapped through an alias table to an ISO 3166-2
  code; Cyrillic lookalike letters are folded; an unknown name stops the build instead of being
  guessed.
- **Validation is a gate.** Errors block the build. Warnings are published on the methodology page.
  The first real run found two genuine quirks (back-cast income for new regions, a city that had
  its own series before its status changed), which became documented warnings.
- **Derived numbers are labelled.** "Wage in subsistence minimums" is computed in the pipeline,
  validated like any table, and marked as the dashboard's own calculation everywhere it appears.
- **Logic is separate from Streamlit.** Filtering, KPI maths, formatting and translations are plain
  Python and unit-tested; the Streamlit files only draw widgets.
- **Refresh only on real change.** `metadata.json` contains timestamps that always differ, so the
  workflow compares file hashes. No noise pull requests.
- **Respect the source's rules.** The pipeline stays off the database that forbids crawlers and
  identifies itself with a descriptive User-Agent.
- **Two small gotchas worth knowing:** Plotly's map expects the opposite ring direction from the
  GeoJSON standard (the app reverses rings only for drawing), and the mouse wheel zooms a Plotly
  map unless scroll-zoom is switched off.

## Limitations

Full list on the app's **Data & Methodology** page. The main ones:

- **Region boundaries changed.** Turkistan and Shymkent are separate from 2018; Abai, Zhetysu and
  Ulytau appear in 2022. Series before and after are not comparable.
- **The subsistence-minimum ratio is approximate:** the wage is per employee, the minimum per person.
- **Real wage** is the official index. The dashboard does not compute regional price deflators.
- **Median wage by activity** excludes small enterprises, covers 2021 and 2023 to 2025, has no
  country-wide value, and is volatile for small activity groups.
- **Revisions:** the Bureau recalculated some figures (for example income for 2022) and publishes
  some regional spending figures as estimates.

## Ideas for the future

- Regional consumer price indices, to compute real wage *levels* instead of only the official index.
- Exchange rates (National Bank) and macro context (World Bank) as a national-level page.
- A population and migration page; district-level data.
- Kazakh interface language.
- Real-browser end-to-end tests and a mobile-first layout pass.
- A "what changed" view comparing data between refreshes.

## Deployment

See [docs/deployment.md](docs/deployment.md): Streamlit Community Cloud, step by step, with a
checklist and troubleshooting.

## License and attribution

- **Code:** [MIT License](LICENSE).
- **Statistics:** Bureau of National Statistics of Kazakhstan (stat.gov.kz), used under its
  [terms](https://stat.gov.kz/en/description/), with a reference to the source.
- **Boundaries:** © OpenStreetMap contributors, ODbL 1.0.

## Development notes

`CLAUDE.md` records the project's conventions (architecture rules, commands, code style). The
project was built step by step with an AI coding assistant, with each step reviewed, tested and
committed separately.
