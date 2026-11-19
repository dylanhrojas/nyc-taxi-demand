# SQL checks

## Cleaning rules

| Rule | Condition kept | Rows removed | % of rows | Why |
|---|---|---:|---:|---|
| Pickup date | `2025-01-01 <= pickup < 2026-01-01` | 29 | 0.00006% | Dates from 2007 to 2009, or from Dec 2024 (outside the project range) |
| Duration | `0 <= duration <= 24 h` | 2,587 | 0.005% | 2,235 negative (dropoff before pickup) and 352 over 24 h |
| Fare cap | `fare_amount <= 500` | 844 | 0.002% | About 3.4x the p99.9 ($146.28) |
| Distance cap | `trip_distance <= 100` | 2,870 | 0.006% | About 3.3x the p99.9 (30.3 mi) |
| **All rules combined** | | **6,127** | **0.013%** | 203 rows meet more than one rule |

## Check Nulls

- **Result:** 0 nulls in pickup, dropoff, `pulocationid` and `fare_amount` in all 12 months. `passenger_count` and `airport_fee` are null in 15.5% to 28.1% of rows
of each month, always together, and match exactly with `payment_type = 0`.
- **Decision:** Don't drop for nulls.

## Month Schema

- No completely null columns in any month.

## Durations

- **Result:** 546,304 rows with duration <= 0 (544,069 zeros and 2,235 negatives, 1.12%); 352 rows over 24 h; p99 = 58 to 78 min, p99.9 = 99 to 129 min. Zero durations grow from 0.06% in January to 1.3% to 1.6% from May on.
- **Decision:** Delete negative durations and > 24 h; zeros don't get filtered.

## Fees

- **Result:** negative fare is 0.004% for card (1), 4.0% for cash (2), 32.5% for no charge (3) and 47.0% for dispute (4). Type 0 has 2.05M negative fares (72% of all) but only 167k negative totals.
- **Decision:** Do not filter on the sign of the fare in the demand table.

## Payment_type = 0

- **Result:** `payment_type` 0 with negative fare (2,047,089 rows). `total_amount` differs from the sum of its components by more than 1 cent in 1,975,086 rows (96.5%)
- **Decision:** `fare_amount` unreliable in this group.

## Pickups outside month

- **Result:** 214 rows in total (191 previous month, 15 next month, 8 far).
- **Decision:** Filter by date range, not by month.

## Outside 2025

- **Result:** 29 (21 from Dec 2024 in the Jan file, 8 from 2007 to 2009). No 2026.
- **Decision:** Delete rows.

## Percentiles

- **Result:** fare p99 = $78.30, p99.9 = $146.28, max = $863,372.12. Distance p99 = 19.6 mi, p99.9 = 30.3 mi, max = 397,994 mi
- **Decision:** Fare cap of $500 and distance cap of 100 miles (conservative thresholds).

## Duplicates

- **Result:** 13 duplicate groups, 13 extra rows (0.00003% of 48.7M). 0 groups across files.
- **Decision:** Do not deduplicate.

## Zones

- **Result:** 265 rows and 265 unique `locationid`s.
- **Decision:** Safe match. Exclude 264, 265 (N/A).
