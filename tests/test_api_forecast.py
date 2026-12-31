import datetime as dt

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.features.builder import build_features
from src.models.lightgbm_model import LightGBMForecaster

LIGHT_PARAMS = {"n_estimators": 20, "min_child_samples": 5}
ZONES = (1, 2, 3)
START = dt.datetime(2025, 1, 1)
DAYS = 20
METADATA = {"run_id": "20261229T174706Z"}

# History covers 2025-01-01 00:00 to 2025-01-20 23:00.
VALID_DATE = "2025-01-15"
TOO_EARLY_DATE = "2025-01-05"  # fewer than 168 hours before its origin
AFTER_END_DATE = "2025-01-22"  # its origin is more than 1 hour after the last row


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


@pytest.fixture
def client(history, model):
    """Test client with synthetic data in `app.state`, without running the lifespan."""
    app.state.history = history
    app.state.model = model
    app.state.metadata = METADATA

    yield TestClient(app)

    for name in ("history", "model", "metadata"):
        delattr(app.state, name)


def test_forecast_returns_24_points(client):
    response = client.post("/forecast", json={"zone_id": ZONES[0], "date": VALID_DATE})

    assert response.status_code == 200

    data = response.json()

    assert data["zone_id"] == ZONES[0]
    assert data["date"] == VALID_DATE
    assert data["model_version"] == METADATA["run_id"]
    assert len(data["forecast"]) == 24
    assert all(d.keys() == {"hour_ts", "pickups"} for d in data["forecast"])


def test_forecast_unknown_zone_returns_404(client):
    response = client.post("/forecast", json={"zone_id": 999, "date": VALID_DATE})

    assert response.status_code == 404

    data = response.json()

    assert "detail" in data
    assert "999" in data["detail"]


@pytest.mark.parametrize(
    "date",
    [TOO_EARLY_DATE, AFTER_END_DATE],
    ids=["too_early", "after_data_end"],
)
def test_forecast_insufficient_history_returns_422(client, date):
    response = client.post("/forecast", json={"zone_id": ZONES[0], "date": date})

    assert response.status_code == 422

    data = response.json()

    assert "detail" in data
    assert "168 consecutive hours" in data["detail"]


@pytest.mark.parametrize(
    "body",
    [
        {"date": VALID_DATE},
        {"zone_id": ZONES[0]},
        {"zone_id": ZONES[0], "date": "not-a-date"},
        {"zone_id": "abc", "date": VALID_DATE},
        {"zone_id": ZONES[0], "date": VALID_DATE, "horizon": 12},
    ],
    ids=["missing_zone_id", "missing_date", "bad_date", "bad_zone_id", "extra_field"],
)
def test_forecast_invalid_body_returns_422(client, body):
    response = client.post("/forecast", json=body)

    assert response.status_code == 422

    data = response.json()

    assert "detail" in data
    assert data["detail"]


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
