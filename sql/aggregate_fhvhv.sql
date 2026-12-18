-- Aggregate one month of High-Volume FHV (Uber/Lyft) Parquet into
-- daily cells. Placeholders filled by src/download_and_aggregate.py:
--   {file}    local path to fhvhv_tripdata_YYYY-MM.parquet
--   {month}   'YYYY-MM' the file is supposed to contain
--   {cbd_fee} cbd_congestion_fee in 2025+ files, literal 0 before
--
-- Company comes from hvfhs_license_num (TLC data dictionary):
--   HV0003 = Uber, HV0005 = Lyft (HV0002 Juno / HV0004 Via are
--   historical; anything else is grouped as 'Other HVFHV').
--
-- Money definitions, kept comparable with Yellow:
--   fare  = base_passenger_fare (before tolls/tips/taxes/fees)
--   total = base_passenger_fare + tolls + bcf + sales_tax
--           + congestion_surcharge + airport_fee + tips + cbd fee
--           (what the passenger paid, as reported)
--
-- Cleaning rules mirror aggregate_yellow.sql: pickup inside the
-- file month, real zones 1-263, fare 0-500 for fare averages,
-- speed from trip_miles/trip_time with 0.1-100 miles, 1 min - 4 h,
-- implied speed 1-70 mph.

CREATE OR REPLACE TEMP VIEW clean_trips AS
WITH trips AS (
    SELECT
        CAST(pickup_datetime AS DATE) AS trip_date,
        EXTRACT(hour FROM pickup_datetime) AS pickup_hour,
        CASE hvfhs_license_num
            WHEN 'HV0003' THEN 'Uber'
            WHEN 'HV0005' THEN 'Lyft'
            ELSE 'Other HVFHV'
        END AS company,
        CASE
            WHEN PULocationID IN (SELECT location_id FROM cbd_zones)
             AND DOLocationID IN (SELECT location_id FROM cbd_zones)
                THEN 'in_in'
            WHEN PULocationID IN (SELECT location_id FROM cbd_zones)
                THEN 'in_out'
            WHEN DOLocationID IN (SELECT location_id FROM cbd_zones)
                THEN 'out_in'
            ELSE 'out_out'
        END AS zone_class,
        PULocationID AS pu_zone,
        base_passenger_fare AS fare_amount,
        base_passenger_fare + tolls + bcf + sales_tax
            + congestion_surcharge + airport_fee + tips + {cbd_fee}
            AS total_amount,
        tips AS tip_amount,
        congestion_surcharge,
        {cbd_fee} AS cbd_fee,
        trip_miles AS miles,
        trip_time AS duration_sec
    FROM read_parquet('{file}')
    WHERE CAST(pickup_datetime AS DATE) >= DATE '{month}-01'
      AND CAST(pickup_datetime AS DATE)
              <  DATE '{month}-01' + INTERVAL 1 MONTH
      AND PULocationID BETWEEN 1 AND 263
      AND DOLocationID BETWEEN 1 AND 263
),
clean AS (
    SELECT *,
        CASE WHEN fare_amount > 0 AND fare_amount <= 500
             THEN 1 ELSE 0 END AS fare_ok,
        CASE WHEN miles BETWEEN 0.1 AND 100
              AND duration_sec BETWEEN 60 AND 14400
              AND miles / (duration_sec / 3600.0) BETWEEN 1 AND 70
             THEN 1 ELSE 0 END AS speed_ok
    FROM trips
)
SELECT * FROM clean;
