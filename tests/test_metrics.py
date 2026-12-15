import pandas as pd
import pytest

from src.models.metrics import mae, wape


@pytest.mark.parametrize(
    ("y_true", "y_pred", "expected_mae", "expected_wape"),
    [
        pytest.param([10, 20, 30, 40], [12, 18, 33, 36], 2.75, 0.11, id="known"),
        pytest.param([5, 10, 15], [5, 10, 15], 0.0, 0.0, id="perfect"),
        pytest.param([10, 20, 30], [0, 0, 0], 20.0, 1.0, id="predict_zero"),
        pytest.param([0, 10, 0, 10], [2, 8, 0, 12], 1.5, 0.3, id="mixed_zeros"),
    ],
)
def test_metrics_values(y_true, y_pred, expected_mae, expected_wape):
    mae_result = mae(y_true, y_pred)
    wape_result = wape(y_true, y_pred)

    assert mae_result == pytest.approx(expected_mae)
    assert wape_result == pytest.approx(expected_wape)
    assert type(mae_result) is float
    assert type(wape_result) is float


def test_metrics_accept_series_and_match_by_position_not_index():
    y_true = pd.Series([10, 20, 30], index=[0, 1, 2])
    y_pred = pd.Series([10, 20, 36], index=[5, 6, 7])

    assert mae(y_true, y_pred) == pytest.approx(2.0)
    assert wape(y_true, y_pred) == pytest.approx(0.1)


@pytest.mark.parametrize("metric", [mae, wape])
def test_metrics_raise_on_different_shapes(metric):
    with pytest.raises(ValueError, match="same shape"):
        metric([1, 2, 3], [1, 2])


@pytest.mark.parametrize("metric", [mae, wape])
def test_metrics_raise_on_empty_arrays(metric):
    with pytest.raises(ValueError, match="empty"):
        metric([], [])


def test_mae_with_all_zero_demand():
    assert mae([0, 0, 0], [1, 2, 3]) == pytest.approx(2.0)


def test_wape_raises_when_true_sum_is_zero():
    with pytest.raises(ValueError, match="not defined"):
        wape([0, 0, 0], [1, 2, 3])
