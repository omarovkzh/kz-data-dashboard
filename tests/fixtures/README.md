# Test fixtures

Small slices of real files from the Bureau of National Statistics (stat.gov.kz, free reuse
with a reference to the source), kept tiny so tests stay fast and offline.

Regenerate all of them from `data/raw` (after `make fetch`) with:

```bash
.venv/bin/python tests/fixtures/make_fixtures.py
```

Every fixture keeps all rows of the sheet (so row positions match the real layout) and only
a few columns; no values are edited.

| Fixture | Source (BNS element) | Columns kept |
|---|---|---|
| `wage_region_sample.xlsx` | Average monthly wage by regions (56526) | Jan, Feb, year 2010; Q1, year 2025; Q1 2026 |
| `real_wage_index_sample.xlsx` | Real wage index by region (101416) | same periods, year-over-year block |
| `income_sample.xlsx` | Per capita nominal income (48510) | 2001, 2021, 2022, 2025 |
| `subsistence_minimum_sample.xlsx` | Subsistence minimum (53779) | 1997, 2017, 2018, 2019, 2025 |
| `expenditure_sample.xlsx` | Household income used for consumption (84748) | 2001, 2017, 2018, 2022, 2025 |
| `median_wage_sample.xlsx` | Median wage by activity and region (472676) | Abay and Akmola groups |
