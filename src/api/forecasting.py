import datetime as dt

import pandas as pd

from src.features.builder import build_features
from src.models.lightgbm_model import LightGBMForecaster


class UnknownZoneError(ValueError):
    """The requested zone is not one of the zones the model was trained on."""


class InsufficientHistoryError(ValueError):
    """There are not enough consecutive hours before the forecast origin."""


def forecast_day(
    data: pd.DataFrame, model: LightGBMForecaster, zone_id: int, date: dt.date
) -> pd.DataFrame:
    """Forecast the 24 hours of `date` for one zone.

    Uses only the 168 hours before 00:00 of `date`, so real pickups of that day,
    if they are in `data`, are never used. Features come from `build_features`,
    the same function used in training. Assumes `data` is sorted by `zone_id`
    and `hour_ts`.

    Args:
        data (pd.DataFrame): hourly history with `zone_id`, `hour_ts` and `pickups`.
        model (LightGBMForecaster): fitted model.
        zone_id (int): zone to forecast.
        date (dt.date): day to forecast.

    Raises:
        UnknownZoneError: if `zone_id` is not one of the zones the model was trained on.
        InsufficientHistoryError: if `data` does not have the 168 consecutive hours
            before 00:00 of `date` for that zone.
        RuntimeError: if any feature of the model is missing for the forecast hours.

    Returns:
        pd.DataFrame: 24 rows with `hour_ts` and `pickups` (predicted, not negative),
        one per hour of `date`.
    """
    if zone_id not in model.zone_categories:
        raise UnknownZoneError(f"unknown zone_id: {zone_id}")

    origin = dt.datetime.combine(date, dt.time.min)
    zone_history = data[(data["zone_id"] == zone_id) & (data["hour_ts"] < origin)]

    last_168_rows = zone_history.tail(168)
    if (
        len(last_168_rows) != 168
        or last_168_rows["hour_ts"].iloc[0] != origin - dt.timedelta(hours=168)
        or last_168_rows["hour_ts"].iloc[-1] != origin - dt.timedelta(hours=1)
    ):
        raise InsufficientHistoryError(
            f"zone {zone_id} needs 168 consecutive hours before {origin}"
        )

    target_hours = pd.date_range(origin, periods=24, freq="h")
    future_rows = pd.DataFrame(
        {"zone_id": zone_id, "hour_ts": target_hours, "pickups": float("nan")}
    )
    future_rows["zone_id"] = future_rows["zone_id"].astype(last_168_rows["zone_id"].dtype)
    future_rows["hour_ts"] = future_rows["hour_ts"].astype(last_168_rows["hour_ts"].dtype)

    window = pd.concat(
        [last_168_rows[["zone_id", "hour_ts", "pickups"]], future_rows], ignore_index=True
    )

    window_features = build_features(window)
    target_day = window_features[window_features["hour_ts"] >= origin]
    missing = target_day[model.features].isna().any()
    if missing.any():
        raise RuntimeError(
            f"NaN in features for zone {zone_id} on {date}: {missing[missing].index.tolist()}"
        )

    predictions = model.predict(target_day)
    return pd.DataFrame(
        {"hour_ts": target_day["hour_ts"].reset_index(drop=True), "pickups": predictions}
    )
