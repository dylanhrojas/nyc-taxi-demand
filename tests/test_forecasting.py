import datetime as dt

import numpy as np
import pandas as pd
import pytest

from src.api.forecasting import InsufficientHistoryError, UnknownZoneError, forecast_day
from src.features.builder import build_features
from src.models.lightgbm_model import LightGBMForecaster

LIGHT_PARAMS = {"n_estimators": 20, "min_child_samples": 5}
ZONES = (1, 2, 3)
START = dt.datetime(2025, 1, 1)
DAYS = 20

# History covers 2025-01-01 00:00 to 2025-01-20 23:00.
VALID_DATE = dt.date(2025, 1, 15)
TOO_EARLY_DATE = dt.date(2025, 1, 5)  # fewer than 168 hours before its origin
AFTER_END_DATE = dt.date(2025, 1, 22)  # its origin is more than 1 hour after the last row


def _make_history(zones=ZONES, days=DAYS, seed=0) -> pd.DataFrame:
    """Return hourly pickups per zone, sorted by `zone_id` and `hour_ts`."""
    rng = np.random.default_rng(seed)
    hours = days * 24
    frames = []

    for zone in zones:
        frames.append(
            pd.DataFrame(
                {
                    "zone_id": np.full(hours, zone, dtype="int32"),
                    "hour_ts": pd.date_range(START, periods=hours, freq="h"),
                    "pickups": rng.integers(0, 100, hours),
                }
            )
        )

    return pd.concat(frames, ignore_index=True)


@pytest.fixture(scope="module")
def history() -> pd.DataFrame:
    return _make_history()


@pytest.fixture(scope="module")
def model(history) -> LightGBMForecaster:
    return LightGBMForecaster(params=LIGHT_PARAMS).fit(build_features(history))


def test_forecast_day_returns_24_hours_of_the_date(history, model):
    result = forecast_day(history, model, ZONES[0], VALID_DATE)
    expected = pd.date_range(dt.datetime.combine(VALID_DATE, dt.time.min), periods=24, freq="h")

    assert len(result) == 24
    assert result.columns.tolist() == ["hour_ts", "pickups"]
    assert result["hour_ts"].tolist() == expected.tolist()
    assert result["pickups"].notna().all()
    assert (result["pickups"] >= 0).all()
    assert result.index.tolist() == list(range(24))


def test_forecast_day_rejects_unknown_zone(history, model):
    with pytest.raises(UnknownZoneError, match="999"):
        forecast_day(history, model, 999, VALID_DATE)


@pytest.mark.parametrize(
    "date",
    [TOO_EARLY_DATE, AFTER_END_DATE],
    ids=["too_early", "after_data_end"],
)
def test_forecast_day_rejects_insufficient_history(history, model, date):
    with pytest.raises(InsufficientHistoryError, match="168 consecutive hours"):
        forecast_day(history, model, ZONES[0], date)


def test_forecast_day_ignores_pickups_from_origin_onwards(history, model):
    result = forecast_day(history, model, ZONES[0], VALID_DATE)
    changed_history = history.copy()
    origin = dt.datetime.combine(VALID_DATE, dt.time.min)
    changed_history.loc[changed_history["hour_ts"] >= origin, "pickups"] += 1000
    new_result = forecast_day(changed_history, model, ZONES[0], VALID_DATE)

    pd.testing.assert_frame_equal(result, new_result)

    changed_history_2 = history.copy()
    changed_history_2.loc[changed_history_2["hour_ts"] < origin, "pickups"] += 1000
    new_result_2 = forecast_day(changed_history_2, model, ZONES[0], VALID_DATE)

    with pytest.raises(AssertionError):
        pd.testing.assert_frame_equal(result, new_result_2)


def test_forecast_day_features_match_build_features(history, model):
    features = build_features(history)
    origin = dt.datetime.combine(VALID_DATE, dt.time.min)
    reference_rows = features[
        (features["zone_id"] == ZONES[0])
        & (features["hour_ts"] >= origin)
        & (features["hour_ts"] < origin + dt.timedelta(days=1))
    ]
    reference_predictions = model.predict(reference_rows)
    result = forecast_day(history, model, ZONES[0], VALID_DATE)

    pd.testing.assert_series_equal(
        result["hour_ts"], reference_rows["hour_ts"].reset_index(drop=True)
    )
    np.testing.assert_allclose(result["pickups"], reference_predictions)
    assert len(np.unique(reference_predictions)) > 1
