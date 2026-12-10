-- What are the peak hours by zone?
WITH avg_by_zone_hour AS (
    SELECT
        ch.zone_id,
        z.zone,
        ch.hour_of_day,
        AVG(ch.pickups) AS avg_pickups
    FROM nyc_taxi.curated_hourly AS ch
    LEFT JOIN nyc_taxi.zones AS z ON ch.zone_id = z.locationid
    GROUP BY ch.zone_id, z.zone, ch.hour_of_day
),

ranking AS (
    SELECT
        zone_id,
        zone,
        hour_of_day,
        avg_pickups,
        RANK() OVER (
            PARTITION BY zone_id
            ORDER BY avg_pickups DESC, hour_of_day ASC
        ) AS hour_rank
    FROM avg_by_zone_hour
)

SELECT
    zone_id,
    zone,
    hour_of_day,
    avg_pickups,
    hour_rank
FROM ranking
WHERE hour_rank <= 3
ORDER BY zone_id, hour_rank;

-- Findings (top 20 zones)
-- 1. 18:00 is the most common peak hour (10 of 20 zones)
-- 2. All top-3 hours fall between 13:00 and 00:00
-- 3. JFK peaks later than LaGuardia Airport (top 3: 16:00, 17:00, 20:00 vs. 14:00, 15:00, 16:00)
-- 4. East Village peaks latest (top 3: 00:00, 23:00, 22:00)
-- 5. At peak hour, Midtown Center averages 514 pickups vs. 175 in Gramercy, about 2.9x as many

-- Does demand change between weekdays and weekends?
WITH trips_with_day_type AS (
    SELECT
        hour_of_day,
        pickups,
        (dow = 6 OR dow = 7) AS is_weekend
    FROM nyc_taxi.curated_hourly
)

SELECT
    hour_of_day,
    AVG(pickups) FILTER (WHERE is_weekend) AS avg_pickups_weekend,
    AVG(pickups) FILTER (WHERE NOT is_weekend) AS avg_pickups_weekday,
    AVG(pickups) FILTER (WHERE is_weekend)
    / NULLIF(AVG(pickups) FILTER (WHERE NOT is_weekend), 0) AS weekend_weekday_ratio
FROM trips_with_day_type
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- Findings (top 20 zones)
-- 1. Weekend demand is higher from 23:00 to 04:00
-- 2. Weekday demand is higher from 05:00 to 22:00
-- 3. Demand is very similar at midday (ratio 0.97 at 12:00, 0.99 at 13:00)
-- 4. The ratio peaks at 03:00 with 5.09 (weekend 60 vs. weekday 12 avg pickups)
-- and is lowest at 07:00 with 0.37 (weekend 42 vs. weekday 111)
-- 5. Both day types peak at 18:00 (weekend 239, weekday 300)

-- What share of demand do airports have, and when is it concentrated?
-- Get locationids from airports
SELECT DISTINCT
    z.locationid,
    z.zone
FROM nyc_taxi.zones AS z
INNER JOIN nyc_taxi.curated_hourly AS ch ON z.locationid = ch.zone_id
WHERE LOWER(z.zone) LIKE '%airport%';

-- 132	JFK Airport
-- 138	LaGuardia Airport

-- Newark Airport is excluded since it is in New Jersey and it is expected to have low pickups

WITH trips_with_airport_info AS (
    SELECT
        hour_of_day,
        pickups,
        CASE
            WHEN zone_id = 132 THEN 'JFK'
            WHEN zone_id = 138 THEN 'LaGuardia'
            ELSE 'No Airport'
        END AS cat_airport
    FROM nyc_taxi.curated_hourly
)

SELECT
    hour_of_day,
    AVG(pickups) FILTER (WHERE cat_airport = 'JFK') AS avg_pickups_jfk,
    AVG(pickups) FILTER (WHERE cat_airport = 'LaGuardia') AS avg_pickups_laguardia,
    CAST(SUM(pickups) FILTER (WHERE cat_airport = 'JFK') AS DOUBLE)
    / NULLIF(SUM(pickups), 0) AS jfk_total_proportion,
    CAST(SUM(pickups) FILTER (WHERE cat_airport = 'LaGuardia') AS DOUBLE)
    / NULLIF(SUM(pickups), 0) AS laguardia_total_proportion,
    CAST(SUM(pickups) FILTER (WHERE cat_airport IN ('JFK', 'LaGuardia')) AS DOUBLE)
    / NULLIF(SUM(pickups), 0) AS airport_total_proportion
