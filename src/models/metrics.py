import numpy as np
import numpy.typing as npt


def _validate_inputs(y_true: npt.ArrayLike, y_pred: npt.ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """Convert inputs to arrays and checks usual conditions.

    Args:
        y_true (npt.ArrayLike): true values of demand.
        y_pred (npt.ArrayLike): predictions.

    Raises:
        ValueError: different shapes.
        ValueError: empty arrays.

    Returns:
        tuple[npt.ArrayLike, npt.ArrayLike]: tuple of converted arrays.
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    if y_true.shape != y_pred.shape:
        raise ValueError(
            f"y_true and y_pred must have same shape: {y_true.shape} vs. {y_pred.shape}"
        )

    if y_true.size == 0:
        raise ValueError("y_true and y_pred must not be empty")

    return y_true, y_pred


def mae(y_true: npt.ArrayLike, y_pred: npt.ArrayLike) -> float:
    """Mean absolute error between true and predicted values.

    Args:
        y_true (npt.ArrayLike): true values of demand.
        y_pred (npt.ArrayLike): predicted values, in the same order as y_true.

    Raises:
        ValueError: if shapes are different or arrays are empty.

    Returns:
        float: same units as demand (trips per hour).
    """
    y_true, y_pred = _validate_inputs(y_true, y_pred)

    return float(np.abs(y_true - y_pred).mean())


def wape(y_true: npt.ArrayLike, y_pred: npt.ArrayLike) -> float:
    """Weighted absolute percentage error between true and predicted values.

    Computed as the sum of absolute errors divided by the sum of true values.

    Args:
        y_true (npt.ArrayLike): true values of demand.
        y_pred (npt.ArrayLike): predicted values, in the same order as y_true.

    Raises:
        ValueError: different shapes, empty arrays or sum of y_true == 0.

    Returns:
        float: unitless fraction (0.15 means 15%), not multiplied by 100.
    """
    y_true, y_pred = _validate_inputs(y_true, y_pred)

    if np.sum(np.abs(y_true)) == 0:
        raise ValueError("WAPE is not defined for absolute sum of y_true == 0")

    return float(np.sum(np.abs(y_true - y_pred)) / np.sum(np.abs(y_true)))
