import pandas as pd
import pytest

from src.models.backtest import TEST_MONTHS, run_backtest, split_fold
from src.models.baselines import SeasonalNaive


def _make_month_rows():
    data = pd.DataFrame(
        {
            "hour_ts": pd.to_datetime(
                [
                    "2025-08-31 23:00",
                    "2025-09-01 00:00",
                    "2025-09-30 23:00",
                    "2025-10-01 00:00",
                ]
            ),
            "pickups": [1, 2, 3, 4],
        }
    )

    return data


def test_split_fold_splits_on_month_boundaries():
    data = _make_month_rows()

    train, test = split_fold(data, "2025-09")

    assert train["pickups"].tolist() == [1]
    assert test["pickups"].tolist() == [2, 3]


def test_split_fold_raises_without_hour_ts():
    data = _make_month_rows().drop(columns="hour_ts")

    with pytest.raises(ValueError, match="hour_ts"):
        split_fold(data, "2025-09")


def test_split_fold_raises_on_empty_fold():
    data = _make_month_rows()

    with pytest.raises(ValueError, match="empty"):
        split_fold(data, "2025-12")


def test_run_backtest_returns_metrics_per_fold():
    data = pd.DataFrame(
        {
            "hour_ts": pd.to_datetime(
                [
                    "2025-08-31 23:00",
                    "2025-09-01 00:00",
                    "2025-10-01 00:00",
                    "2025-11-01 00:00",
                    "2025-12-01 00:00",
                ]
            ),
            "pickups": [10, 10, 20, 40, 50],
            "lag_168h": [10.0, 8.0, 25.0, 40.0, 40.0],
        }
    )

    result = run_backtest(data, SeasonalNaive(), "seasonal_naive")

    assert isinstance(result, pd.DataFrame)
    assert result["model"].tolist() == ["seasonal_naive"] * 5
    assert result["test_month"].tolist() == list(TEST_MONTHS) + ["overall"]
    assert result["mae"].tolist() == pytest.approx([2, 5, 0, 10, 4.25])
    assert result["wape"].tolist() == pytest.approx([0.2, 0.25, 0.0, 0.2, 17 / 120])


def test_run_backtest_uses_custom_test_months():
    data = pd.DataFrame(
        {
            "hour_ts": pd.to_datetime(
                [
                    "2025-08-31 23:00",
                    "2025-09-01 00:00",
                    "2025-10-01 00:00",
                    "2025-11-01 00:00",
                    "2025-12-01 00:00",
                ]
            ),
            "pickups": [10, 10, 20, 40, 50],
            "lag_168h": [10.0, 8.0, 25.0, 40.0, 40.0],
        }
    )

    result = run_backtest(
        data, SeasonalNaive(), "seasonal_naive", test_months=("2025-10", "2025-11")
    )

    assert result["test_month"].tolist() == ["2025-10", "2025-11", "overall"]
    assert result["mae"].tolist() == pytest.approx([5.0, 0.0, 2.5])
    assert result["wape"].tolist() == pytest.approx([0.25, 0.0, 5 / 60])
