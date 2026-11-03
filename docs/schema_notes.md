# Schema notes: TLC yellow taxi, Jan to Dec 2025

## 1. Method

- Parquet footers read over HTTP with fsspec and pyarrow; no row data was read.
- Files read: 12 of 12 (status `ok`).
- Total rows: 48,722,602. Total size: 830.0 MB (791.5 MiB).
- `created_by`: parquet-cpp-arrow version 16.1.0.
- Stats per row group, combined per column.

## 2. Month summary

| Month | Size (MB) | Rows | Row groups | Pickup min | Pickup max | Bytes read | % of file |
|---|---:|---:|---:|---|---|---:|---:|
| 2025-01 | 59.2 | 3,475,226 | 4 | 2024-12-31 20:47:55 | 2025-02-01 00:00:44 | 65,536 | 0.11% |
| 2025-02 | 60.3 | 3,577,543 | 4 | 2025-01-31 22:22:53 | 2025-03-01 00:06:32 | 65,536 | 0.11% |
| 2025-03 | 70.0 | 4,145,257 | 4 | 2007-12-05 18:45:00 | 2025-04-01 00:00:17 | 65,536 | 0.09% |
| 2025-04 | 67.4 | 3,970,553 | 4 | 2025-03-31 23:45:01 | 2025-05-01 00:48:13 | 65,536 | 0.10% |
| 2025-05 | 77.8 | 4,591,845 | 5 | 2009-01-01 00:20:39 | 2025-06-01 00:04:31 | 65,536 | 0.08% |
| 2025-06 | 73.5 | 4,322,960 | 5 | 2025-05-31 22:34:26 | 2025-06-30 23:59:59 | 65,536 | 0.09% |
| 2025-07 | 66.9 | 3,898,963 | 4 | 2009-01-01 08:52:26 | 2025-07-31 23:59:59 | 65,536 | 0.10% |
| 2025-08 | 62.3 | 3,574,091 | 4 | 2009-01-01 12:52:15 | 2025-09-01 00:00:29 | 65,536 | 0.11% |
| 2025-09 | 72.4 | 4,251,015 | 5 | 2025-08-31 23:45:38 | 2025-10-01 00:00:11 | 65,536 | 0.09% |
| 2025-10 | 75.3 | 4,428,699 | 5 | 2025-09-30 22:54:51 | 2025-11-01 00:32:12 | 65,536 | 0.09% |
| 2025-11 | 71.1 | 4,181,444 | 4 | 2008-12-31 23:04:21 | 2025-11-30 23:59:59 | 65,536 | 0.09% |
| 2025-12 | 73.7 | 4,305,006 | 5 | 2025-11-30 20:48:56 | 2025-12-31 23:59:59 | 65,536 | 0.09% |

## 3. Schema across months

| # | Column | Type | Present in | Same type in all months |
|---:|---|---|---:|---|
| 1 | `VendorID` | int32 | 12/12 | yes |
| 2 | `tpep_pickup_datetime` | timestamp[us] | 12/12 | yes |
| 3 | `tpep_dropoff_datetime` | timestamp[us] | 12/12 | yes |
| 4 | `passenger_count` | int64 | 12/12 | yes |
| 5 | `trip_distance` | double | 12/12 | yes |
| 6 | `RatecodeID` | int64 | 12/12 | yes |
| 7 | `store_and_fwd_flag` | large_string | 12/12 | yes |
| 8 | `PULocationID` | int32 | 12/12 | yes |
| 9 | `DOLocationID` | int32 | 12/12 | yes |
| 10 | `payment_type` | int64 | 12/12 | yes |
| 11 | `fare_amount` | double | 12/12 | yes |
| 12 | `extra` | double | 12/12 | yes |
| 13 | `mta_tax` | double | 12/12 | yes |
| 14 | `tip_amount` | double | 12/12 | yes |
| 15 | `tolls_amount` | double | 12/12 | yes |
| 16 | `improvement_surcharge` | double | 12/12 | yes |
| 17 | `total_amount` | double | 12/12 | yes |
| 18 | `congestion_surcharge` | double | 12/12 | yes |
| 19 | `Airport_fee` | double | 12/12 | yes |
| 20 | `cbd_congestion_fee` | double | 12/12 | yes |

- Columns found in any month: 20.
- Columns missing in some months or with a type change: none.
- Column order identical in all months: yes.

## 4. Date ranges (pickup and dropoff vs the file's month)

