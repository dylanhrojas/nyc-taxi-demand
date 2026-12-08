-- Top 20 pickup zones
-- SELECT
--     ry.pulocationid,
--     z.zone,
--     z.borough,
--     count(*) AS n
-- FROM nyc_taxi.raw_yellow AS ry
-- INNER JOIN nyc_taxi.zones AS z ON ry.pulocationid = z.locationid
-- WHERE
--     ry.pulocationid NOT IN (264, 265)
--     AND ry.tpep_pickup_datetime >= TIMESTAMP '2025-01-01'
--     AND ry.tpep_pickup_datetime < TIMESTAMP '2026-01-01'
-- GROUP BY ry.pulocationid, z.zone, z.borough
-- ORDER BY n DESC
-- LIMIT 20;

CREATE TABLE nyc_taxi.hourly_base
WITH (
    format = 'PARQUET',
    external_location = 's3://<BUCKET>/curated/hourly_base/'
) AS

WITH top_zones AS (
    SELECT zone_id
    FROM (
        VALUES
        (237), (161), (132), (236), (186), (230), (162), (142), (170), (234),
        (138), (68), (163), (79), (239), (48), (249), (164), (141), (107)
    ) AS t (zone_id)
),

calendar AS (
    SELECT u.hour_ts
    FROM UNNEST(
        SEQUENCE(
            TIMESTAMP '2025-01-01 00:00:00',
            TIMESTAMP '2025-12-31 23:00:00',
            INTERVAL '1' HOUR
        )
    ) AS u (hour_ts)
),

grid AS (
    SELECT
        tz.zone_id,
        c.hour_ts
    FROM top_zones AS tz
    CROSS JOIN calendar AS c
),

clean AS (
    SELECT
        pulocationid AS zone_id,
        DATE_TRUNC('hour', tpep_pickup_datetime) AS hour_ts
    FROM nyc_taxi.raw_yellow
    WHERE
        tpep_pickup_datetime >= TIMESTAMP '2025-01-01 00:00:00'
        AND tpep_pickup_datetime < TIMESTAMP '2026-01-01 00:00:00'
        AND tpep_dropoff_datetime >= tpep_pickup_datetime
        AND tpep_dropoff_datetime <= tpep_pickup_datetime + INTERVAL '24' HOUR
        AND fare_amount <= 500
        AND trip_distance <= 100
        AND pulocationid IN (SELECT tz.zone_id FROM top_zones AS tz)
),

hourly AS (
    SELECT
        zone_id,
        hour_ts,
        COUNT(*) AS pickups
    FROM clean
    GROUP BY zone_id, hour_ts
)

SELECT
    g.zone_id,
    CAST(g.hour_ts AS TIMESTAMP(3)) AS hour_ts,
    COALESCE(h.pickups, 0) AS pickups
FROM grid AS g
LEFT JOIN hourly AS h
    ON g.zone_id = h.zone_id AND g.hour_ts = h.hour_ts
ORDER BY g.zone_id, g.hour_ts;

-- SELECT
--     COUNT(*) AS n_rows,
--     COUNT(DISTINCT g.zone_id) AS n_zones,
--     COUNT_IF(COALESCE(h.pickups, 0) = 0) AS n_zero_hours,
--     SUM(COALESCE(h.pickups, 0)) AS total_pickups
-- FROM grid AS g
-- LEFT JOIN hourly AS h
--     ON g.zone_id = h.zone_id AND g.hour_ts = h.hour_ts;

-- n_rows = 175,200
-- n_zones = 20
-- n_zero_hours = 749
-- total_pickups = 28,125,263
