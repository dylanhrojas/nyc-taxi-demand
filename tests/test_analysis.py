import numpy as np
import pandas as pd
import pytest

from src.models.analysis import collect_predictions, error_by_group

TEST_MONTHS_SMALL = ("2025-09", "2025-10")


def _make_hourly_data():
    hours = pd.date_range("2025-08-25 00:00", "2025-10-05 23:00", freq="h")
    frames = []
    for zone_id in (1, 2):
        frames.append(
            pd.DataFrame(
                {
                    "zone_id": zone_id,
                    "hour_ts": hours,
                    "pickups": np.arange(len(hours)) * zone_id,
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def _make_predictions():
    return pd.DataFrame(
        {
            "model": ["a", "a", "a", "a", "b", "b"],
            "zone_id": [1, 1, 2, 2, 3, 3],
            "pickups": [10, 10, 100, 100, 0, 0],
            "abs_err": [2.0, 4.0, 10.0, 10.0, 1.0, 1.0],
        }
    )


def _get_row(result, model, zone_id=None):
    mask = result["model"] == model
    if zone_id is not None:
        mask &= result["zone_id"] == zone_id
    return result[mask].iloc[0]


class _ConstantModel:
    """Fake model: predicts a constant and fails if it receives the target."""

    def __init__(self, value):
        self.value = value

    def fit(self, train):
        return self

    def predict(self, rows):
        assert "pickups" not in rows.columns
        return np.full(len(rows), float(self.value))


def test_collect_predictions_returns_one_row_per_model_and_test_row():
    data = _make_hourly_data()
    models = {"zero": _ConstantModel(0), "ten": _ConstantModel(10)}
    result = collect_predictions(data, models, TEST_MONTHS_SMALL)

    months = data["hour_ts"].dt.strftime("%Y-%m")
    test_rows = months.isin(TEST_MONTHS_SMALL).sum()
    expected_rows = test_rows * len(models)

    assert len(result) == expected_rows

    counts = result["model"].value_counts()
    assert set(counts.index) == set(models)
    assert (counts == test_rows).all()


def test_collect_predictions_abs_err_is_absolute_difference():
    data = _make_hourly_data()
    models = {
        "zero": _ConstantModel(0),
        "ten": _ConstantModel(10),
        "huge": _ConstantModel(1_000_000),
    }
    result = collect_predictions(data, models, TEST_MONTHS_SMALL)
    result_zero = result[result["model"] == "zero"]
    result_ten = result[result["model"] == "ten"]
    result_huge = result[result["model"] == "huge"]

    pd.testing.assert_series_equal(
        result_zero["abs_err"],
        result_zero["pickups"],
        check_dtype=False,
        check_names=False,
    )

    pd.testing.assert_series_equal(
        result_ten["abs_err"],
        np.abs(result_ten["pickups"] - 10),
        check_dtype=False,
        check_names=False,
    )

    pd.testing.assert_series_equal(
        result_huge["abs_err"],
        np.abs(1_000_000 - result_huge["pickups"]),
        check_dtype=False,
        check_names=False,
    )


def test_collect_predictions_labels_test_month():
    data = _make_hourly_data()
    models = {"zero": _ConstantModel(0)}
    result = collect_predictions(data, models, TEST_MONTHS_SMALL)

    assert set(result["test_month"].unique().tolist()) == set(TEST_MONTHS_SMALL)
    pd.testing.assert_series_equal(
        result["hour_ts"].dt.strftime("%Y-%m"), result["test_month"], check_names=False
    )


def test_error_by_group_computes_mae_wape_and_volume():
    result = error_by_group(_make_predictions(), by=["zone_id"])
    row_1 = _get_row(result, "a", 1)
    row_2 = _get_row(result, "a", 2)

    assert row_1["mae"] == pytest.approx(3)
    assert row_1["wape"] == pytest.approx(0.3)
    assert row_1["volume"] == pytest.approx(10)

    assert row_2["mae"] == pytest.approx(10)
    assert row_2["wape"] == pytest.approx(0.1)
    assert row_2["volume"] == pytest.approx(100)


def test_error_by_group_wape_is_ratio_of_sums_not_mean_of_ratios():
    result = error_by_group(_make_predictions(), by=[])
    row_a = _get_row(result, "a")

    assert row_a["wape"] == pytest.approx(26 / 220)


def test_error_by_group_raises_on_missing_column():
    with pytest.raises(ValueError, match="nope"):
        error_by_group(_make_predictions(), by=["nope"])


def test_error_by_group_wape_is_nan_when_group_has_no_pickups():
    result = error_by_group(_make_predictions(), by=["zone_id"])
    row = _get_row(result, "b", 3)

    assert pd.isna(row["wape"])
    assert row["mae"] == 1
    assert row["volume"] == 0