| Month | Pickup min | Pickup max | Pickup check | Dropoff min | Dropoff max | Dropoff check |
|---|---|---|---|---|---|---|
| 2025-01 | 2024-12-31 20:47:55 | 2025-02-01 00:00:44 | before month, after month | 2024-12-18 07:52:40 | 2025-02-01 23:44:11 | before month, after month |
| 2025-02 | 2025-01-31 22:22:53 | 2025-03-01 00:06:32 | before month, after month | 2025-01-31 22:30:00 | 2025-03-01 23:13:42 | before month, after month |
| 2025-03 | 2007-12-05 18:45:00 | 2025-04-01 00:00:17 | before month, after month | 2007-12-05 19:02:00 | 2025-04-03 14:07:50 | before month, after month |
| 2025-04 | 2025-03-31 23:45:01 | 2025-05-01 00:48:13 | before month, after month | 2025-03-31 23:54:54 | 2025-05-01 21:42:14 | before month, after month |
| 2025-05 | 2009-01-01 00:20:39 | 2025-06-01 00:04:31 | before month, after month | 2009-01-01 00:20:49 | 2025-06-04 11:17:10 | before month, after month |
| 2025-06 | 2025-05-31 22:34:26 | 2025-06-30 23:59:59 | before month | 2025-05-31 22:43:36 | 2025-07-01 22:36:42 | before month, after month |
| 2025-07 | 2009-01-01 08:52:26 | 2025-07-31 23:59:59 | before month | 2009-01-01 10:00:26 | 2025-08-03 17:03:02 | before month, after month |
| 2025-08 | 2009-01-01 12:52:15 | 2025-09-01 00:00:29 | before month, after month | 2009-01-01 13:12:15 | 2025-09-02 08:17:29 | before month, after month |
| 2025-09 | 2025-08-31 23:45:38 | 2025-10-01 00:00:11 | before month, after month | 2025-08-31 23:46:43 | 2025-10-03 14:49:31 | before month, after month |
| 2025-10 | 2025-09-30 22:54:51 | 2025-11-01 00:32:12 | before month, after month | 2025-09-30 23:04:41 | 2025-11-03 09:38:20 | before month, after month |
| 2025-11 | 2008-12-31 23:04:21 | 2025-11-30 23:59:59 | before month | 2008-12-31 23:32:25 | 2025-12-01 21:41:00 | before month, after month |
| 2025-12 | 2025-11-30 20:48:56 | 2025-12-31 23:59:59 | before month | 2025-11-30 20:57:48 | 2026-01-05 13:00:34 | before month, after month |

The footer gives only min and max, so it cannot say how many rows fall outside the month. That count comes from SQL.

## 5. Value ranges and nulls

### 5.1 Amounts and distance

| Month | fare_amount min | fare_amount max | total_amount min | total_amount max | trip_distance min | trip_distance max |
|---|---:|---:|---:|---:|---:|---:|
| 2025-01 | -900.0 | 863372.12 | -901.0 | 863380.37 | -0.0 | 276423.57 |
| 2025-02 | -1807.6 | 132531.36 | -1832.85 | 132555.41 | -0.0 | 228782.51 |
| 2025-03 | -999.0 | 46263.88 | -1000.0 | 46269.44 | -0.0 | 320136.29 |
| 2025-04 | -1777.5 | 1777.5 | -1793.37 | 1793.37 | -0.0 | 386088.43 |
| 2025-05 | -998.0 | 1583.6 | -1147.17 | 1614.29 | -0.0 | 263103.98 |
| 2025-06 | -990.0 | 325478.05 | -994.25 | 325528.45 | -0.0 | 261262.39 |
| 2025-07 | -1591.3 | 2495.0 | -1634.75 | 5297.87 | -0.0 | 397994.37 |
| 2025-08 | -1143.3 | 2092.5 | -1151.23 | 2123.44 | -0.0 | 274082.38 |
| 2025-09 | -998.0 | 323800.27 | -1002.25 | 323820.17 | -0.0 | 318608.57 |
| 2025-10 | -800.0 | 1071.9 | -801.0 | 1104.59 | -0.0 | 276333.48 |
| 2025-11 | -1508.7 | 1508.7 | -1514.45 | 1514.45 | -0.0 | 256067.65 |
| 2025-12 | -1377.1 | 2157.6 | -1382.85 | 2162.35 | -0.0 | 322576.17 |

- Amount columns with a negative minimum in every month: `fare_amount`, `extra`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `total_amount`, `congestion_surcharge`, `Airport_fee`, `cbd_congestion_fee`.
- `PULocationID` range: 1 to 265 (lookup table: 1 to 265).
- `DOLocationID` range: 1 to 265.
- `payment_type` values range: 0 to 5.

### 5.2 Nulls

Columns with any nulls: `passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge`, `Airport_fee`. All other columns have 0 nulls in every month.

