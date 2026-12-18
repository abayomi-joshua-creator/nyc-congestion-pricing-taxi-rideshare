# Impact of NYC Congestion Pricing on Taxi and Rideshare Trips

**Question:** When New York switched on congestion pricing on 5 January 2025 —
a per-trip charge for taxis and rideshare cars entering Manhattan south of
60th Street — what happened to taxi and Uber/Lyft trips, fares and speeds
inside the toll zone compared with the rest of the city?

**Short answer:** Total for-hire trips touching the CBD were roughly flat
(+0.5% per day, same months year-on-year) while trips elsewhere grew +4.1%,
so the CBD lagged the rest of the city. But the flat total hides a big
reshuffle between companies: Uber trips touching the CBD fell 8.8% per day
as its average CBD fare jumped far more than the $1.50 toll, while yellow
cab CBD trips rose 15.7% and Lyft's rose 7.0%. Trips inside the zone also
got modestly faster relative to outside for all three services.

![Monthly trips inside vs outside the CBD](charts/monthly_trips_inside_outside.png)

## Headline findings (5 Jan–30 Apr 2024 vs 5 Jan–30 Apr 2025)

Trips per day where pickup **or** dropoff was in the CBD ("either-in"),
versus trips with neither end in the CBD ("outside"):

| Service | CBD trips/day 2024 → 2025 | Change | Outside change | DiD estimate (95% CI) |
|---|---|---|---|---|
| Yellow taxi | 78,992 → 91,377 | **+15.7%** | +23.1% | −6.3% (−9.7 to −3.0) |
| Uber | 167,451 → 152,664 | **−8.8%** | +2.9% | −12.1% (−14.6 to −9.5) |
| Lyft | 56,920 → 60,878 | **+7.0%** | +2.4% | +4.9% (+1.8 to +7.9) |
| **All three** | 303,363 → 304,919 | **+0.5%** | +4.1% | — |

- **Market share inside the CBD shifted.** Of CBD-touching trips, Uber's
  share fell from 55.2% to 50.1%; yellow cabs rose 26.0% → 30.0% and Lyft
  18.8% → 20.0%. Riders did not stop travelling into the zone — many
  switched provider.
- **Uber's CBD price rose far more than the toll.** Average total paid on
  Uber CBD trips rose $38.35 → $43.76 (+$5.41), of which the new CBD fee is
  $1.50; its base fare alone rose $29.32 → $32.72. Yellow cab CBD totals
  were flat ($27.15 → $27.12, including the $0.75 fee) and Lyft's rose only
  $36.15 → $36.66. The Uber drop is consistent with a price response, not
  just the toll.
- **Trips got faster inside the zone.** Average trip speed on CBD trips
  rose for Uber (12.34 → 12.88 mph), Lyft (12.60 → 12.70) and yellow cabs
  (10.48 → 10.55), while outside speeds slightly fell. Difference-in-
  differences speed gains: Uber +0.64 mph, Lyft +0.30, yellow +0.28.
  Average CBD trip duration fell about 1 minute for yellow and Lyft.
- **The fee shows up where it should.** In 2025, 97–99% of either-in trips
  carried a CBD congestion fee (averaging $0.72 yellow, ~$1.47–1.49
  Uber/Lyft, vs the $0.75/$1.50 schedule), versus 2–9% of outside trips
  (through-trips and boundary zones). This validates the zone list below.
- **By pickup zone**, CBD-zone pickups per day rose only +0.7% overall
  (median CBD zone −0.2%) versus +3.5% outside (median +5.0%). The biggest
  falls among large zones were Two Bridges/Seward Park (−5.1%), Clinton
  West (−4.2%) and East Village (−3.3%); growth was strongest in outer
  boroughs (e.g. Mott Haven/Port Morris +11.5%, Jamaica +9.8%).

![Difference-in-differences](charts/did_trips.png)

![Fares and speeds](charts/fare_speed_change.png)

![Zone pickup change map](charts/zone_pickup_change_map.png)

## Method

- **Data:** NYC TLC Trip Records — yellow taxi and High Volume FHV
  (Uber/Lyft) monthly Parquet files, **Jan 2024–Apr 2025** (16 months ×
  2 services = 32 files, ~8.7 GB downloaded in total, processed one month
  at a time and deleted after aggregation). **375.8 million** raw trip
  records; **361.9 million** kept after cleaning (3.7% dropped: pickups
  outside the file month or unknown pickup/dropoff zones — mostly FHVHV).
  Raw data is **not** in this repo; see Sources.
- **Same-month comparison:** 5 Jan–30 Apr 2024 vs 5 Jan–30 Apr 2025, so
  seasonality is held fixed. 1–4 January is excluded in both years because
  tolling began 5 Jan 2025. The full Jan 2024–Apr 2025 monthly series is
  plotted above to eyeball pre-trends.
- **Treated vs control:** treated = pickup or dropoff in one of 38 CBD
  taxi zones; control = neither end in the CBD. Sensitivity designs
  (both-ends-in; pickup-in vs pickup-out) give the same story
  (`outputs/did_estimates.csv`).
