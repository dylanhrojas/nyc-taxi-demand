CREATE DATABASE IF NOT EXISTS nyc_taxi;

-- Yellow trips: external, partitioned by month
CREATE EXTERNAL TABLE IF NOT EXISTS nyc_taxi.raw_yellow (
    vendorid               int,
    tpep_pickup_datetime   timestamp,
    tpep_dropoff_datetime  timestamp,
    passenger_count        bigint,
    trip_distance          double,
    ratecodeid             bigint,
    store_and_fwd_flag     string,
    pulocationid           int,
    dolocationid           int,
    payment_type           bigint,
    fare_amount            double,
    extra                  double,
    mta_tax                double,
    tip_amount             double,
    tolls_amount           double,
    improvement_surcharge  double,
    total_amount           double,
    congestion_surcharge   double,
    airport_fee            double,
    cbd_congestion_fee     double
)
PARTITIONED BY (month string)
STORED AS PARQUET
LOCATION 's3://<BUCKET>/raw/yellow/'
TBLPROPERTIES (
    'projection.enabled'='true',
    'projection.month.type'='enum',
    'projection.month.values'='2025-01,2025-02,2025-03,2025-04,2025-05,2025-06,2025-07,2025-08,2025-09,2025-10,2025-11,2025-12',
    'storage.location.template'='s3://<BUCKET>/raw/yellow/month=${month}/'
);

-- Zones lookup: CSV with quoted values, skipping the header
CREATE EXTERNAL TABLE IF NOT EXISTS nyc_taxi.zones (
    locationid   int,
    borough      string,
    zone         string,
    service_zone string
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES ('separatorChar'=',', 'quoteChar'='"')
LOCATION 's3://<BUCKET>/raw/zones/'
TBLPROPERTIES ('skip.header.line.count'='1');

-- Smoke test: Athena reads timestamp[us] correctly
-- Expect 12 rows, 48,722,602 rows in total, and the same min/max pickup
-- per month as table 2 of docs/schema_notes.md
SELECT
    month,
    count(*) AS n,
    min(tpep_pickup_datetime) AS min_pu,
    max(tpep_pickup_datetime) AS max_pu
FROM nyc_taxi.raw_yellow
GROUP BY month
ORDER BY month;
