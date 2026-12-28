# Error analysis

Analysis of the rolling-origin backtest (test months Sep to Dec 2025, 20 zones, hourly)
for seasonal naive, last-24h average and LightGBM. Predictions are collected with
`scripts/collect_predictions.py`, and the tables come from `scripts/error_analysis.py`
(zones, hours, days, December) and `scripts/month_ablation.py` (the `month` feature).
Overall results per fold are in [results_table.md](results_table.md).

MAE is in pickups per zone and hour. WAPE is the sum of absolute errors divided by the
sum of pickups. Improvement is the MAE reduction over seasonal naive.

## Summary

Overall, LightGBM has an MAE of 25.89 and a WAPE of 15.4%, against 36.82 and 21.9% for
seasonal naive (30% lower MAE).

- LightGBM beats seasonal naive in all 20 zones (by 20% to 37%) and in all 24 hours (by
  28% to 33%). Weekdays and weekends behave alike.
- The largest errors fall on holidays and on the days that copy them: Thanksgiving, the
  days before and after, Christmas and the following week.
- The 43.4% improvement in December falls to 38.3% without Dec 24, 25 and 26, still
  above the other months. Seasonal naive fails on those days, so part of the December
  advantage comes from the calendar.
- Without the `month` feature the September MAE drops by 16%. This is a diagnostic: the
  model was not changed.

## By zone

LightGBM beats seasonal naive in all 20 zones, by 20% (Times Sq/Theatre District)
to 37% (Upper East Side South).

**Highest MAE (LightGBM)**

| Zone | MAE | WAPE | Improvement |
|---|---:|---:|---:|
| JFK Airport | 39.93 | 16.4% | 29% |
| Midtown Center | 37.78 | 15.7% | 24% |
| LaGuardia Airport | 35.56 | 22.9% | 28% |
| Upper East Side South | 33.64 | 12.6% | 37% |
| Upper East Side North | 32.57 | 13.8% | 33% |

**Highest WAPE (LightGBM)**

| Zone | MAE | WAPE | Improvement |
|---|---:|---:|---:|
| LaGuardia Airport | 35.56 | 22.9% | 28% |
| East Village | 26.89 | 18.2% | 30% |
| Penn Station/Madison Sq West | 32.44 | 17.6% | 26% |
| West Village | 21.17 | 17.0% | 30% |
| JFK Airport | 39.93 | 16.4% | 29% |

- The two rankings overlap only partly (JFK and LaGuardia are in both). MAE follows
  volume, while WAPE shows relative error. Upper East Side South has the highest volume
  and the lowest WAPE (12.6%).
- Three of the four zones with the highest WAPE (LaGuardia, East Village and West
  Village) are also the most volatile in the README (CV 0.74, 0.59 and 0.53).
- LaGuardia (zone 138) has the highest WAPE of the 20 zones (22.9%), but LightGBM still
  improves on seasonal naive by 28%, which is consistent with its volatile demand.

## By hour and day type

LightGBM beats seasonal naive in all 24 hours, by 28% (03:00) to 33% (08:00).

| Hour | Volume | MAE | WAPE | Improvement |
|---:|---:|---:|---:|---:|
| 02:00 | 42 | 12.7 | 30.1% | 28% |
| 05:00 | 24 | 6.0 | 24.9% | 30% |
| 12:00 | 206 | 23.0 | 11.2% | 30% |
| 18:00 | 290 | 40.1 | 13.8% | 30% |
| 21:00 | 263 | 47.5 | 18.0% | 28% |

- MAE is highest at 21:00 (47.5), in the evening peak. WAPE is highest between 01:00
  and 04:00 (28 to 30%), when volume is low (21 to 71 pickups per zone and hour) and a
  small error weighs more.
- Weekdays and weekends are almost the same: MAE 25.88 and 25.92, improvement over
  seasonal naive 29.7% and 29.6%. WAPE is slightly higher on weekends (16.0% against
  15.2%).

## Worst days

Days ranked by LightGBM error over the test period (Sep to Dec 2025, 122 days). The
calendar column marks US federal holidays and the day before or after one.

**Highest MAE**

