import numpy as np
import pandas as pd
import pytest

from src.models.lightgbm_model import LightGBMForecaster

LIGHT_PARAMS = {"n_estimators": 20, "min_child_samples": 5}


def _make_data(zones=(1, 2, 3), hours=200, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = hours * len(zones)

    hour_ts = pd.Series(pd.date_range("2025-01-01", periods=hours, freq="h").repeat(len(zones)))
    data = pd.DataFrame(
        {
            "zone_id": np.tile(np.array(zones, dtype="int32"), hours),
            "hour_ts": hour_ts,
            "lag_24h": rng.uniform(0, 100, n),
            "lag_168h": rng.uniform(0, 100, n),
            "mean_7d_same_hour": rng.uniform(0, 100, n),
            "mean_prev_day": rng.uniform(0, 100, n),
            "is_holiday": rng.integers(0, 2, n),
            "is_holiday_adjacent": rng.integers(0, 2, n),
        }
    )
    data["hour_of_day"] = data["hour_ts"].dt.hour
    data["dow"] = data["hour_ts"].dt.day_of_week
    data["month"] = data["hour_ts"].dt.month
    data["pickups"] = (data["lag_24h"] + rng.normal(0, 5, n)).clip(lower=0).round()

    return data


def test_predict_keeps_row_order_and_length():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS).fit(data)
    full = model.predict(data)

    assert len(full) == len(data)
    assert full.dtype == float

    subset = data.sample(frac=0.5, random_state=1)
    part = model.predict(subset)

    np.testing.assert_allclose(part, full[subset.index])


def test_predict_ignores_pickups():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS).fit(data)
    base = model.predict(data)
    without = model.predict(data.drop(columns="pickups"))
    changed = data.copy()
    changed["pickups"] += 1000
    other = model.predict(changed)

    np.testing.assert_array_equal(base, without)
    np.testing.assert_array_equal(base, other)


def test_raises_if_feature_column_missing():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS)
    broken = data.drop(columns="lag_24h")

    with pytest.raises(ValueError, match="lag_24h"):
        model.fit(broken)

    model.fit(data)

    with pytest.raises(ValueError, match="lag_24h"):
        model.predict(broken)


def test_fit_raises_if_pickups_missing():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS)
    broken = data.drop(columns="pickups")

    with pytest.raises(ValueError, match="pickups"):
        model.fit(broken)


def test_predict_raises_before_fit():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS)

    with pytest.raises(RuntimeError, match="fit"):
        model.predict(data)


def test_refit_does_not_keep_previous_state():
    model = LightGBMForecaster(params=LIGHT_PARAMS)
    model.fit(_make_data(zones=(1, 2)))
    data_c = _make_data(zones=(3,), seed=1)
    model.fit(data_c)

    assert model._zone_categories == [3]

    fresh = LightGBMForecaster(params=LIGHT_PARAMS).fit(data_c)

    np.testing.assert_array_equal(model.predict(data_c), fresh.predict(data_c))


def test_predict_with_unseen_zone_does_not_fail():
    model = LightGBMForecaster(params=LIGHT_PARAMS).fit(_make_data(zones=(1, 2)))
    rows = _make_data(zones=(1, 2, 99))
    pred = model.predict(rows)

    assert len(pred) == len(rows)
    assert np.isfinite(pred).all()


def test_predict_never_returns_negative(monkeypatch):
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS).fit(data)
    monkeypatch.setattr(model.model, "predict", lambda X: np.full(len(X), -5.0))

    pred = model.predict(data)

    assert (pred >= 0).all()
    assert (pred == 0).all()
