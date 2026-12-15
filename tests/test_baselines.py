import numpy as np
import pandas as pd
import pytest

from src.models.baselines import SeasonalNaive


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
