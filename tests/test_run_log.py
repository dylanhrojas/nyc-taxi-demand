import json
from datetime import UTC, datetime

import pandas as pd
import pytest

from src.models.lightgbm_model import LightGBMForecaster
from src.models.run_log import build_run_record, upload_run_record


class _FakeS3:
    def __init__(self):
        self.calls = []

    def put_object(self, **kwargs):
        self.calls.append(kwargs)


def _make_inputs():
    model = LightGBMForecaster()
    results = pd.DataFrame(
        {
            "model": ["lightgbm"] * 3,
            "test_month": ["2025-09", "2025-10", "overall"],
            "mae": [1.0, 2.0, 1.5],
            "wape": [0.1, 0.2, 0.15],
        }
    )
    data = pd.DataFrame({"hour_ts": pd.to_datetime(["2025-01-01 00:00", "2025-12-31 23:00"])})

    return model, results, data


def test_run_id_comes_from_created_at():
    model, results, data = _make_inputs()
    created_at = datetime(2026, 12, 22, 15, 30, 0, tzinfo=UTC)
    record = build_run_record(model, results, data, 1.5, "abc123", created_at)

    assert record["run_id"] == "20261222T153000Z"
    assert record["created_at"] == "2026-12-22T15:30:00+00:00"


def test_test_months_exclude_overall():
    model, results, data = _make_inputs()
    record = build_run_record(model, results, data, 1.5, "abc123")

    assert record["test_months"] == ["2025-09", "2025-10"]
    assert "overall" in record["metrics"]


def test_metrics_match_results():
    model, results, data = _make_inputs()
    record = build_run_record(model, results, data, 1.5, "abc123")
    expected = {
        "2025-09": {"mae": 1.0, "wape": 0.1},
        "2025-10": {"mae": 2.0, "wape": 0.2},
        "overall": {"mae": 1.5, "wape": 0.15},
    }

    assert record["metrics"] == expected
    assert type(record["metrics"]["overall"]["mae"]) is float


def test_record_is_json_serializable():
    model, results, data = _make_inputs()
    record = build_run_record(model, results, data, 1.5, "abc123")
    text = json.dumps(record)

    assert json.loads(text) == record


def test_params_are_copies():
    model, results, data = _make_inputs()
    original_params = dict(model.params)
    original_features = list(model.features)
    record = build_run_record(model, results, data, 1.5, "abc123")
    record["params"]["num_leaves"] = 999
    record["features"].append("extra")

    assert model.params == original_params
    assert model.features == original_features


def test_upload_run_record_puts_json_with_expected_key():
    model, results, data = _make_inputs()
    created_at = datetime(2026, 12, 22, 15, 30, 0, tzinfo=UTC)
    record = build_run_record(model, results, data, 1.5, "abc123", created_at)
    fake = _FakeS3()
    key = upload_run_record(record, "test-bucket", client=fake)

    assert len(fake.calls) == 1

    call = fake.calls[0]

    assert call["Bucket"] == "test-bucket"
    assert call["Key"] == "model_runs/lightgbm/20261222T153000Z.json"
    assert key == call["Key"]
    assert call["ContentType"] == "application/json"
    assert json.loads(call["Body"]) == record


def test_upload_run_record_rejects_empty_bucket():
    model, results, data = _make_inputs()
    record = build_run_record(model, results, data, 1.5, "abc123")
    fake = _FakeS3()

    with pytest.raises(ValueError, match="bucket"):
        upload_run_record(record, "  ", client=fake)

    assert fake.calls == []
