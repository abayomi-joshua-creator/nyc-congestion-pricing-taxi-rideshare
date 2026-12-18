# Résumé bullets — NYC congestion pricing project

Honest stack: Python, DuckDB (SQL), pandas, NumPy, Matplotlib. Real
public data: NYC TLC Trip Records. Pick 3–4 bullets.

- Built an end-to-end DuckDB + Python pipeline over **376M NYC TLC taxi
  and Uber/Lyft trip records** (32 monthly Parquet files, ~8.7 GB),
  aggregating one month at a time out-of-core so raw data never had to
  fit in memory or be committed to Git.
- Designed a same-month before/after comparison (5 Jan–30 Apr 2024 vs
  2025) plus **difference-in-differences** (CBD vs rest of city, daily
  panel, fixed effects, robust SEs) to evaluate NYC congestion pricing,
  with sensitivity designs and explicit spillover/parallel-trends
  caveats.
- Derived the 38-zone CBD definition from the official TLC shapefile
  (centroid south of 60th Street) and validated it against the 2025
  `cbd_congestion_fee` field: 97–99% of in-zone trips carried the fee
  vs 2–9% outside.
- Found total CBD for-hire trips flat (+0.5%/day) against +4.1% outside,
  masking a provider reshuffle: Uber CBD trips −8.8% (DiD −12.1%) as its
  average CBD fare rose $5.41 vs a $1.50 toll, while yellow cab CBD
  trips rose 15.7% and Lyft's 7.0%; CBD trip speeds improved relative
  to outside for all three services (+0.3 to +0.6 mph DiD).
- Produced a zone-level choropleth map (Matplotlib + official shapefile,
  no GeoPandas), publication-ready charts and a self-contained HTML
  dashboard; documented methods, limitations and reproducibility steps
  in the README.