| Month | Rows | `passenger_count` | `RatecodeID` | `store_and_fwd_flag` | `congestion_surcharge` | `Airport_fee` | % of rows | Same count in all? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 2025-01 | 3,475,226 | 540,149 | 540,149 | 540,149 | 540,149 | 540,149 | 15.5% | yes |
| 2025-02 | 3,577,543 | 806,937 | 806,937 | 806,937 | 806,937 | 806,937 | 22.6% | yes |
| 2025-03 | 4,145,257 | 916,663 | 916,663 | 916,663 | 916,663 | 916,663 | 22.1% | yes |
| 2025-04 | 3,970,553 | 745,730 | 745,730 | 745,730 | 745,730 | 745,730 | 18.8% | yes |
| 2025-05 | 4,591,845 | 1,196,176 | 1,196,176 | 1,196,176 | 1,196,176 | 1,196,176 | 26.1% | yes |
| 2025-06 | 4,322,960 | 1,212,946 | 1,212,946 | 1,212,946 | 1,212,946 | 1,212,946 | 28.1% | yes |
| 2025-07 | 3,898,963 | 1,038,755 | 1,038,755 | 1,038,755 | 1,038,755 | 1,038,755 | 26.6% | yes |
| 2025-08 | 3,574,091 | 886,234 | 886,234 | 886,234 | 886,234 | 886,234 | 24.8% | yes |
| 2025-09 | 4,251,015 | 1,067,195 | 1,067,195 | 1,067,195 | 1,067,195 | 1,067,195 | 25.1% | yes |
| 2025-10 | 4,428,699 | 990,887 | 990,887 | 990,887 | 990,887 | 990,887 | 22.4% | yes |
| 2025-11 | 4,181,444 | 1,014,740 | 1,014,740 | 1,014,740 | 1,014,740 | 1,014,740 | 24.3% | yes |
| 2025-12 | 4,305,006 | 1,195,482 | 1,195,482 | 1,195,482 | 1,195,482 | 1,195,482 | 27.8% | yes |

### 5.3 Incomplete stats

45 (month, column) pairs have `complete = false`, meaning some row groups had no min/max. Columns affected: `Airport_fee`, `RatecodeID`, `congestion_surcharge`, `passenger_count`, `store_and_fwd_flag`. Months affected: 2025-01, 2025-02, 2025-05, 2025-06, 2025-07, 2025-08, 2025-09, 2025-10, 2025-12. Months with all stats complete: 2025-03, 2025-04, 2025-11.

### 5.4 Open points about the read

- `bytes_fetched` is 65,536 for every file. This is expected: the footer sits at the end of the file, so the read starts 64 KB from the end and the 5 MB `block_size` read-ahead is clamped at the file size.
- `pct_of_file` is bytes_fetched / file size as a percent: 0.08% to 0.11% (the "% of file" column in section 2). An earlier version of the script divided by `block_size` and stored 0.01; this is fixed and `schema_raw.json` was regenerated.

## 6. Decisions

### Column names in the Athena table

The names from files will be kept. Athena will lowercase them. They will be renamed to lowercase snake_case in the CTAs (e.g. `vendor_id`, `ratecode_id`).

### Column types in the DDL

| Column | Observed type | Athena type | Keep / drop |
|---|---|---|---|
| `VendorID` | int32 | int | drop |
| `tpep_pickup_datetime` | timestamp[us] | timestamp | keep |
| `tpep_dropoff_datetime` | timestamp[us] | timestamp | keep |
| `passenger_count` | int64 | bigint | drop |
| `trip_distance` | double | double | keep |
| `RatecodeID` | int64 | bigint | drop |
| `store_and_fwd_flag` | large_string | string | drop |
| `PULocationID` | int32 | int | keep |
| `DOLocationID` | int32 | int | keep |
| `payment_type` | int64 | bigint | keep |
| `fare_amount` | double | double | keep |
| `extra` | double | double | drop |
| `mta_tax` | double | double | drop |
| `tip_amount` | double | double | keep |
| `tolls_amount` | double | double | drop |
| `improvement_surcharge` | double | double | drop |
| `total_amount` | double | double | keep |
| `congestion_surcharge` | double | double | drop |
| `Airport_fee` | double | double | drop |
| `cbd_congestion_fee` | double | double | drop |

### Pickup dates outside the year

Only rows with pickup in 2025-01-01 to 2025-12-31 (pickup >= 2025-01-01 and < 2026-01-01) will be kept. This will omit 2007 and 2009 rows, late-2024 rows.  

### Dropoff before pickup / impossible durations

Rows where dropoff <= pickup will be dropped. Any trip with a duration greater than 0 is kept. The maximum duration will be 24 hours. 

### Negative or extreme amounts

- Drop rows with fare_amount < 0
- Drop rows with total_amount < 0
- Cap fare_amount at: $500 (starting point, check 99.9th percentile in SQL)
- Cap trip_distance at (miles): 100 (starting point, check 99.9th percentile in SQL)
- Drop rows with trip_distance < 0

### Nulls in passenger_count, RatecodeID, store_and_fwd_flag, congestion_surcharge, Airport_fee

Keep all rows. The five columns are dropped from the curated layer (see D2), so their nulls have no effect.

### Zone IDs

Exclude rows where `PULocationID` is 264 or 265 (Unknown, Outside of NYC). Keep the airports (1, 132, 138) and all other zones.

### Other columns to drop from the curated data

- VendorID
- passenger_count
- RatecodeID
- store_and_fwd_flag
- extra
- mta_tax
- tolls_amount
- improvement_surcharge
- congestion_surcharge
- Airport_fee
- cbd_congestion_fee

(See D2).
