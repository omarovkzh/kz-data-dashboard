## About

This dashboard shows average wages, incomes and the subsistence minimum by region of
Kazakhstan and over time. It is a portfolio project built on open data, not an official
publication.

## Sources and licenses

| Source | What is used | Terms of use |
|---|---|---|
| [Bureau of National Statistics](https://stat.gov.kz) | wages, real wage index, incomes, subsistence minimum, household spending, median wage (xls/xlsx files) | Free reuse, including repeated use, with a reference to the source ([terms](https://stat.gov.kz/en/description/)) |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | region boundaries for the map | ODbL 1.0, © OpenStreetMap contributors. The derived boundary file is also under the ODbL |

**Not used:** the Taldau database (taldau.stat.gov.kz), whose `robots.txt` disallows automated
access; the data.egov.kz portal, the National Bank and the World Bank (not needed for this
topic).

<!-- files-table -->

## How the data is processed

1. **Download.** Only the documented file links on stat.gov.kz, one request at a time with a
   descriptive User-Agent. The real file type is detected from the content (some files named
   `.xlsx` are really legacy `.xls`). The download time and a SHA-256 hash are recorded.
2. **Table parsing.** Multi-row headers (year, then month or quarter), footnote markers in
   headers ("2022¹", "2018\*") and conventional signs: "-" no case, "…" no data, "x" withheld.
3. **Region names.** One reference table with ISO 3166-2 and KATO codes. Spelling variants
   (Abay/Abai) and Cyrillic lookalikes of Latin letters (for example "Аktobе") are mapped to a
   single code. An unknown name stops the build instead of being guessed.
4. **Gaps stay gaps.** Nothing is interpolated or filled with zeros. Every value has a status
   (see below).
5. **Validation.** Structure and types, duplicates, plausible ranges, values for a region after
   it ceased to exist, completeness of the latest year, year-over-year jumps. Errors stop the
   build; warnings are listed at the bottom of this page.
6. **Saving.** The result is written to Parquet files; the app reads only those.

<!-- indicators-table -->

## Derived indicator

**Wage in subsistence minimums** = average nominal wage for the year / subsistence minimum
averaged over the year (for a region and year). This is the dashboard's own calculation, not an
official statistic. The wage is per employee while the subsistence minimum is per person, so a
family with dependents is covered less.

## Value statuses

- **ok** — the value was published.
- **estimate** — the source footnotes mark the value as an estimate (or it is computed from one).
- **missing** — there is no value: the unit did not exist yet, or no data was published.
- **confidential** — the value is withheld by the source.

## Limitations

- **Region boundaries changed.** Turkistan region and Shymkent city are separate from 2018;
  Abai, Zhetysu and Ulytau regions appear in 2022. Series of neighbouring regions before and
  after these years are not comparable; charts do not join such gaps with a line. Data of the
  old South Kazakhstan region before 2018 is kept separately and is not drawn on the map.
- **2018 is a transition year.** In the subsistence minimum table 2018 is assigned to South
  Kazakhstan, while the wage table has Turkistan from 2018.
- **Revisions.** Income for 2022 was recalculated by the source, so part of the 2021→2022 jump
  is a revision. Spending for 2018 and 2022 is an estimate for some regions. Income for 2021 is
  published retrospectively for Abai, Zhetysu and Ulytau; Shymkent's subsistence minimum series
  starts in 2006.
- **Wage and subsistence minimum are measured differently** (per employee vs per person).
- **Real wage** is shown as the official index versus the same period of the previous year. The
  dashboard does not compute its own regional price deflators.
- **Median wage** excludes small enterprises, covers only 2021 and 2023–2025 (the 2026 column
  is excluded because the source states no period) and has no country-wide value. For a single
  activity in a single region it rests on few employees and can swing widely. "Industry"
  includes the four rows below it.
- **Frequency.** Monthly wage series end in 2014; quarters are published afterwards. A change
  "vs previous quarter" is not seasonally adjusted.
- **Spending table name.** The Bureau lists it as "cash expenditures of households"; the table
  itself is titled "household income used for consumption".
- **Map.** Boundaries are simplified (about 1 km). The three cities of republican significance
  are tiny on a national map, so they are drawn as dots.
