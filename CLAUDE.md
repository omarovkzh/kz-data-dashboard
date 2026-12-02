# CLAUDE.md

Interactive dashboard on regional wages in Kazakhstan, built as a portfolio project by a
junior developer. Code quality, clean structure and a strong README matter as much as visuals.
Explain non-obvious decisions briefly (the owner must be able to discuss them in an interview).

## Stack
- Python 3.11+ (developed on 3.12), pandas, Plotly, Streamlit (multipage), pyarrow
- pytest for tests, ruff for lint and format
- GitHub Actions for CI; deployment on Streamlit Community Cloud

## Architecture rules
- `pipeline/` downloads, cleans, validates and writes data. `dashboard/` only reads
  `data/processed/` (plus the small `data/reference/regions.csv` for region names). The
  dashboard must never import from `pipeline/` or touch `data/raw/`.
- Dashboard code is split: `logic.py`, `formatting.py`, `i18n.py` are pure Python (no
  Streamlit) and unit-tested; `components/`, `views/`, `app.py` are thin Streamlit wrappers.
  `app.py` draws the shared sidebar, then runs the page chosen with `st.navigation`.
- Widgets with a `key` that depend on the language include the language in the key, and the
  user's choice is stored under language-neutral `sel_*` session keys (see `sidebar.py`).
- No hardcoded paths: use `pipeline/config.py` (paths derive from the repo root, override with
  the `KZ_DATA_DIR` env var).
- Region identity: ISO 3166-2:KZ code is the primary key. Names (RU + EN) live in
  `data/reference/regions.csv`. Never join on raw region names; use the alias table.
- Processed data is one long table: `region_code, indicator, period, period_type, value,
  unit, status, source_id`.
- Derived indicators (currently `wage_to_subsistence`) are computed in `pipeline/derive.py`,
  carry `source_id="derived"`, and are labelled as the dashboard's own calculation in the UI.
- Never invent, interpolate or backfill data. Missing values stay missing, with a `status`
  (`missing`, `confidential`, `estimate`, `ok`), and are documented on the methodology page.
- Boundary changes (Turkistan/Shymkent 2018; Abay, Zhetisu, Ulytau 2022) are shown as breaks,
  not joined.
- Keep source attribution and license notes with every dataset. Sources:
  stat.gov.kz (free reuse with source reference), nationalbank.kz (free reuse with
  attribution), OpenStreetMap boundaries (ODbL, attribution + share-alike).
- Do NOT automate access to taldau.stat.gov.kz: its robots.txt disallows all crawlers.
  Download only the documented files at `stat.gov.kz/api/iblock/element/<id>/file/en/`,
  one request at a time, with a descriptive User-Agent.
- UI language: Russian by default with an English toggle. Code, comments and README in English.

## Commands
```bash
make install   # create .venv and install dependencies
make fetch     # download raw source files
make process   # raw -> data/processed
make run       # start Streamlit
make test      # pytest
make lint      # ruff check + ruff format --check
make format    # ruff format + ruff check --fix
```

## Code style
- Type hints on all functions, short docstrings (one line unless the logic is subtle).
- Small pure functions for cleaning/transformation so they are easy to unit test.
- Tests use tiny fixtures cut from real files in `tests/fixtures/`; no network in tests.
- Line length 100, ruff rules defined in `pyproject.toml`.

## Workflow
- One small step at a time. After each step run `make lint` and `make test`, show the results
  and suggest a commit message. Do not commit unless the owner asks.
- Commit messages: short imperative subject (Conventional Commits style).
