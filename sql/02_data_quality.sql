-- Count null values for key columns
SELECT
    month,
    count_if(tpep_pickup_datetime IS NULL) AS null_pu,
    count_if(tpep_dropoff_datetime IS NULL) AS null_do,
    count_if(pulocationid IS NULL) AS null_pu_id,
    count_if(fare_amount IS NULL) AS null_fa,
    count_if(passenger_count IS NULL) AS null_pc,
    count_if(cbd_congestion_fee IS NULL) AS null_cbd,
    count_if(airport_fee IS NULL) AS null_airport
FROM nyc_taxi.raw_yellow
GROUP BY month
ORDER BY month;

-- Result: 0 nulls in pickup, dropoff, pulocationid and fare_amount in all 12 months
-- null_pc and null_airport are equal in every month (15.5% to 28.1% of rows) and match
-- docs/schema_notes.md section 5.2.
-- No column is entirely null in any month, so no schema differences

-- Impossible durations
WITH durations AS (
    SELECT
        month,
        date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) AS d
    FROM nyc_taxi.raw_yellow
)

SELECT
    month,
    count_if(d <= 0) AS n_nonpositive_duration,
    count_if(d > 86400) AS n_over_24h,
    approx_percentile(d, 0.99) AS p99_seconds,
    approx_percentile(d, 0.999) AS p999_seconds,
    count(*) AS n_rows
FROM durations
GROUP BY month
ORDER BY month;

-- Result: 546,304 rows with duration <= 0 (1.12% of 48.7M); 352 rows over 24 h
-- Non-positive durations grow from 0.06% of rows in January to 1.3% to 1.6% from May on
-- p99 is 58 to 78 min and p99.9 is 99 to 129 min

-- Fees
SELECT
    month,
    payment_type,
    count_if(fare_amount < 0) AS n_negative_fare,
    count_if(fare_amount = 0) AS n_zero_fare,
    count_if(total_amount < 0) AS n_negative_total,
    count_if(total_amount = 0) AS n_zero_total,
    count(*) AS n_rows
FROM nyc_taxi.raw_yellow
GROUP BY month, payment_type
ORDER BY month, payment_type;

-- Fees by payment_type, full year (no month)
SELECT
    payment_type,
    count_if(fare_amount < 0) AS n_negative_fare,
    count_if(fare_amount = 0) AS n_zero_fare,
    count_if(total_amount < 0) AS n_negative_total,
    count_if(total_amount = 0) AS n_zero_total,
    count(*) AS n_rows
FROM nyc_taxi.raw_yellow
GROUP BY payment_type
ORDER BY payment_type;

-- Result: negative fare is 0.004% for card (1), 4.0% for cash (2), 32.5% for
-- no charge (3) and 47.0% for dispute (4). In types 3 and 4 the total is negative in nearly the
-- same rows. Type 0 (11.6M rows, the rows with null
-- passenger_count/airport_fee) has 2.05M negative fares (72% of all) but only 167k negative totals

-- payment_type 0: does total_amount equal the sum of its components?
WITH type0 AS (
    SELECT
        total_amount
        - (
            fare_amount
            + extra
            + mta_tax
            + tip_amount
            + tolls_amount
            + improvement_surcharge
            + coalesce(congestion_surcharge, 0)
            + coalesce(airport_fee, 0)
            + cbd_congestion_fee
        ) AS diff
    FROM nyc_taxi.raw_yellow
    WHERE payment_type = 0 AND fare_amount < 0
)

-- Result: payment_type 0 with negative fare (2,047,089 rows). total_amount differs from the sum
-- of its components by more than 1 cent in 1,975,086 rows (96.5%); mean difference +5.59
-- fare_amount is treated as unreliable in this group

SELECT
    count(*) AS n_rows,
    avg(diff) AS mean_diff,
    count_if(abs(diff) > 0.01) AS n_rows_diff_over_1_cent
FROM type0;

