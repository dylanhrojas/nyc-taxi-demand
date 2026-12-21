import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar


def build_features(data: pd.DataFrame) -> pd.DataFrame:
    """Add forecasting features that only use data before the forecast origin.

    Assumes consecutive hourly rows per zone, sorted by `hour_ts`.

    Features:
        lag_24h, lag_168h: `pickups` 24 and 168 hours earlier.
        mean_7d_same_hour: mean of `pickups` at the same hour over the previous
            7 days (shifts of 24 to 168 hours).
        mean_prev_day: mean of `pickups` over the whole previous calendar day,
            the same value for all 24 rows of a day.
        is_holiday: 1 if the date is a US federal holiday, else 0.
        is_holiday_adjacent: 1 if the previous or the next day is a US federal
            holiday, else 0. It does not depend on `is_holiday`.

    Args:
        data (pd.DataFrame): hourly rows with `zone_id`, `hour_ts` and `pickups`.

    Returns:
        pd.DataFrame: copy of `data` with the same rows and order, plus the
        feature columns. Each feature is NaN until its history exists: the first
        24 rows of each zone for `lag_24h` and `mean_prev_day`, and the first 168
        for `lag_168h` and `mean_7d_same_hour`.
    """
    features = data.copy()

    features["lag_24h"] = features.groupby("zone_id")["pickups"].shift(24)
    features["lag_168h"] = features.groupby("zone_id")["pickups"].shift(168)

    shifted = []
    for shift_hours in (24, 48, 72, 96, 120, 144, 168):
        shifted.append(features.groupby("zone_id")["pickups"].shift(shift_hours))

    features["mean_7d_same_hour"] = pd.concat(shifted, axis=1).mean(axis=1, skipna=False)

    date = features["hour_ts"].dt.normalize()
    daily_mean = features.groupby(["zone_id", date])["pickups"].mean()

    prev_day_keys = pd.MultiIndex.from_arrays([features["zone_id"], date - pd.Timedelta(days=1)])
    features["mean_prev_day"] = daily_mean.reindex(prev_day_keys).to_numpy()

    holidays = USFederalHolidayCalendar().holidays(
        start=features["hour_ts"].min() - pd.Timedelta(days=1),
        end=features["hour_ts"].max() + pd.Timedelta(days=1),
    )

    features["is_holiday"] = (features["hour_ts"].dt.normalize().isin(holidays)).astype("int")
    features["is_holiday_adjacent"] = (
        ((features["hour_ts"].dt.normalize() - pd.Timedelta(days=1)).isin(holidays))
        | ((features["hour_ts"].dt.normalize() + pd.Timedelta(days=1)).isin(holidays))
    ).astype("int")

    features["hour_of_day"] = features["hour_ts"].dt.hour
    features["dow"] = features["hour_ts"].dt.day_of_week
    features["month"] = features["hour_ts"].dt.month

    return features
