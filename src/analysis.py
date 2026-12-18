"""
Same-month comparison + difference-in-differences (DiD).

Design
------
* Congestion pricing (Congestion Relief Zone toll) began 5 Jan 2025.
* Main window: 5 Jan - 30 Apr in 2024 (pre) vs 5 Jan - 30 Apr 2025
  (post). Same calendar dates both years, so seasonality is held
  roughly constant; 1-4 Jan is excluded from both years.
* Treated group: trips with pickup OR dropoff in a CBD taxi zone
  ("either-in": in_in + in_out + out_in). Control: neither end in
  the CBD (out_out).
* DiD estimate = (treated post - treated pre)
               - (control post - control pre),
  estimated by OLS on daily aggregates with day-of-week and
  calendar-month fixed effects, separately by service/company.
  For trips the outcome is log(trips per day), so the coefficient
  is approximately a percentage effect. Standard errors are HC1
  heteroskedasticity-robust; treat them as approximate because
  daily counts are serially correlated.
* Sensitivity: both-ends-in (in_in) vs out_out, and pickup-in
  (in_in + in_out) vs pickup-out (out_in + out_out).

Limits (also in README): the control group is not untreated --
trips outside the CBD can be affected by spillovers (drivers
repositioning, riders substituting, traffic diverting), and trips
through the CBD with both ends outside pay the fee but sit in the
control group. Weather, tourism, transit service and fare changes
differ between years. DiD removes shared shocks only if treated
and control would have trended in parallel -- the monthly series
chart lets readers judge that.
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

TREATED = {
    "either_in": (["in_in", "in_out", "out_in"], ["out_out"]),
    "both_in": (["in_in"], ["out_out"]),
    "pickup_in": (["in_in", "in_out"], ["out_in", "out_out"]),
}
# 5 Jan - 30 Apr both years.
def in_window(dates: pd.Series) -> pd.Series:
    md = dates.dt.strftime("%m-%d")
    return (md >= "01-05") & (md <= "04-30")


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in SUM_COLS:  # zone rollup has fewer sums; treat missing as 0
        if c not in df.columns:
            df[c] = 0.0
    df["avg_fare"] = df["fare_sum"] / df["fare_trips"]
    df["avg_total"] = df["total_sum"] / df["fare_trips"]
    df["avg_tip"] = df["tip_sum"] / df["fare_trips"]
    df["avg_miles"] = df["miles_sum"] / df["speed_trips"]
    df["avg_minutes"] = df["duration_sec_sum"] / 60 / df["speed_trips"]
    # Trip-level mean speed, and aggregate miles per hour.
    df["avg_speed_mph"] = df["speed_mph_sum"] / df["speed_trips"]
    df["agg_speed_mph"] = df["miles_sum"] / (df["duration_sec_sum"] / 3600)
    df["cbd_fee_share"] = df["cbd_fee_trips"] / df["trips"]
    return df


SUM_COLS = ["trips", "fare_trips", "fare_sum", "total_sum", "tip_sum",
            "congestion_surcharge_sum", "cbd_fee_sum", "cbd_fee_trips",
            "speed_trips", "miles_sum", "duration_sec_sum",
            "speed_mph_sum"]


def collapse(df, group_cols):
    cols = [c for c in SUM_COLS if c in df.columns]
    return add_metrics(df.groupby(group_cols, as_index=False)[cols].sum())


def ols_hc1(X: np.ndarray, y: np.ndarray):
    """OLS with HC1 robust standard errors, plain numpy."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    xtx_inv = np.linalg.pinv(X.T @ X)
    meat = X.T @ ((resid ** 2)[:, None] * X)
    cov = xtx_inv @ meat @ xtx_inv * (n / (n - k))
    return beta, np.sqrt(np.diag(cov))


def did(daily: pd.DataFrame, treated_classes, control_classes,
        outcome: str) -> dict:
    """DiD on daily aggregates for one company and one outcome."""
    d = daily[daily["zone_class"].isin(treated_classes + control_classes)]
    d = d[in_window(d["trip_date"]) &
          d["trip_date"].dt.year.isin([2024, 2025])].copy()
    d["treated"] = d["zone_class"].isin(treated_classes).astype(int)
    d["post"] = (d["trip_date"].dt.year == 2025).astype(int)
    # One row per date x treated/control.
    g = d.groupby(["trip_date", "treated", "post"], as_index=False)[SUM_COLS].sum()
    g = add_metrics(g)
    if outcome == "log_trips":
        g["y"] = np.log(g["trips"])
    else:
        g["y"] = g[outcome]
    # Design: const, treated, post, treated x post, day-of-week and
    # calendar-month dummies (drop first of each).
    dow = pd.get_dummies(g["trip_date"].map(lambda d: d.weekday()),
                         prefix="dow",
                         drop_first=True, dtype=float)
    mon = pd.get_dummies(g["trip_date"].dt.month, prefix="mon",
                         drop_first=True, dtype=float)
    X = np.column_stack([np.ones(len(g)), g["treated"], g["post"],
                         g["treated"] * g["post"], dow.values, mon.values])
    beta, se = ols_hc1(X, g["y"].values)
    est, err = beta[3], se[3]
    return {"estimate": est, "se": err,
            "ci_low": est - 1.96 * err, "ci_high": est + 1.96 * err,
            "n_days": int(g["trip_date"].nunique())}