-- Control: total_amount vs sum of components, payment_type 1 with positive far
WITH type1 AS (
    SELECT
        total_amount
        - (
            fare_amount
            + extra
            + mta_tax
            + tip_amount
            + tolls_amount
            + improvement_surcharge
            + coalesce(congestion_surcharge, 0)
            + coalesce(airport_fee, 0)
            + cbd_congestion_fee
        ) AS diff
    FROM nyc_taxi.raw_yellow
    WHERE payment_type = 1 AND fare_amount > 0
)

SELECT
    count(*) AS n_rows,
    avg(diff) AS mean_diff,
    count_if(abs(diff) > 0.01) AS n_rows_diff_over_1_cent
FROM type1;

-- Result: card trips with positive fare (31,052,331 rows). total_amount differs from the sum
-- of its components by more than 1 cent in 6,237,162 rows (20.1%); mean difference -0.59

-- Raw rows: payment_type 0 with negative fare_amount (sample)
SELECT
    month,
    tpep_pickup_datetime,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    congestion_surcharge,
    airport_fee,
    cbd_congestion_fee,
    total_amount
FROM nyc_taxi.raw_yellow
WHERE
    payment_type = 0
    AND fare_amount < 0
    AND month = '2025-11'
ORDER BY month
LIMIT 20;

-- Result (sample of 20, all from 2025-11-01 between 00:01 and 00:54, so not representative):
-- total_amount keeps the sign of fare_amount.
-- 16 rows fit total = fare + mta_tax + improvement_surcharge + cbd fee + 2.50, while
-- congestion_surcharge is null.
-- 2 rows match the plain sum of components and 2 rows fit neither pattern

-- Pickups outside the file's month: previous, next, far
WITH trips AS (
    SELECT
        month,
        tpep_pickup_datetime AS pu,
        date_parse(month || '-01', '%Y-%m-%d') AS month_start
    FROM nyc_taxi.raw_yellow
)

SELECT
    month,
    count_if(pu < month_start AND pu >= month_start - INTERVAL '1' MONTH) AS n_prev_month,
    count_if(pu >= month_start + INTERVAL '1' MONTH AND pu < month_start + INTERVAL '2' MONTH)
        AS n_next_month,
    count_if(pu < month_start - INTERVAL '1' MONTH OR pu >= month_start + INTERVAL '2' MONTH)
        AS n_far,
    count_if(pu < TIMESTAMP '2025-01-01 00:00:00' OR pu >= TIMESTAMP '2026-01-01 00:00:00')
        AS n_outside_2025
FROM trips
GROUP BY month
ORDER BY month;

-- Result: 214 rows in total (191 previous month, 15 next month, 8 far), about 0.0004% of
-- 48.7M. n_outside_2025 = 29 (21 from Dec 2024 in the Jan file, 8 from 2007 to 2009)

-- Min and max pickup of the rows outside 2025, by month
WITH trips AS (
    SELECT
        month,
        tpep_pickup_datetime AS pu
    FROM nyc_taxi.raw_yellow
)

SELECT
    month,
    min(pu) AS min_pickup,
    max(pu) AS max_pickup
FROM trips
WHERE pu < TIMESTAMP '2025-01-01 00:00:00' OR pu >= TIMESTAMP '2026-01-01 00:00:00'
GROUP BY month
ORDER BY month;

-- Result: 29 rows outside 2025, all before 2025 (none in 2026). The 21 in the Jan file are
-- all from 2024-12-31 20:47 to 23:56. The other 8 cluster around 2009-01-01 (one is from
-- 2007-12-05). Matches n_out_of_range = 29

-- global fare_amount & trip_distance percentiles
SELECT
    approx_percentile(fare_amount, 0.99) AS p99_fare_amount,
    approx_percentile(fare_amount, 0.999) AS p999_fare_amount,
    max(fare_amount) AS max_fare_amount,
    approx_percentile(trip_distance, 0.99) AS p99_trip_distance,
    approx_percentile(trip_distance, 0.999) AS p999_trip_distance,
    max(trip_distance) AS max_trip_distance
FROM nyc_taxi.raw_yellow;

