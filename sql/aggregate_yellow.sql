-- Aggregate one month of Yellow taxi Parquet into daily cells.
-- Placeholders filled by src/download_and_aggregate.py:
--   {file}  local path to yellow_tripdata_YYYY-MM.parquet
--   {month} 'YYYY-MM' the file is supposed to contain
--
-- Cleaning rules (documented, applied identically in 2024 and 2025):
--   * pickup timestamp must fall inside the file month;
--   * pickup/dropoff LocationID must be a real zone (1-263);
--     264/265 are "unknown" in the TLC lookup and are dropped;
--   * fare/total averages use trips with 0 < fare_amount <= 500;
--   * speed uses trips with 0.1-100 miles, 1 min - 4 h duration and
--     implied speed 1-70 mph (timestamps are meter times, so very
--     short/long records produce nonsense speeds).
-- Trip counts use every trip passing the timestamp + zone rules.
-- cbd_congestion_fee only exists in 2025+ files; the Python script
-- substitutes 0 for it in 2024 via the {cbd_fee} placeholder.

CREATE OR REPLACE TEMP VIEW clean_trips AS
WITH trips AS (
    SELECT
        CAST(tpep_pickup_datetime AS DATE) AS trip_date,
        EXTRACT(hour FROM tpep_pickup_datetime) AS pickup_hour,
        'Yellow taxi' AS company,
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
        fare_amount,
        total_amount,
        tip_amount,
        congestion_surcharge,
        {cbd_fee} AS cbd_fee,
        trip_distance AS miles,
        epoch(tpep_dropoff_datetime) - epoch(tpep_pickup_datetime)
            AS duration_sec
    FROM read_parquet('{file}')
    WHERE CAST(tpep_pickup_datetime AS DATE)
              >= DATE '{month}-01'
      AND CAST(tpep_pickup_datetime AS DATE)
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
