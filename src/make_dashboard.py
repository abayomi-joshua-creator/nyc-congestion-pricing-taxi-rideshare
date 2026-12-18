"""
Build dashboard/index.html from the analysis outputs.

Numbers are read from outputs/*.csv at build time, so the dashboard
always matches the analysis -- nothing is hard-coded. The HTML is
self-contained (inline CSS, no external requests); charts are
referenced from ../charts/, so open it from the repo folder.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def pct(new, old):
    return 100 * (new / old - 1)


def main() -> None:
    head = pd.read_csv(OUT / "headline_same_month.csv")
    did = pd.read_csv(OUT / "did_estimates.csv")
    audit = pd.read_csv(OUT / "data_audit.csv")

    def cell(company, grp, year, col):
        s = head[(head.company == company) & (head.either_in == grp)
                 & (head.year == year)]
        return s[col].iloc[0]

    def did_row(company, outcome):
        s = did[(did.company == company) & (did.design == "either_in")
                & (did.outcome == outcome)]
        return s.iloc[0]

    total_raw = audit["raw_rows"].sum()
    rows_html = ""
    for company in ["Yellow taxi", "Uber", "Lyft"]:
        for grp, label in [("either_in", "CBD (either end)"),
                           ("outside", "Outside CBD")]:
            t24 = cell(company, grp, 2024, "trips_per_day")
            t25 = cell(company, grp, 2025, "trips_per_day")
            f24 = cell(company, grp, 2024, "avg_total")
            f25 = cell(company, grp, 2025, "avg_total")
            s24 = cell(company, grp, 2024, "avg_speed_mph")
            s25 = cell(company, grp, 2025, "avg_speed_mph")
            rows_html += (
                f"<tr><td>{company}</td><td>{label}</td>"
                f"<td>{t24:,.0f}</td><td>{t25:,.0f}</td>"
                f"<td>{pct(t25, t24):+.1f}%</td>"
                f"<td>${f24:.2f}</td><td>${f25:.2f}</td>"
                f"<td>{s24:.2f}</td><td>{s25:.2f}</td></tr>\n")

    did_html = ""
    for company in ["Yellow taxi", "Uber", "Lyft"]:
        r = did_row(company, "log_trips")
        f = did_row(company, "avg_total")
        s = did_row(company, "avg_speed_mph")
        did_html += (
            f"<tr><td>{company}</td>"
            f"<td>{100 * r.estimate:+.1f}% "
            f"({100 * r.ci_low:+.1f} to {100 * r.ci_high:+.1f})</td>"
            f"<td>${f.estimate:+.2f} ({f.ci_low:+.2f} to {f.ci_high:+.2f})</td>"
            f"<td>{s.estimate:+.2f} mph ({s.ci_low:+.2f} to {s.ci_high:+.2f})</td></tr>\n")

    y_cbd = pct(cell("Yellow taxi", "either_in", 2025, "trips_per_day"),
                cell("Yellow taxi", "either_in", 2024, "trips_per_day"))
    u_cbd = pct(cell("Uber", "either_in", 2025, "trips_per_day"),
                cell("Uber", "either_in", 2024, "trips_per_day"))
    l_cbd = pct(cell("Lyft", "either_in", 2025, "trips_per_day"),
                cell("Lyft", "either_in", 2024, "trips_per_day"))

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NYC Congestion Pricing: Taxi &amp; Rideshare Impact</title>
<style>
 body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif;
        margin: 0; color: #1a1a2e; background: #f7f7fa; }}
 header {{ background: #14213d; color: white; padding: 2rem; }}
 header h1 {{ margin: 0 0 .5rem; font-size: 1.8rem; }}
 main {{ max-width: 1000px; margin: auto; padding: 1.5rem; }}
 .kpis {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(200px,1fr));
          gap: 1rem; margin: 1rem 0; }}
 .kpi {{ background: white; border-radius: 10px; padding: 1rem;
         box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
 .kpi .big {{ font-size: 1.7rem; font-weight: 700; }}
 .kpi .label {{ color: #555; font-size: .9rem; }}
 section {{ background: white; border-radius: 10px; padding: 1.2rem 1.5rem;
            margin: 1rem 0; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
 table {{ border-collapse: collapse; width: 100%; font-size: .92rem; }}
 th, td {{ padding: .45rem .6rem; border-bottom: 1px solid #e5e5ef;
           text-align: right; }}
 th:first-child, td:first-child, th:nth-child(2), td:nth-child(2)
   {{ text-align: left; }}
 img {{ max-width: 100%; }}
 .note {{ color: #555; font-size: .9rem; }}
</style></head><body>
<header>
 <h1>NYC Congestion Pricing: Taxi &amp; Rideshare Impact</h1>
 <p>How trips, fares and speeds changed after the Congestion Relief
 Zone toll began on 5 January 2025 &mdash; same-month comparison
 (5 Jan&ndash;30 Apr 2024 vs 2025) and difference-in-differences,
 from {total_raw:,} NYC TLC trip records processed with DuckDB.</p>
</header>
<main>
 <div class="kpis">
  <div class="kpi"><div class="big">{y_cbd:+.1f}%</div>
   <div class="label">Yellow taxi trips/day touching the CBD</div></div>
  <div class="kpi"><div class="big">{u_cbd:+.1f}%</div>
   <div class="label">Uber trips/day touching the CBD</div></div>
  <div class="kpi"><div class="big">{l_cbd:+.1f}%</div>
   <div class="label">Lyft trips/day touching the CBD</div></div>
  <div class="kpi"><div class="big">{total_raw/1e6:,.0f}M</div>
   <div class="label">TLC trip records processed (Jan 2024&ndash;Apr 2025)</div></div>
 </div>

 <section><h2>Same-month comparison</h2>
 <table><tr><th>Service</th><th>Group</th><th>Trips/day 2024</th>
 <th>Trips/day 2025</th><th>Change</th><th>Avg total 2024</th>
 <th>Avg total 2025</th><th>Speed 2024</th><th>Speed 2025</th></tr>
 {rows_html}</table>
 <p class="note">Avg total = what the passenger paid per trip as
 reported (fare + taxes/fees/tolls/tip; FHVHV total is summed from
 its components). Speed = mean trip-level mph after cleaning
 (0.1&ndash;100 miles, 1 min&ndash;4 h, 1&ndash;70 mph).</p></section>

 <section><h2>Difference-in-differences</h2>
 <p>Treated = pickup or dropoff in a CBD zone; control = neither
 end in the CBD. Daily OLS with day-of-week and month fixed
 effects; 95% CIs are heteroskedasticity-robust (approximate).</p>
 <table><tr><th>Service</th><th>Trips/day DiD</th>
 <th>Avg total DiD</th><th>Speed DiD</th></tr>
 {did_html}</table>
 <img src="../charts/did_trips.png" alt="DiD chart"></section>

 <section><h2>Monthly series</h2>
 <img src="../charts/monthly_trips_inside_outside.png"
      alt="Monthly trips inside vs outside CBD">
 <p class="note">Use this to judge the parallel-trends assumption:
 DiD is only credible if treated and control moved together
 before January 2025.</p></section>

 <section><h2>Fares and speeds</h2>
 <img src="../charts/fare_speed_change.png" alt="Fare and speed change">
 </section>

 <section><h2>Where pickups changed</h2>
 <img src="../charts/zone_pickup_change_map.png" alt="Zone map">
 <p class="note">Pickup-zone change, all services combined.
 Black outline = the 38 CBD taxi zones used in this analysis.</p>
 </section>

 <section><h2>Limitations</h2>
 <ul>
  <li>The control group is not untreated: spillovers (driver
  repositioning, rider substitution, diverted traffic) affect
  trips outside the CBD too, and through-trips with both ends
  outside pay the fee but sit in the control group.</li>
  <li>Zone classification is an approximation: taxi zones straddle
  60th Street, and records have zones, not GPS traces.</li>
  <li>Weather, tourism, transit service and fare policy differ
  between 2024 and 2025; same-month + DiD removes shared shocks
  only under parallel trends.</li>
  <li>Speeds come from meter/app timestamps and reported miles,
  not GPS; cleaning rules are documented in the SQL.</li>
 </ul></section>
</main></body></html>"""

    (ROOT / "dashboard" / "index.html").write_text(html)
    print(f"Wrote {ROOT / 'dashboard' / 'index.html'}")


if __name__ == "__main__":
    main()
