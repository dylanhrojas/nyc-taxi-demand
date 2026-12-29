import json
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from src.models.lightgbm_model import LightGBMForecaster
from src.models.model_artifact import (
    build_artifact_metadata,
    load_artifact,
    save_artifact_local,
    upload_artifact,
)

LIGHT_PARAMS = {"n_estimators": 20, "min_child_samples": 5}
METRICS = {"overall": {"mae": 25.89, "wape": 0.154}}
CREATED_AT = datetime(2026, 12, 29, 10, 0, 0, tzinfo=UTC)


class _FakeS3:
    def __init__(self):
        self.calls = []

    def put_object(self, **kwargs):
        self.calls.append(kwargs)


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


def _fitted():
    data = _make_data()
    model = LightGBMForecaster(params=LIGHT_PARAMS).fit(data)
    metadata = build_artifact_metadata(model, data, METRICS, "abc123", CREATED_AT)

    return data, model, metadata


def test_metadata_has_all_keys_and_is_json_serializable():
    data, model, metadata = _fitted()

    assert metadata["run_id"] == "20261229T100000Z"
    assert metadata["model_name"] == "lightgbm"
    assert metadata["git_commit"] == "abc123"
    assert metadata["features"] == model.features
    assert metadata["zone_categories"] == [1, 2, 3]
    assert metadata["data"]["rows"] == len(data)
    assert metadata["forecast"] == {"horizon_hours": 24, "origin": "00:00"}
    assert metadata["backtest_metrics"] == METRICS

    json.dumps(metadata)


def test_save_artifact_local_writes_version_and_latest(tmp_path):
    _, model, metadata = _fitted()
    folders = save_artifact_local(model, metadata, tmp_path)

    base = tmp_path / "models" / "lightgbm"

    assert folders == [base / "20261229T100000Z", base / "latest"]

    for folder in folders:
        assert (folder / "model.txt").exists()
        assert (folder / "metadata.json").exists()


def test_upload_artifact_sends_four_objects_with_expected_keys():
    _, model, metadata = _fitted()
    client = _FakeS3()
    keys = upload_artifact(model, metadata, "my-bucket", client)

    expected = [
        "models/lightgbm/20261229T100000Z/model.txt",
        "models/lightgbm/20261229T100000Z/metadata.json",
        "models/lightgbm/latest/model.txt",
        "models/lightgbm/latest/metadata.json",
    ]

    assert keys == expected
    assert [call["Key"] for call in client.calls] == expected
    assert all(call["Bucket"] == "my-bucket" for call in client.calls)


def test_round_trip_gives_same_predictions(tmp_path):
    data, model, metadata = _fitted()
    save_artifact_local(model, metadata, tmp_path)

    loaded, loaded_metadata = load_artifact(tmp_path / "models" / "lightgbm" / "latest")

    np.testing.assert_allclose(loaded.predict(data), model.predict(data))
    assert loaded_metadata == metadata


def test_load_artifact_missing_file_raises(tmp_path):
    _, model, metadata = _fitted()
    folder = save_artifact_local(model, metadata, tmp_path)[0]
    (folder / "model.txt").unlink()

    with pytest.raises(FileNotFoundError):
        load_artifact(folder)
