# Deploying to Streamlit Community Cloud

The app is a read-only dashboard over files that are committed to the repository
(`data/processed/`). Cloud never runs the data pipeline, needs no secrets and no database,
so deployment is "point Cloud at the repository".

## What Cloud uses from this repository

| File | Role |
|---|---|
| `dashboard/app.py` | The entry point ("main file path"). |
| `requirements.txt` | Dashboard runtime dependencies, pinned. Cloud reads it **before** `pyproject.toml`, so the pipeline-only packages (`requests`, `openpyxl`, `xlrd`, `shapely`) are not installed on the server. |
| `.streamlit/config.toml` | Public-site settings: hides developer menus, shows exception types only, blue accent. |
| `data/processed/*` | The data the app reads (about 0.5 MB, committed on purpose). |
| `data/reference/regions.csv` | Region names (RU/EN). |

`tests/test_deployment.py` keeps these consistent (pins satisfy `pyproject.toml`, the dashboard
imports nothing that is missing from `requirements.txt`, the dashboard never imports the
pipeline).

## Deploy

1. **Check locally first:** `make test` and `make run` (opens http://localhost:8501).
2. Open <https://share.streamlit.io> and sign in with GitHub. Allow access to the repository
   when asked (a public repository is enough).
3. Click **Create app** and choose to deploy from an existing GitHub repository.
4. Fill in the form:
   - **Repository:** `omarovkzh/kz-data-dashboard`
   - **Branch:** `main`
   - **Main file path:** `dashboard/app.py`
   - **App URL:** pick a subdomain now (6 to 63 characters, for example `kz-wages`). It is
     better to choose it at deploy time: if you change it later, the old URL stops working.
5. Open **Advanced settings** and check the **Python version**: use **3.12** (the default).
   It is fixed once the app is deployed; to change it you must delete the app and deploy it
   again. No secrets are needed, so leave that box empty.
6. Click **Deploy**. The first build installs `requirements.txt` and takes a few minutes.

## After the first deploy

- [ ] The page opens in Russian with four KPI cards (the national wage should match the
      `Data & Methodology` page's data).
- [ ] The **EN** switch changes the interface and keeps your selections.
- [ ] Overview shows the trend chart, the regional bars and the map; switch the indicator to
      "Real wage index" and check the map colours.
- [ ] **Region profile** opens for a region and for the whole country.
- [ ] **Data & Methodology** lists six downloaded files with dates.
- [ ] Both CSV buttons download a file that opens correctly in Excel.
- [ ] The page works at a phone width.
- [ ] Copy the app URL into the **Live demo** line of `README.md` and into the repository's
      "About" box on GitHub.

## How updates reach the live site

Cloud redeploys the app whenever the deployed branch changes. So:

- pushing to `main` updates the site;
- the weekly **Refresh data** workflow opens a pull request when the Bureau of National
  Statistics publishes changes; **merging that pull request updates the live data**.

Nothing else is needed: the app caches the data with `st.cache_data`, and a redeploy restarts
the process, which clears that cache.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| "Data not found, run `make fetch` and `make process`" | `data/processed/` is missing in the deployed branch. Run `make process` locally and commit the result. |
| `ModuleNotFoundError: dashboard` | `app.py` adds the repository root to `sys.path`; this breaks if the file is moved out of `dashboard/` without changing that line. |
| `ModuleNotFoundError` for another package | Add it to **both** `requirements.txt` (pinned) and `pyproject.toml`. The test suite fails if the files disagree. |
| Build fails on a dependency | Check that the pinned versions exist for the chosen Python version; change the Python version only by redeploying. |
| App is slow or restarts | Community Cloud has modest shared resources that may change over time (see the docs below). This app uses a small fraction: its data is under 1 MB. |
| App is asleep or unavailable after a quiet period | Free apps can be paused when nobody visits; open the URL to wake it. Check the Cloud documentation for the current policy. |

## Running the same thing in a clean environment

To check that `requirements.txt` alone is enough (what Cloud does), use a fresh virtual
environment:

```bash
python3.12 -m venv /tmp/cloud-check
/tmp/cloud-check/bin/pip install -r requirements.txt
/tmp/cloud-check/bin/streamlit run dashboard/app.py
```

## References

- [Deploy your app on Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Upgrade your app's Python version](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python)
- [App settings (subdomain)](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/app-settings)