| Date | MAE | WAPE | Calendar |
|---|---:|---:|---|
| 2025-11-27 | 59.3 | 59.7% | holiday |
| 2025-11-26 | 50.3 | 34.9% | day before or after |
| 2025-09-04 | 46.9 | 25.7% | |
| 2025-12-24 | 46.8 | 42.8% | day before or after |
| 2025-12-04 | 44.8 | 21.4% | |
| 2025-12-05 | 43.6 | 21.5% | |
| 2025-12-23 | 43.1 | 33.3% | |
| 2025-12-06 | 41.8 | 21.7% | |
| 2025-09-06 | 40.0 | 24.8% | |
| 2025-11-02 | 38.9 | 22.8% | |

**Highest WAPE**

| Date | MAE | WAPE | Calendar |
|---|---:|---:|---|
| 2025-11-27 | 59.3 | 59.7% | holiday |
| 2025-12-24 | 46.8 | 42.8% | day before or after |
| 2025-12-25 | 25.6 | 35.5% | holiday |
| 2025-11-26 | 50.3 | 34.9% | day before or after |
| 2025-12-23 | 43.1 | 33.3% | |
| 2025-12-31 | 36.1 | 30.4% | day before or after |
| 2025-11-28 | 36.3 | 29.2% | day before or after |
| 2025-09-04 | 46.9 | 25.7% | |
| 2025-12-27 | 27.2 | 25.4% | |
| 2025-09-01 | 29.7 | 25.2% | holiday |

- On Dec 4, 5 and 6, LightGBM's MAE (44.8, 43.6 and 41.8) is well above its December
  average (28.4). The weekly lag (`lag_168h`, about 59% of the gain) points to
  Thanksgiving week, which is consistent with the higher error. Seasonal naive copies
  that week and reaches 118.9, 83.3 and 73.8.
- Four of the ten worst days by MAE have no holiday explanation. Sep 4 and Sep 6 are
  underpredicted and their cause was not identified. Dec 23, the day before Christmas
  Eve, falls outside the one-day holiday window. Nov 2 is the daylight saving time
  change, which explains part of the error (see [forecasting.md](forecasting.md)).

## December gap

LightGBM improves on seasonal naive by 43.4% in December, much more than in the other
months (17.0% in September, 22.2% in October, 27.5% in November). The gap is the MAE of
seasonal naive minus the MAE of LightGBM, per day.

| Date | Gap | Calendar |
|---|---:|---|
| 2025-12-25 | 99.6 | holiday |
| 2025-12-26 | 75.3 | day before or after |
| 2025-12-04 | 74.1 | |
| 2025-12-27 | 54.6 | |
| 2025-12-05 | 39.7 | |

- Seasonal naive copies the previous week, so it fails on holidays and on the days
  that copy one: Dec 4 and 5 repeat Thanksgiving week (see Worst days).
- Without the holiday and adjacent days (Dec 24, 25 and 26) the improvement is 38.3%.
  It is still higher than in the other months, but Dec 4 to 6, which copy Thanksgiving
  week, are still included.
- Dec 27 has no calendar mark and was not investigated.

## Diagnostic: the `month` feature

LightGBM was trained with and without `month` on the same four folds. This is a
diagnostic only: the model was not changed, and nothing was chosen using the test months.

| Fold | MAE with month | MAE without | WAPE with month | WAPE without |
|---|---:|---:|---:|---:|
| 2025-09 | 27.74 | 23.28 | 16.5% | 13.9% |
| 2025-10 | 21.41 | 21.20 | 12.4% | 12.2% |
| 2025-11 | 26.04 | 25.75 | 15.5% | 15.3% |
| 2025-12 | 28.43 | 28.85 | 17.3% | 17.5% |

- September changes the most:  without `month` the MAE drops by 4.46 (16%) and the WAPE
  by 2.7 points. October and November change little, and December is slightly worse
  without it. Over the four folds the MAE goes from 25.9 to 24.8 (about 4% lower).
- `month` has a small share of the gain (1.6 to 1.7%), but the September fold never saw
  `month=9` in training, so the trees treat it like the latest month they know (August,
  the month with the lowest demand). This explanation fits the numbers, but it was not
  tested directly.

## Limitations

- **Weak baseline.** The last-24h average (overall MAE 98.35) predicts one flat value
  per day. Seasonal naive (36.82) is the baseline that matters.
- **Holidays in the previous week.** `lag_168h` carries the previous week into the
  forecast, so error rises on days that follow a holiday week (Dec 4, 5 and 6).
- **One year of data.** Thanksgiving and Christmas only appear in test months, and the
  September fold never saw `month=9`. The `month` diagnostic did not change the model.
- **Limited calendar.** Only US federal holidays, no weather or events. Sep 4 and
  Sep 6 have no calendar explanation and their cause was not identified.