- **CBD zone list:** the Congestion Relief Zone is Manhattan south of and
  including 60th Street (excluding FDR Drive / West Side Highway). TLC data
  has taxi zones, not GPS, so a Manhattan zone counts as CBD if its
  polygon centroid (from the official TLC shapefile) lies south of a line
  approximating 60th Street. That gives 38 LocationIDs:
  4, 12, 13, 45, 48, 50, 68, 79, 87, 88, 90, 100, 107, 113, 114, 125, 137,
  144, 148, 158, 161, 162, 163, 164, 170, 186, 209, 211, 224, 229, 230,
  231, 232, 233, 234, 246, 249, 261. Zones straddling 60th St
  (e.g. Midtown North, Clinton East/West) count as in; Lenox Hill,
  Lincoln Square and Upper East Side South count as out. Airports are out.
  See `sql/zone_classification.sql` for the full method and validation
  against the 2025 `cbd_congestion_fee` column.
- **Difference-in-differences:** daily aggregates, OLS of log trips/day
  (and fare/speed/duration outcomes) on treated × post with day-of-week
  and calendar-month fixed effects; HC1 robust standard errors. DiD asks:
  how did CBD trips change *relative to* outside trips, beyond the
  citywide trend?
- **Cleaning:** fare metrics use trips with $0 < fare ≤ $500; speed metrics
  require 0.1–100 miles, 1 min–4 h duration and implied speed 1–70 mph.
  Exclusions are counted in `outputs/data_audit.csv`.
- **Stack:** DuckDB SQL for extraction/aggregation of the Parquet files,
  Python (pandas, NumPy, Matplotlib) for DiD, charts, map and dashboard.
  The map renders the official TLC shapefile polygons directly with
  Matplotlib (pyshp) — no GeoPandas needed.

## What DiD can and cannot say here

- **Spillovers:** the "control" (outside trips) is not untreated. Trips
  displaced from the CBD may reappear just outside it, drivers reposition,
  and through-trips with both ends outside still pay. That biases DiD
  toward overstating the CBD decline.
- **Parallel trends:** DiD assumes CBD and outside trips would have
  trended alike without the toll. Yellow cab trips were already growing
  fast through 2024 (especially outside the CBD), so part of yellow's
  −6.3% DiD likely reflects that pre-existing trend, not the toll. The
  monthly chart is there so readers can judge this themselves.
- **Confounders:** weather, tourism, transit changes and company pricing
  all moved between the two windows. Uber's fare jump is the clearest
  example: the toll is $1.50, but its CBD total rose $5.41.
- **Boundary approximation:** taxi zones straddle 60th Street and there
  are no GPS traces, so some "CBD" trips never entered the zone and some
  "outside" trips did (the fee-incidence check above sizes this).
- **Speed** is trip distance ÷ (dropoff − pickup time): it includes
  passenger loading and any route choice, not just traffic speed.

So read the DiD numbers as *relative changes associated with* the policy
period, not clean causal effects of the $0.75/$1.50 charge alone.

**Context (not my results):** the MTA reported roughly 10% fewer vehicles
entering the zone in the first weeks of tolling versus the prior year, and
faster traffic speeds inside it — consistent with the modest speed gains
and flat-to-lagging CBD trip volumes found here for for-hire vehicles.

## Recommendations

1. **Judge the policy on people moved, not one company's trips.** Uber's
   CBD decline was largely offset by yellow/Lyft growth; total CBD
   for-hire volume was flat while speeds improved.
2. **Watch provider pricing pass-through.** If a platform raises CBD
   prices by multiples of the toll, demand loss gets blamed on the policy.
   Publishing per-trip fee vs fare breakdowns (as TLC now does) helps.
3. **Protect the speed gain:** reinvest toll revenue in bus priority and
   curb management inside the zone so faster trips persist as volumes
   recover.
4. **Monitor boundary neighbourhoods** (Upper East/West Side, Long Island
   City) for displaced pickups and traffic — the zone map is the tool.
5. **Re-run after 12 months** of post data and with a synthetic-control or
   event-study design before drawing causal conclusions.

## How to run

Requires Python 3.10+. The pipeline downloads ~8.7 GB in total (yellow
~50–70 MB/month, FHVHV ~460–510 MB/month), one file at a time, aggregates
it with DuckDB and deletes the raw file, so peak disk use is ~0.6 GB.
Expect roughly 30–60 minutes depending on your connection; it is
resumable — re-running skips months already aggregated.

```bash
pip install -r requirements.txt
python src/download_and_aggregate.py   # download + DuckDB aggregation
python src/analysis.py                 # same-month + DiD + zone change
python src/make_charts.py              # charts + zone map
python src/make_dashboard.py           # dashboard/index.html
```

Then open `dashboard/index.html` in a browser. Small aggregated outputs
are committed in `outputs/` so the analysis, charts and dashboard can be
re-run without re-downloading.

## Repo structure

```
sql/         DuckDB SQL: zone classification, per-service aggregation, rollups, DiD inputs
src/         download_and_aggregate.py, analysis.py, make_charts.py, make_dashboard.py
notebooks/   exploration notes (script-based pipeline; see notebooks/README.md)
dashboard/   self-contained HTML dashboard
charts/      chart + map PNGs
outputs/     small aggregated CSVs (no raw trip data)
docs/        detailed findings and résumé bullets
```

## Sources

- NYC TLC Trip Record Data: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  - Monthly files: `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_YYYY-MM.parquet`
    and `.../fhvhv_tripdata_YYYY-MM.parquet`
  - Taxi zone lookup: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
  - Taxi zone shapefile: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
  - From 2025 files, a `cbd_congestion_fee` column was added (per-trip
    Congestion Relief Zone charge from 5 Jan 2025: $0.75 yellow/green/other
    FHV, $1.50 high-volume FHV). This is separate from the older NYS
    `congestion_surcharge` (Manhattan south of 96th St).
- Data © NYC Taxi and Limousine Commission, used for analysis; raw data
  not redistributed here.
