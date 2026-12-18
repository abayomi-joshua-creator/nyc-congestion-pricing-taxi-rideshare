-- Difference-in-differences inputs, for reference / ad-hoc checks.
-- src/analysis.py does the estimation in Python (OLS on daily
-- aggregates), but the treated/control panel it uses is exactly
-- this query over outputs/daily_by_class.csv with DuckDB:
--
--   duckdb -c ".read sql/did_inputs.sql"
--
-- Treated = pickup OR dropoff in a CBD zone (either-in).
-- Control = neither end in the CBD (out_out).
-- Window  = 5 Jan - 30 Apr, 2024 (pre) vs 2025 (post).

SELECT
    trip_date,
    company,
    CASE WHEN zone_class = 'out_out' THEN 'control'
         ELSE 'treated' END AS grp,
    CASE WHEN EXTRACT(year FROM trip_date) = 2025 THEN 1 ELSE 0 END
        AS post,
    SUM(trips) AS trips,
    SUM(fare_sum) / SUM(fare_trips) AS avg_fare,
    SUM(total_sum) / SUM(fare_trips) AS avg_total,
    SUM(speed_mph_sum) / SUM(speed_trips) AS avg_speed_mph
FROM read_csv_auto('outputs/daily_by_class.csv')
WHERE EXTRACT(year FROM trip_date) IN (2024, 2025)
  AND strftime(trip_date, '%m-%d') BETWEEN '01-05' AND '04-30'
GROUP BY trip_date, company, grp, post
ORDER BY company, trip_date, grp;
