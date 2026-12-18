# Detailed findings

All numbers below come from `outputs/` (regenerate with `src/analysis.py`).
Comparison window: **5 Jan–30 Apr 2024 (117 days) vs 5 Jan–30 Apr 2025
(116 days)**. "CBD" = pickup or dropoff in one of the 38 CBD taxi zones;
"outside" = neither end in the CBD.

## Data volume and cleaning

- 32 monthly Parquet files (yellow + FHVHV, Jan 2024–Apr 2025), ~8.7 GB.
- Raw records: **375,844,736** (yellow 56,338,299; FHVHV 319,506,437).
- Kept after dropping pickups outside the file month and unknown zones:
  **361,884,695** (96.3%). Drop rate: yellow ~1.0%, FHVHV ~4.2%.
- Fare metrics additionally require $0 < fare ≤ $500; speed metrics
  require 0.1–100 miles, 1 min–4 h, implied speed 1–70 mph.
  Per-month counts: `outputs/data_audit.csv`.

## Trips per day

| Service | Group | 2024 | 2025 | Change |
|---|---|---|---|---|
| Yellow taxi | CBD | 78,992 | 91,377 | +15.7% |
| Yellow taxi | Outside | 28,698 | 35,323 | +23.1% |
| Uber | CBD | 167,451 | 152,664 | −8.8% |
| Uber | Outside | 306,148 | 315,145 | +2.9% |
| Lyft | CBD | 56,920 | 60,878 | +7.0% |
| Lyft | Outside | 108,841 | 111,423 | +2.4% |
| Uber+Lyft | CBD | 224,371 | 213,542 | −4.8% |
| All three | CBD | 303,363 | 304,919 | +0.5% |
| All three | Outside | 443,687 | 461,890 | +4.1% |

CBD market share: Uber 55.2% → 50.1%, yellow 26.0% → 30.0%,
Lyft 18.8% → 20.0%.

Monthly pattern (`outputs/monthly_series.csv`): yellow CBD trips were
already rising through autumn 2024 (≈88–89k/day Sep–Oct) before dipping
in Dec/Jan and reaching 92–96k/day Feb–Apr 2025. Uber+Lyft CBD trips
were flat-to-down after Jan 2025, with the sharpest Uber CBD drop in
Mar 2025 (163k/day Feb → 143k/day Mar) alongside its fare jump.
Uber's CBD decline was steepest overnight (−14% to −18% at 00:00–03:00)
and mildest in the morning peak (−4% to −5% at 07:00–10:00); Lyft's CBD
growth concentrated in daytime hours (+8% to +16% at 08:00–15:00).

## Fares, totals, tips

Average per trip, CBD group (outside in brackets):

| Service | Base fare 2024 → 2025 | Total paid 2024 → 2025 | Tip 2024 → 2025 |
|---|---|---|---|
| Yellow | $18.42 → $18.02 ($19.39 → $19.61) | $27.15 → $27.12 ($27.87 → $27.24) | $3.31 → $3.09 |
| Uber | $29.32 → $32.72 ($20.09 → $20.66) | $38.35 → $43.76 ($24.04 → $24.57) | $1.52 → $1.59 |
| Lyft | $27.19 → $26.71 ($20.51 → $20.53) | $36.15 → $36.66 ($24.66 → $24.57) | $1.63 → $1.53 |

The CBD fee itself averaged $0.72 (yellow) and $1.47–$1.49 (Uber/Lyft)
per CBD trip in 2025, close to the $0.75/$1.50 schedule. Uber's +$5.41
CBD total increase is therefore mostly its own fare increase, not the
toll. Note yellow "total" includes the older $2.50 NYS congestion
surcharge (south of 96th St) in both years; FHVHV total is reconstructed
as base fare + tolls + BCF + sales tax + congestion surcharge + airport
fee + tips + CBD fee.

## Distance, duration, speed

CBD group averages:

| Service | Miles 2024 → 2025 | Minutes 2024 → 2025 | Speed mph 2024 → 2025 |
|---|---|---|---|
| Yellow | 3.08 → 3.01 | 16.1 → 15.6 | 10.48 → 10.55 |
| Uber | 4.87 → 5.04 | 21.5 → 21.1 | 12.34 → 12.88 |
| Lyft | 5.08 → 4.90 | 22.4 → 21.3 | 12.60 → 12.70 |

Outside speeds fell slightly for all three (e.g. Uber 13.63 → 13.54),
so the relative (DiD) speed gain inside is larger than the raw change.

## Difference-in-differences (either-in vs outside)

Daily OLS, day-of-week + calendar-month fixed effects, HC1 robust SEs,
233 day-group observations per service. Log trips ≈ % change.

| Service | Outcome | Estimate | 95% CI |
|---|---|---|---|
| Yellow | log trips | −6.3% | −9.7 to −3.0 |
| Yellow | avg total | +$0.68 | +0.32 to +1.04 |
| Yellow | avg speed | +0.28 mph | +0.05 to +0.51 |
| Yellow | avg minutes | −1.01 | −1.27 to −0.75 |
| Uber | log trips | −12.1% | −14.6 to −9.5 |
| Uber | avg total | +$4.90 | +4.24 to +5.55 |
| Uber | avg speed | +0.64 mph | +0.46 to +0.81 |
| Uber | avg minutes | −0.30 | −0.59 to −0.01 |
| Lyft | log trips | +4.9% | +1.8 to +7.9 |
| Lyft | avg total | +$0.61 | +0.09 to +1.13 |
| Lyft | avg speed | +0.30 mph | +0.12 to +0.48 |
| Lyft | avg minutes | −1.08 | −1.37 to −0.79 |

Sensitivity designs (log trips): both-ends-in — yellow −4.0%, Uber
−14.5%, Lyft +5.6%; pickup-in vs pickup-out — yellow −3.4%, Uber
−10.8%, Lyft +3.3%. Same ordering and story in all three designs.
Full table: `outputs/did_estimates.csv`.

## Zones

Pickup-zone change, all services combined (`outputs/zone_change.csv`):
CBD zones +0.7% pickups/day in aggregate (median zone −0.2%, median
speed change +0.30 mph); outside zones +3.5% (median +5.0%, median speed
−0.08 mph). Largest CBD-zone falls among zones with >2,000 pickups/day:
Two Bridges/Seward Park −5.1%, Clinton West −4.2%, East Village −3.3%,
Sutton Place/Turtle Bay North −2.8%, West Village −2.8%. Largest rises
overall were outer-borough: Mott Haven/Port Morris +11.5%, Jamaica
+9.8%, Saint Albans +9.1%, Elmhurst +7.7%, Bay Ridge +7.3%. Airports:
JFK −0.5%, LaGuardia +2.6%. Small zones (<100 pickups/day) are greyed
out on the map; their percentages are noise.

## Caveats

See README "What DiD can and cannot say here": spillovers into the
control group, yellow's pre-existing growth trend, company pricing
changes, weather/tourism, zone-boundary approximation, and
timestamp-based speeds. Treat estimates as associations around the
policy change, not isolated causal effects of the toll.
