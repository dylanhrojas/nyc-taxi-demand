import pandas as pd
import pytest

from src.models.backtest import split_fold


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
