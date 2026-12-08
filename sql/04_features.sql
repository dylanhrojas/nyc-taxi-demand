CREATE TABLE IF NOT EXISTS nyc_taxi.curated_hourly
WITH (
    format = 'PARQUET',
    partitioned_by = ARRAY['month_key'],
    external_location = 's3://<BUCKET>/curated/curated_hourly/'
) AS

WITH base AS (
    SELECT
        zone_id,
        hour_ts,
        pickups
    FROM nyc_taxi.hourly_base
),

features AS (
    SELECT
        zone_id,
        hour_ts,
        pickups,
        LAG(pickups, 1) OVER (PARTITION BY zone_id ORDER BY hour_ts) AS lag_1h, -- first is null
        LAG(pickups, 24) OVER (
            PARTITION BY zone_id
            ORDER BY hour_ts
        ) AS lag_24h, -- null for the first 24 rows
        LAG(pickups, 168) OVER (
            PARTITION BY zone_id
            ORDER BY hour_ts
        ) AS lag_168h, -- null for the first 168 rows
        AVG(pickups) OVER (
            PARTITION BY zone_id
            ORDER BY hour_ts
            ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING
        ) AS roll_avg_24h, -- first is null
        RANK() OVER (
            PARTITION BY hour_ts
            ORDER BY pickups DESC
        ) AS zone_rank, -- zone_rank uses same-hour pickups (target): not a model feature
        HOUR(hour_ts) AS hour_of_day,
        DAY_OF_WEEK(hour_ts) AS dow,
        DATE_FORMAT(hour_ts, '%Y-%m') AS month_key
    FROM base
)

SELECT
    zone_id,
    hour_ts,
    pickups,
    lag_1h,
    lag_24h,
    lag_168h,
    roll_avg_24h,
    zone_rank,
    hour_of_day,
    dow,
    month_key
FROM features;

-- Total rows
-- SELECT COUNT(*)
-- FROM nyc_taxi.curated_hourly;

-- 175,200


-- Duplicates in (zone_id, hour_ts)
-- SELECT
--     zone_id,
--     hour_ts,
--     COUNT(*) AS n
-- FROM nyc_taxi.curated_hourly
-- GROUP BY zone_id, hour_ts
-- HAVING COUNT(*) > 1;

-- No results

-- 20 zones with 8,760 each one
-- SELECT
--     zone_id,
--     COUNT(*) AS n
-- FROM nyc_taxi.curated_hourly
-- GROUP BY zone_id
-- HAVING COUNT(*) <> 8760;

-- No results

-- Total trips
-- SELECT SUM(pickups)
-- FROM nyc_taxi.curated_hourly;

-- 28,125,263

-- Partitions
-- SELECT
--     month_key,
--     COUNT(*) AS n
-- FROM nyc_taxi.curated_hourly
-- GROUP BY month_key
-- ORDER BY month_key;

-- 12 rows, one by month

-- Nulls in lags and roll
-- SELECT
--     COUNT_IF(lag_1h IS NULL) AS null_lag_1h,
--     COUNT_IF(lag_24h IS NULL) AS null_lag_24h,
--     COUNT_IF(lag_168h IS NULL) AS null_lag_168h,
--     COUNT_IF(roll_avg_24h IS NULL) AS null_roll
-- FROM nyc_taxi.curated_hourly;

-- 1h: 20
-- 24h: 480
-- 168h: 3,360
-- roll: 20