def main() -> None:
    daily = pd.read_csv(OUT / "daily_by_class.csv", parse_dates=["trip_date"])

    # ---- Monthly series (pre-trend eyeball + chart) -----------------
    daily["month"] = daily["trip_date"].dt.strftime("%Y-%m")
    daily["either_in"] = np.where(daily["zone_class"] == "out_out",
                                  "outside", "either_in")
    # January excludes 1-4 Jan in both years (tolling began 5 Jan 2025)
    jan_ok = ~((daily["trip_date"].dt.month == 1) &
               (daily["trip_date"].dt.day < 5))
    monthly = collapse(daily[jan_ok],
                       ["month", "service", "company", "either_in"])
    days = daily[jan_ok].groupby("month")["trip_date"].nunique().rename("days")
    monthly = monthly.join(days, on="month")
    monthly["trips_per_day"] = monthly["trips"] / monthly["days"]
    monthly.to_csv(OUT / "monthly_series.csv", index=False)

    # ---- Same-month headline comparison -----------------------------
    win = daily[in_window(daily["trip_date"]) &
                daily["trip_date"].dt.year.isin([2024, 2025])].copy()
    win["year"] = win["trip_date"].dt.year
    head = collapse(win, ["company", "either_in", "year"])
    head["days"] = 116  # 5 Jan - 30 Apr, both years (2024 is leap
    # but 29 Feb is inside both windows only in 2024: 117 vs 116)
    head.loc[head["year"] == 2024, "days"] = 117
    head["trips_per_day"] = head["trips"] / head["days"]
    head.to_csv(OUT / "headline_same_month.csv", index=False)

    print("=== Same-month comparison: 5 Jan-30 Apr 2024 vs 2025 ===")
    for (company, grp), sub in head.groupby(["company", "either_in"]):
        a, b = sub[sub.year == 2024].iloc[0], sub[sub.year == 2025].iloc[0]
        print(f"{company:12s} {grp:10s} trips/day {a.trips_per_day:,.0f} -> "
              f"{b.trips_per_day:,.0f} "
              f"({100 * (b.trips_per_day / a.trips_per_day - 1):+.1f}%) | "
              f"fare ${a.avg_fare:.2f} -> ${b.avg_fare:.2f} | "
              f"total ${a.avg_total:.2f} -> ${b.avg_total:.2f} | "
              f"speed {a.avg_speed_mph:.2f} -> {b.avg_speed_mph:.2f} mph")

    # ---- DiD ---------------------------------------------------------
    rows = []
    for company in ["Yellow taxi", "Uber", "Lyft"]:
        sub = daily[daily["company"] == company]
        for design, (treated, control) in TREATED.items():
            for outcome in ["log_trips", "avg_fare", "avg_total",
                            "avg_speed_mph", "avg_miles", "avg_minutes"]:
                r = did(sub, treated, control, outcome)
                rows.append({"company": company, "design": design,
                             "outcome": outcome, **r})
    did_df = pd.DataFrame(rows)
    did_df.to_csv(OUT / "did_estimates.csv", index=False)

    print("\n=== DiD (either-in vs outside), log trips = approx % ===")
    show = did_df[(did_df.design == "either_in")]
    for _, r in show.iterrows():
        scale = 100 if r.outcome == "log_trips" else 1
        unit = "%" if r.outcome == "log_trips" else ""
        print(f"{r.company:12s} {r.outcome:14s} "
              f"{scale * r.estimate:+.2f}{unit} "
              f"(95% CI {scale * r.ci_low:+.2f} to {scale * r.ci_high:+.2f})")

    # ---- Zone-level pickup change for the map -----------------------
    zone = pd.read_csv(OUT / "monthly_by_zone.csv")
    lookup = pd.read_csv(ROOT / "data" / "taxi_zone_lookup.csv")
    z = zone[zone["month"].str[5:].isin(["01", "02", "03", "04"])].copy()
    z["year"] = z["month"].str[:4].astype(int)
    # Jan rollups already start 5 Jan; Feb-Apr are full months.
    days_by_year = {2024: 27 + 29 + 31 + 30, 2025: 27 + 28 + 31 + 30}
    zg = collapse(z, ["pu_zone", "year"])
    zg["days"] = zg["year"].map(days_by_year)
    zg["pickups_per_day"] = zg["trips"] / zg["days"]
    piv = zg.pivot(index="pu_zone", columns="year",
                   values=["pickups_per_day", "avg_fare", "avg_speed_mph"])
    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    piv["pickups_pct_change"] = 100 * (
        piv["pickups_per_day_2025"] / piv["pickups_per_day_2024"] - 1)
    piv["speed_change_mph"] = (piv["avg_speed_mph_2025"]
                               - piv["avg_speed_mph_2024"])
    piv = piv.reset_index().merge(
        lookup, left_on="pu_zone", right_on="LocationID", how="left")
    piv.to_csv(OUT / "zone_change.csv", index=False)
    print(f"\nWrote monthly_series, headline_same_month, "
          f"did_estimates, zone_change to {OUT}")


if __name__ == "__main__":
    main()