-- Result: fare p99 = $78.30, p99.9 = $146.28, max = $863,372.12
-- Distance p99 = 19.6 mi, p99.9 = 30.3 mi, max = 397,994 mi

-- Duplicated trips
WITH dup_groups AS (
    SELECT
        count(*) AS n,
        count(DISTINCT month) AS n_months
    FROM nyc_taxi.raw_yellow
    GROUP BY tpep_pickup_datetime, tpep_dropoff_datetime, pulocationid, dolocationid, total_amount
    HAVING count(*) > 1
)

SELECT
    count(*) AS n_duplicate_groups,
    sum(n - 1) AS n_extra_rows,
    count_if(n_months > 1) AS n_groups_across_files,
    sum(if(n_months > 1, n - 1, 0)) AS n_extra_rows_across_files
FROM dup_groups;

-- Result: 13 duplicate groups, 13 extra rows (0.00003% of 48.7M), all inside a single file
-- 0 groups across files, so the boundary rows in neighbouring files are not duplicated

-- Location IDs in trips vs zones lookup
SELECT
    min(ry.pulocationid) AS min_pulocationid,
    max(ry.pulocationid) AS max_pulocationid,
    min(ry.dolocationid) AS min_dolocationid,
    max(ry.dolocationid) AS max_dolocationid,
    count_if(z1.locationid IS NULL) AS n_no_match_pu,
    count_if(z2.locationid IS NULL) AS n_no_match_do,
    count(*) AS n_rows -- Expect 48,722,602
FROM nyc_taxi.raw_yellow AS ry
LEFT JOIN nyc_taxi.zones AS z1 ON ry.pulocationid = try_cast(z1.locationid AS integer)
LEFT JOIN nyc_taxi.zones AS z2 ON ry.dolocationid = try_cast(z2.locationid AS integer);

-- Result: pickup and dropoff IDs range from 1 to 265; 0 trips without a match in zones
-- n_rows = 48,722,602

-- Zones lookup: row count and unique IDs
SELECT
    count(*) AS n_rows,
    count(DISTINCT locationid) AS n_unique_locationids
FROM nyc_taxi.zones;

-- Result: 265 rows and 265 unique locationids; the header was skipped and there are
-- no duplicate IDs

-- Rows removed by each cleaning rule, and by all rules combined
WITH flags AS (
    SELECT
        tpep_pickup_datetime < TIMESTAMP '2025-01-01 00:00:00'
        OR tpep_pickup_datetime >= TIMESTAMP '2026-01-01 00:00:00' AS out_of_range,

        date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) < 0
        OR date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) > 86400 AS bad_duration,

        fare_amount > 500 AS fare_over_cap,
        trip_distance > 100 AS distance_over_cap,

        date_diff('second', tpep_pickup_datetime, tpep_dropoff_datetime) = 0 AS zero_duration,
        trip_distance <= 0 AS nonpositive_distance,
        fare_amount <= 0 AS nonpositive_fare
    FROM nyc_taxi.raw_yellow
)

SELECT
    count(*) AS n_rows,
    count_if(out_of_range) AS n_out_of_range,
    count_if(bad_duration) AS n_bad_duration,
    count_if(fare_over_cap) AS n_fare_over_cap,
    count_if(distance_over_cap) AS n_distance_over_cap,
    count_if(out_of_range OR bad_duration OR fare_over_cap OR distance_over_cap)
        AS n_removed_decided,
    count_if(zero_duration) AS n_zero_duration,
    count_if(nonpositive_distance) AS n_nonpositive_distance,
    count_if(nonpositive_fare) AS n_nonpositive_fare
FROM flags;

-- Result: rules decided remove 6,127 rows (0.013% of 48.7M): 29 out of range, 2,587 bad
-- duration (2,235 negative + 352 over 24 h), 844 fare over $500, 2,870 distance over 100 mi
-- (203 rows meet more than one rule).
-- Candidates not applied: zero duration 544,069 (1.12%), distance <= 0 1,402,958 (2.88%),
-- fare <= 0 2,870,234 (5.89%).
