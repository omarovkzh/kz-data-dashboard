# Test fixtures

Small slices of real files from the Bureau of National Statistics (stat.gov.kz, free reuse
with a reference to the source), kept tiny so tests stay fast and offline.

- `wage_region_sample.xlsx`: sheet `quarter` of "Average monthly wage by regions" (BNS element
  56526). Header rows and all 22 region rows are kept; only these columns are kept: Jan, Feb
  and year 2010; Q1 and year 2025; Q1 2026. Cut with pandas by selecting columns, no values
  were edited.
