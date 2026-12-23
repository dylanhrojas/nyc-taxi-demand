import numpy as np
import pandas as pd
import pytest

from src.models.baselines import Last24hAverage, SeasonalNaive


def _make_day_rows():
    rows = pd.DataFrame(
        {
            "zone_id": [1, 1, 1, 1, 2, 2, 2, 2],
            "hour_ts": pd.to_datetime(
                [
                    "2025-09-01 00:00",
                    "2025-09-01 05:00",
                    "2025-09-02 00:00",
                    "2025-09-02 05:00",
                    "2025-09-01 00:00",
                    "2025-09-01 05:00",
                    "2025-09-02 00:00",
                    "2025-09-02 05:00",
                ]
            ),
            "roll_avg_24h": [10.0, 91.0, 20.0, 92.0, 30.0, 93.0, 40.0, 94.0],
        }
    )

    return rows


def test_predict_returns_lag_168h_in_order():
    rows = pd.DataFrame({"zone_id": [1, 1, 2, 2], "lag_168h": [30.0, 10.0, 40.0, 20.0]})

    model = SeasonalNaive()
    result = model.predict(rows)

    np.testing.assert_array_equal(result, [30.0, 10.0, 40.0, 20.0])
    assert result.dtype == float
    assert model.fit(rows) is model


def test_predict_keeps_nan():
    rows = pd.DataFrame({"lag_168h": [np.nan, 5.0, np.nan]})

    model = SeasonalNaive()
    result = model.predict(rows)

    np.testing.assert_array_equal(result, [np.nan, 5.0, np.nan])


def test_predict_raises_without_lag_column():
    rows = pd.DataFrame({"zone_id": [1, 1, 2], "pickups": [10, 20, 30]})

    model = SeasonalNaive()
    with pytest.raises(ValueError, match="lag_168h"):
        model.predict(rows)


def test_predict_does_not_share_memory_with_rows():
    rows = pd.DataFrame({"lag_168h": [1.0, 2.0, 3.0]})

    model = SeasonalNaive()
    result = model.predict(rows)

    result[0] = 99.0

    np.testing.assert_array_equal(rows["lag_168h"], [1.0, 2.0, 3.0])


def test_last24h_repeats_origin_value_per_zone_and_day():
    rows = _make_day_rows()

    model = Last24hAverage()
    result = model.predict(rows)

    np.testing.assert_array_equal(result, [10, 10, 20, 20, 30, 30, 40, 40])


def test_last24h_keeps_row_order():
    rows = _make_day_rows().iloc[[3, 6, 0, 5, 1, 7, 2, 4]]

    model = Last24hAverage()
    result = model.predict(rows)

    np.testing.assert_array_equal(result, [20, 40, 10, 30, 10, 40, 20, 30])


def test_last24h_raises_without_roll_column():
    rows = _make_day_rows().drop(columns="roll_avg_24h")

    model = Last24hAverage()
    with pytest.raises(ValueError, match="roll_avg_24h"):
        model.predict(rows)


def test_last24h_raises_without_origin_row():
    rows = _make_day_rows().drop(index=2)

    model = Last24hAverage()
    with pytest.raises(ValueError, match="00:00"):
        model.predict(rows)
