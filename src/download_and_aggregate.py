"""
Download NYC TLC monthly Parquet files and aggregate them with DuckDB.

What this does, one month at a time (so your disk never holds more
than one big file):
  1. Downloads yellow + FHVHV Parquet from the TLC CloudFront host.
  2. Runs the SQL in sql/aggregate_yellow.sql / aggregate_fhvhv.sql
     to collapse ~3.5M yellow / ~20M FHVHV trips into daily cells:
     daily / zone / hour rollups (see sql/rollups.sql).
  3. Appends the cells to outputs/daily_by_class.csv and a row-count
     audit to outputs/data_audit.csv.
  4. Deletes the raw Parquet (use --keep-raw to keep it).

Months: Jan 2024 - Apr 2025 (16 months x 2 services). That gives
the same-month Jan-Apr 2024 vs Jan-Apr 2025 comparison plus the
full monthly series for looking at pre-trends.
Download size: FHVHV files are ~460-510 MB each, Yellow ~50-70 MB,
so roughly 8.7 GB total over the whole run, deleted as it goes.
Expect roughly 30-60 minutes on a home connection; it is safe to
stop and re-run -- months already in daily_by_class.csv are skipped.

Raw data is never committed to GitHub (see .gitignore); only the
small aggregated CSVs are.
"""

import argparse
import csv
import sys
import urllib.request
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "outputs"
BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

MONTHS = [f"{y}-{m:02d}" for y in (2024, 2025)
          for m in range(1, 13) if (y, m) <= (2025, 4)]
SERVICES = ["yellow", "fhvhv"]


def download(url: str, dest: Path) -> None:
    """Download with a simple progress line (file sizes are big)."""
    print(f"  downloading {url.rsplit('/', 1)[-1]} ...", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    part = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req) as resp, open(part, "wb") as fh:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while chunk := resp.read(1 << 20):
            fh.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r    {done / 1e6:,.0f} / {total / 1e6:,.0f} MB",
                      end="", flush=True)
    part.rename(dest)  # atomic: a killed run never leaves a partial file
    print(f"\r    done: {done / 1e6:,.0f} MB" + " " * 20)


def done_months(cells_csv: Path) -> set:
    """(service, month) pairs already aggregated, for safe re-runs."""
    if not cells_csv.exists():
        return set()
    seen = set()
    with open(cells_csv, newline="") as fh:
        for row in csv.DictReader(fh):
            seen.add((row["service"], row["trip_date"][:7]))
    return seen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-raw", action="store_true",
                        help="keep downloaded Parquet files in data/raw")
    parser.add_argument("--months", nargs="*", default=MONTHS,
                        help="subset of YYYY-MM months to process")
    parser.add_argument("--services", nargs="*", default=SERVICES,
                        choices=SERVICES,
                        help="subset of services to process")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cells_csv = OUT_DIR / "daily_by_class.csv"
    audit_csv = OUT_DIR / "data_audit.csv"
    already = done_months(cells_csv)

    # Small zone lookup (names/boroughs), used by later steps.
    lookup = ROOT / "data" / "taxi_zone_lookup.csv"
    if not lookup.exists():
        download(LOOKUP_URL, lookup)

    con = duckdb.connect()
    # CBD zone list lives in SQL so it is documented in one place.
    con.execute((ROOT / "sql" / "zone_classification.sql").read_text())

    for month in args.months:
        for service in args.services:
            if (service, month) in already:
                print(f"{service} {month}: already aggregated, skipping")
                continue
            filename = f"{service}_tripdata_{month}.parquet"
            local = RAW_DIR / filename
            print(f"{service} {month}")
            if not local.exists():
                download(f"{BASE_URL}/{filename}", local)

            # cbd_congestion_fee exists only in 2025+ files.
            cols = [r[0] for r in con.execute(
                f"DESCRIBE SELECT * FROM read_parquet('{local}')").fetchall()]
            cbd_fee = "cbd_congestion_fee" if "cbd_congestion_fee" in cols else "0"

            sql = (ROOT / "sql" / f"aggregate_{service}.sql").read_text()
            sql = sql.replace("{file}", str(local)).replace("{month}", month)
            sql = sql.replace("{cbd_fee}", cbd_fee)
            con.execute(sql)  # builds the clean_trips temp view

            # Run the three rollups in sql/rollups.sql.
            rollups = (ROOT / "sql" / "rollups.sql").read_text()
            cells = None
            for block in rollups.split("-- @query:")[1:]:
                name, query = block.strip().split("\n", 1)
                query = (query.replace("{service}", service)
                              .replace("{month}", month))
                # Drop comment lines, then keep only the first statement.
                query = "\n".join(
                    line for line in query.splitlines()
                    if not line.strip().startswith("--"))
                query = query.split(";")[0] + ";"
                df = con.execute(query).fetchdf()
                out = OUT_DIR / f"{name.strip()}.csv"
                df.to_csv(out, mode="a", index=False,
                          header=not out.exists())
                if name.strip() == "daily_by_class":
                    cells = df

            raw_rows = con.execute(
                f"SELECT COUNT(*) FROM read_parquet('{local}')").fetchone()[0]
            kept = int(cells["trips"].sum())
            print(f"  raw rows {raw_rows:,}; kept {kept:,} "
                  f"({100 * kept / raw_rows:.2f}%); "
                  f"cells {len(cells):,}")

            audit = {
                "service": service, "month": month,
                "raw_rows": raw_rows, "kept_trips": kept,
                "dropped_pct": round(100 * (1 - kept / raw_rows), 3),
                "fare_trips": int(cells["fare_trips"].sum()),
                "speed_trips": int(cells["speed_trips"].sum()),
                "file_mb": round(local.stat().st_size / 1e6, 1),
                "cbd_fee_column": int(cbd_fee != "0"),
            }
            with open(audit_csv, "a", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(audit))
                if fh.tell() == 0:
                    writer.writeheader()
                writer.writerow(audit)

            if not args.keep_raw:
                local.unlink()

    print("\nAll months done.")
    print(f"Aggregates: {cells_csv}")
    print(f"Audit:      {audit_csv}")


if __name__ == "__main__":
    sys.exit(main())
