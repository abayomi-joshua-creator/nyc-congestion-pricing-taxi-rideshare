"""
Charts + zone map from the aggregated outputs.

The map downloads the official TLC taxi-zone shapefile (zip, ~1.6 MB)
and draws polygons with matplotlib + pyshp -- no geopandas needed.
Colours show % change in pickups per day, 5 Jan-30 Apr 2024 vs
2025, capped at +/-30% so a few small zones don't wash out the map.
CBD zones are outlined in black.
"""

import urllib.request
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
CHARTS = ROOT / "charts"
SHAPE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip"
CBD = {4, 12, 13, 45, 48, 50, 68, 79, 87, 88, 90, 100, 107, 113, 114,
       125, 137, 144, 148, 158, 161, 162, 163, 164, 170, 186, 209,
       211, 224, 229, 230, 231, 232, 233, 234, 246, 249, 261}
plt.rcParams.update({"figure.dpi": 150, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def monthly_chart() -> None:
    m = pd.read_csv(OUT / "monthly_series.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
    for ax, company in zip(axes, ["Yellow taxi", "Uber"]):
        sub = m[m.company == company]
        if company == "Uber":  # show Uber+Lyft combined as rideshare
            sub = (m[m.company.isin(["Uber", "Lyft"])]
                   .groupby(["month", "either_in"], as_index=False)
                   .agg(trips=("trips", "sum"), days=("days", "first")))
            sub["trips_per_day"] = sub.trips / sub.days
            title = "Uber + Lyft (FHVHV)"
        else:
            title = company
        for grp, label in [("either_in", "Pickup or dropoff in CBD"),
                           ("outside", "Neither end in CBD")]:
            s = sub[sub.either_in == grp]
            ax.plot(s.month, s.trips_per_day / 1000, marker="o", ms=3,
                    label=label)
        ax.axvline("2025-01", color="grey", ls="--", lw=1)
        ax.annotate("congestion\npricing\n5 Jan 2025", xy=("2025-01", 0),
                    xycoords=("data", "axes fraction"), fontsize=8,
                    color="grey", va="bottom")
        ax.set_title(title)
        ax.set_ylabel("Trips per day (thousands)")
        ax.tick_params(axis="x", rotation=60, labelsize=8)
        ax.legend(fontsize=8, frameon=False)
    fig.suptitle("Monthly trips per day, Jan 2024 - Apr 2025")
    fig.tight_layout()
    fig.savefig(CHARTS / "monthly_trips_inside_outside.png")
    plt.close(fig)


def did_chart() -> None:
    head = pd.read_csv(OUT / "headline_same_month.csv")
    did = pd.read_csv(OUT / "did_estimates.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4),
                             gridspec_kw={"width_ratios": [1.4, 1]})
    # Left: indexed trips/day 2024=100 -> 2025, treated vs control.
    ax = axes[0]
    for company in ["Yellow taxi", "Uber", "Lyft"]:
        for grp, style in [("either_in", "-"), ("outside", "--")]:
            s = head[(head.company == company) & (head.either_in == grp)]
            idx = 100 * s.trips_per_day / s[s.year == 2024].trips_per_day.iloc[0]
            ax.plot(s.year, idx, style, marker="o",
                    label=f"{company} {'CBD' if grp == 'either_in' else 'outside'}")
    ax.set_xticks([2024, 2025])
    ax.set_xticklabels(["5 Jan-30 Apr\n2024", "5 Jan-30 Apr\n2025"])
    ax.set_ylabel("Trips per day (2024 = 100)")
    ax.set_title("Same-month change, treated vs control")
    ax.legend(fontsize=8, frameon=False, ncol=2)
    # Right: DiD estimates with CIs for log trips.
    ax = axes[1]
    d = did[(did.design == "either_in") & (did.outcome == "log_trips")]
    y = np.arange(len(d))
    ax.errorbar(100 * d.estimate, y,
                xerr=[100 * (d.estimate - d.ci_low),
                      100 * (d.ci_high - d.estimate)],
                fmt="o", capsize=4)
    ax.set_yticks(y, d.company)
    ax.axvline(0, color="grey", lw=1)
    ax.set_xlabel("DiD estimate, trips/day (%) with 95% CI")
    ax.set_title("Difference-in-differences")
    fig.tight_layout()
    fig.savefig(CHARTS / "did_trips.png")
    plt.close(fig)


def fare_speed_chart() -> None:
    head = pd.read_csv(OUT / "headline_same_month.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, col, title, fmt in [
            (axes[0], "avg_total", "Avg total paid per trip ($)", "${:.2f}"),
            (axes[1], "avg_speed_mph", "Avg trip speed (mph)", "{:.2f}")]:
        labels, vals24, vals25 = [], [], []
        for company in ["Yellow taxi", "Uber", "Lyft"]:
            for grp in ["either_in", "outside"]:
                s = head[(head.company == company) & (head.either_in == grp)]
                labels.append(f"{company}\n{'CBD' if grp == 'either_in' else 'outside'}")
                vals24.append(s[s.year == 2024][col].iloc[0])
                vals25.append(s[s.year == 2025][col].iloc[0])
        x = np.arange(len(labels))
        ax.bar(x - 0.2, vals24, 0.4, label="2024")
        ax.bar(x + 0.2, vals25, 0.4, label="2025")
        for xi, v in zip(x - 0.2, vals24):
            ax.annotate(fmt.format(v), (xi, v), ha="center",
                        va="bottom", fontsize=7)
        for xi, v in zip(x + 0.2, vals25):
            ax.annotate(fmt.format(v), (xi, v), ha="center",
                        va="bottom", fontsize=7)
        ax.set_xticks(x, labels, fontsize=8)
        ax.set_title(title)
        ax.legend(frameon=False)
        ax.set_ylim(0, max(vals24 + vals25) * 1.18)
    fig.suptitle("5 Jan-30 Apr: fares and speeds, 2024 vs 2025")
    fig.tight_layout()
    fig.savefig(CHARTS / "fare_speed_change.png")
    plt.close(fig)


def zone_map() -> None:
    import shapefile  # pyshp, pure Python

    shp_dir = ROOT / "data" / "taxi_zones"
    shp = shp_dir / "taxi_zones" / "taxi_zones.shp"
    if not shp.exists():
        zip_path = ROOT / "data" / "taxi_zones.zip"
        print("downloading taxi zone shapefile ...")
        urllib.request.urlretrieve(SHAPE_URL, zip_path)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(shp_dir)

    change = pd.read_csv(OUT / "zone_change.csv").set_index("pu_zone")
    reader = shapefile.Reader(str(shp))
    fields = [f[0] for f in reader.fields[1:]]
    polys, values, cbd_polys = [], [], []
    for sr in reader.iterShapeRecords():
        rec = dict(zip(fields, sr.record))
        zid = rec["LocationID"]
        # Shapefile rings: split points by part starts.
        pts = sr.shape.points
        parts = list(sr.shape.parts) + [len(pts)]
        rings = [pts[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]
        val = (change.loc[zid, "pickups_pct_change"]
               if zid in change.index else np.nan)
        # Grey out tiny-base zones (<100 pickups/day in 2024): their
        # percentage changes are noise, not signal.
        if zid in change.index and \
                change.loc[zid, "pickups_per_day_2024"] < 100:
            val = np.nan
        for ring in rings:
            polys.append(ring)
            values.append(val)
            if zid in CBD:
                cbd_polys.append(ring)

    fig, ax = plt.subplots(figsize=(9, 10))
    norm = TwoSlopeNorm(vmin=-30, vcenter=0, vmax=30)
    cmap = plt.get_cmap("RdBu").copy()
    cmap.set_bad("#dddddd")  # grey = under 100 pickups/day in 2024
    coll = PolyCollection(polys, cmap=cmap, norm=norm,
                          edgecolors="white", linewidths=0.2)
    coll.set_array(np.array(values, dtype=float))
    ax.add_collection(coll)
    ax.add_collection(PolyCollection(cbd_polys, facecolors="none",
                                     edgecolors="black", linewidths=0.9))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Change in pickups per day by taxi zone\n"
                 "5 Jan-30 Apr 2024 vs 2025 (black outline = CBD zones)")
    fig.colorbar(coll, ax=ax, shrink=0.6,
                 label="% change in pickups/day (capped at +/-30%)")
    fig.tight_layout()
    fig.savefig(CHARTS / "zone_pickup_change_map.png")
    plt.close(fig)


def main() -> None:
    CHARTS.mkdir(exist_ok=True)
    monthly_chart()
    did_chart()
    fare_speed_chart()
    zone_map()
    print(f"Charts written to {CHARTS}")


if __name__ == "__main__":
    main()