FROM trips_with_airport_info
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- Findings (top 20 zones)
-- 1. JFK has more pickups than LaGuardia in 21 of 24 hours; LaGuardia leads only from
-- 09:00 to 11:00
-- 2. JFK ranges from 22 avg pickups (03:00) to 426 (16:00)
-- 3. LaGuardia ranges from 2 avg pickups (04:00) to 281 (14:00)
-- 4. Airport share is highest at 05:00 (19%) and lowest at 03:00 (5%)

-- How does tip vary by pickup time?
-- Citywide, credit card payments only
SELECT
    HOUR(tpep_pickup_datetime) AS hour_of_day,
    SUM(tip_amount) / SUM(fare_amount) AS weighted_tip_rate,
    AVG(tip_amount / fare_amount) AS avg_trip_tip_rate,
    COUNT(*) AS n_trips
FROM nyc_taxi.raw_yellow
WHERE
    payment_type = 1
    AND fare_amount > 0
    AND tpep_pickup_datetime >= TIMESTAMP '2025-01-01 00:00:00'
    AND tpep_pickup_datetime < TIMESTAMP '2026-01-01 00:00:00'
    AND tpep_dropoff_datetime >= tpep_pickup_datetime
    AND tpep_dropoff_datetime <= tpep_pickup_datetime + INTERVAL '24' HOUR
    AND fare_amount <= 500
    AND trip_distance <= 100
GROUP BY HOUR(tpep_pickup_datetime)
ORDER BY HOUR(tpep_pickup_datetime);

-- Findings
-- 1. Weighted tip rate is lowest at 05:00 (17%) and highest at 18:00 (23%),
-- which is also the time with the most trips
-- 2. Simple average tip rate is lowest at 05:00 (22%) and highest at 02:00 (36%)
-- 3. The two metrics diverge most at 02:00 (36% vs 21%)
-- 4. Weighted rate is preferred: it is less sensitive to those outlier trips, likely
-- due to trips with high tips relative to low fares

-- Which zones have the highest volatility?
WITH cv_by_zone_hour AS (
    SELECT
        ch.zone_id,
        z.zone,
        ch.hour_of_day,
        STDDEV_SAMP(ch.pickups) / NULLIF(AVG(ch.pickups), 0) AS cv_pickups
    FROM nyc_taxi.curated_hourly AS ch
    LEFT JOIN nyc_taxi.zones AS z ON ch.zone_id = z.locationid
    GROUP BY ch.zone_id, z.zone, ch.hour_of_day
)

SELECT
    zone_id,
    zone,
    AVG(cv_pickups) AS avg_cv
FROM cv_by_zone_hour
GROUP BY zone_id, zone
ORDER BY avg_cv DESC;

-- Findings (top 20 zones)
-- 1. LaGuardia is the most volatile zone (avg CV 0.74), followed by
-- East Village (0.59) and West Village (0.53)
-- 2. Times Sq/Theatre District is the most stable (0.34), followed by
-- JFK (0.37)
-- 3. The two airports sit at opposite ends: LaGuardia is first, JFK
-- is 19th of 20
-- 4. Limitation: CV still includes day-of-week differences, which are predictable


-- What is the month-by-month growth for pickups?
WITH pickups_by_month AS (
    SELECT
        month_key,
        AVG(pickups) AS avg_pickups
    FROM nyc_taxi.curated_hourly
    GROUP BY month_key
)

SELECT
    month_key,
    avg_pickups,
    LAG(avg_pickups, 1) OVER (ORDER BY month_key) AS lag_1m,
    (avg_pickups - LAG(avg_pickups, 1) OVER (ORDER BY month_key))
    / LAG(avg_pickups, 1) OVER (ORDER BY month_key) AS pct_change
FROM pickups_by_month
ORDER BY month_key;

-- Findings (top 20 zones, avg pickups per zone-hour)
-- 1. May has the highest average pickups (176)
-- 2. August has the lowest average pickups (134)
-- 3. Demand grows from February to May and in September and October;
-- it falls from June to August and in November and December
-- 4. The largest drop is in July (-12%) and the largest increase in
-- September (+25%)
