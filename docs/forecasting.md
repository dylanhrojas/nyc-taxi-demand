# Forecasting

## Rules

- Forecast horizon: 24h
- Origin: each day at 00:00
- Available data: Only before origin
- Lag rules: No lags lower than 24h. Moving averages must also finish before origin

## Folds

- Expanding-window backtest, never a random split
- All dates are in 2025
- The model is trained once per fold
- Each test month is forecast one day at a time, using the data available at that day's origin

| Fold | Training            | Test      |
|------|---------------------|-----------|
| 1    | January – August    | September |
| 2    | January – September | October   |
| 3    | January – October   | November  |
| 4    | January – November  | December  |

## Features

**General rule:** Features can only use `pickups` with `hour_ts` prior to 00:00 of day D (origin). A feature using data from the same hour as, or hours after, origin is data leakage.

### Allowed

| Column | Reason |
|---|---|
| `lag_24h` | Same hour the previous day, before the origin |
| `lag_168h` | Same hour the previous week, before the origin |
| `hour_of_day` | Derived from `hour_ts`, known in advance |
| `dow` | Derived from `hour_ts` |
| `month` | Derived from `hour_ts` |
| `zone_id` | Used as a categorical variable, not numeric |

### Forbidden

| Column | Reason |
|---|---|
| `lag_1h` | For any row after 00:00, the previous hour falls after the origin and is not known yet |
| `zone_rank` | Uses same-hour pickups, which is the target |
| `pickups` | It is the target, not a feature |

### To rebuild

| Column | Problem |
|---|---|
| `roll_avg_24h` | Ends at the previous hour (`1 PRECEDING`), so for any row after 00:00 its window includes data after the origin |

### New features

| Feature | Definition |
|---|---|
| `mean_prev_day` | Mean of `pickups` for the whole previous day (D-1, 00:00 to 23:00), per zone. All 24 rows of day D get the same value |
| `mean_7d_same_hour` | Mean of `pickups` at the same hour over the previous 7 days, per zone. The shortest lag is 24h, so it is allowed |
| `is_holiday` | 1 if the date is a US federal holiday |
| `is_holiday_adjacent` | 1 if the day before or after is a US federal holiday |

All windows are computed per zone and end before the origin.

## Time zone and DST

`hour_ts` is New York local wall-clock time, with no time zone. Every zone has exactly 24 rows per day.

Two DST hours are anomalous (all zones summed):

| Date and hour | Pickups | Same hour previous Sunday | Cause |
|---|---|---|---|
| 2025-03-09 02:00 | 0 | 2,104 | Spring forward: the hour does not exist |
| 2025-11-02 01:00 | 4,731 | 3,301 | Fall back: the hour happens twice and both are summed |

Lags count rows, not clock time, so they are off by one hour around these days. The two rows are kept as they are: 2 days out of 365.
