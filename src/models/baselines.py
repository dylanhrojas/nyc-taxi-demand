from typing import Self

import numpy as np
import pandas as pd


class SeasonalNaive:
    """Seasonal naive baseline: same hour, same zone, one week earlier.

    The prediction for each row is the precomputed `lag_168h` column, so
    no state is learned from the training data.
    """

    def fit(self, history: pd.DataFrame) -> Self:
        """Do nothing. Kept so the baseline shares the interface of trained models.

        Args:
            history (pd.DataFrame): training data, intentionally unused.

        Returns:
            Self: the same instance.
        """
        return self

    def predict(self, rows: pd.DataFrame) -> np.ndarray:
        """Return the demand observed 168 hours earlier for each row.

        Args:
            rows (pd.DataFrame): rows to predict. Must contain a `lag_168h` column.

        Raises:
            ValueError: if `lag_168h` is not in the columns.

        Returns:
            np.ndarray: predictions in the same order as `rows`. Rows without data
            one week earlier (the first 168 hours of each zone) stay as NaN.
        """
        if "lag_168h" not in rows.columns:
            raise ValueError("rows must contain a 'lag_168h' column")

        return rows["lag_168h"].to_numpy(dtype=float, copy=True)
