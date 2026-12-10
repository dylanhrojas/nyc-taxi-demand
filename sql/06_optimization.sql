-- Benchmark tables
-- CSV
CREATE TABLE nyc_taxi.bench_csv
WITH (
    format = 'TEXTFILE',
    field_delimiter = ',',
    write_compression = 'NONE',
    external_location = 's3://<BUCKET>/benchmark/csv/'
) AS

SELECT
    vendorid,
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    passenger_count,
    trip_distance,
    ratecodeid,
    store_and_fwd_flag,
    pulocationid,
    dolocationid,
    payment_type,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    total_amount,
    congestion_surcharge,
    airport_fee,
    cbd_congestion_fee,
    month
FROM nyc_taxi.raw_yellow;

-- Parquet
CREATE TABLE nyc_taxi.bench_parquet
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    external_location = 's3://<BUCKET>/benchmark/parquet/'
) AS

SELECT
    vendorid,
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    passenger_count,
    trip_distance,
    ratecodeid,
    store_and_fwd_flag,
    pulocationid,
    dolocationid,
    payment_type,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    total_amount,
    congestion_surcharge,
    airport_fee,
    cbd_congestion_fee,
    month
FROM nyc_taxi.raw_yellow;

-- Parquet with partition
CREATE TABLE nyc_taxi.bench_parquet_part
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    partitioned_by = ARRAY['month'],
    external_location = 's3://<BUCKET>/benchmark/parquet_part/'
) AS

SELECT
    vendorid,
    tpep_pickup_datetime,
    tpep_dropoff_datetime,
    passenger_count,
    trip_distance,
    ratecodeid,
    store_and_fwd_flag,
    pulocationid,
    dolocationid,
    payment_type,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    improvement_surcharge,
    total_amount,
    congestion_surcharge,
    airport_fee,
    cbd_congestion_fee,
    month
FROM nyc_taxi.raw_yellow;

-- Queries: trips and average fare by pickup zone for June 2025
-- All queries are executed thrice
SELECT
    pulocationid,
    COUNT(*) AS n_trips,
    AVG(fare_amount) AS avg_fare_amount
FROM nyc_taxi.bench_csv
WHERE month = '2025-06'
GROUP BY pulocationid
ORDER BY n_trips DESC, pulocationid ASC;

-- 1. 3.254s, 5.21 GB
-- 2. 1.362s, 5.21 GB
-- 3. 1.712s, 5.21 GB

SELECT
    pulocationid,
    COUNT(*) AS n_trips,
    AVG(fare_amount) AS avg_fare_amount
FROM nyc_taxi.bench_parquet
WHERE month = '2025-06'
GROUP BY pulocationid
ORDER BY n_trips DESC, pulocationid ASC;

-- 1. 1.626s, 130.14 MB
-- 2. 1.062s, 130.14 MB
-- 3. 1.262s, 130.14 MB

SELECT
    pulocationid,
    COUNT(*) AS n_trips,
    AVG(fare_amount) AS avg_fare_amount
FROM nyc_taxi.bench_parquet_part
WHERE month = '2025-06'
GROUP BY pulocationid
ORDER BY n_trips DESC, pulocationid ASC;

-- 1. 0.781s, 11.18 MB
-- 2. 0.731s, 11.18 MB
-- 3. 0.855s, 11.18 MB
