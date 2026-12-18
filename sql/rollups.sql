-- Rollups over the clean_trips temp view built by
-- aggregate_yellow.sql / aggregate_fhvhv.sql.
-- The Python script runs each named query block and appends the
-- result to the matching CSV in outputs/. Keeping three small
-- rollups (instead of one giant date x hour x zone cube) keeps the
-- committed CSVs tiny while preserving everything the analysis
-- needs: daily series for DiD, pickup-zone months for the map,
-- and hour-of-day patterns.

-- @query: daily_by_class
SELECT
    trip_date,
    '{service}' AS service,
    company,
    zone_class,
    COUNT(*) AS trips,
    SUM(fare_ok) AS fare_trips,
    SUM(CASE WHEN fare_ok = 1 THEN fare_amount ELSE 0 END) AS fare_sum,
    SUM(CASE WHEN fare_ok = 1 THEN total_amount ELSE 0 END) AS total_sum,
    SUM(CASE WHEN fare_ok = 1 THEN tip_amount ELSE 0 END) AS tip_sum,
    SUM(congestion_surcharge) AS congestion_surcharge_sum,
    SUM(cbd_fee) AS cbd_fee_sum,
    SUM(CASE WHEN cbd_fee > 0 THEN 1 ELSE 0 END) AS cbd_fee_trips,
    SUM(speed_ok) AS speed_trips,
    SUM(CASE WHEN speed_ok = 1 THEN miles ELSE 0 END) AS miles_sum,
    SUM(CASE WHEN speed_ok = 1 THEN duration_sec ELSE 0 END)
        AS duration_sec_sum,
    SUM(CASE WHEN speed_ok = 1
             THEN miles / (duration_sec / 3600.0) ELSE 0 END)
        AS speed_mph_sum
FROM clean_trips
GROUP BY trip_date, company, zone_class;

-- @query: monthly_by_zone
SELECT
    '{month}' AS month,
    '{service}' AS service,
    company,
    pu_zone,
    COUNT(*) AS trips,
    SUM(CASE WHEN zone_class IN ('in_in', 'in_out') THEN 1 ELSE 0 END)
        AS pickup_in_cbd_trips,
    SUM(fare_ok) AS fare_trips,
    SUM(CASE WHEN fare_ok = 1 THEN fare_amount ELSE 0 END) AS fare_sum,
    SUM(CASE WHEN fare_ok = 1 THEN total_amount ELSE 0 END) AS total_sum,
    SUM(speed_ok) AS speed_trips,
    SUM(CASE WHEN speed_ok = 1 THEN miles ELSE 0 END) AS miles_sum,
    SUM(CASE WHEN speed_ok = 1 THEN duration_sec ELSE 0 END)
        AS duration_sec_sum,
    SUM(CASE WHEN speed_ok = 1
             THEN miles / (duration_sec / 3600.0) ELSE 0 END)
        AS speed_mph_sum
FROM clean_trips
-- January files keep 1-4 Jan separate via daily_by_class; for the
-- zone map we want the same 5 Jan - 30 Apr window in both years,
-- so January rollups start on the 5th in both 2024 and 2025.
WHERE NOT (EXTRACT(month FROM trip_date) = 1
           AND EXTRACT(day FROM trip_date) < 5)
GROUP BY company, pu_zone;

-- @query: monthly_by_hour_class
SELECT
    '{month}' AS month,
    '{service}' AS service,
    company,
    zone_class,
    pickup_hour,
    COUNT(*) AS trips,
    SUM(fare_ok) AS fare_trips,
    SUM(CASE WHEN fare_ok = 1 THEN fare_amount ELSE 0 END) AS fare_sum,
    SUM(CASE WHEN fare_ok = 1 THEN total_amount ELSE 0 END) AS total_sum,
    SUM(speed_ok) AS speed_trips,
    SUM(CASE WHEN speed_ok = 1 THEN miles ELSE 0 END) AS miles_sum,
    SUM(CASE WHEN speed_ok = 1 THEN duration_sec ELSE 0 END)
        AS duration_sec_sum,
    SUM(CASE WHEN speed_ok = 1
             THEN miles / (duration_sec / 3600.0) ELSE 0 END)
        AS speed_mph_sum
FROM clean_trips
WHERE NOT (EXTRACT(month FROM trip_date) = 1
           AND EXTRACT(day FROM trip_date) < 5)
GROUP BY company, zone_class, pickup_hour;
