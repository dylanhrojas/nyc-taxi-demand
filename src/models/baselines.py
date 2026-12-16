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


class Last24hAverage:
    """Last 24h average baseline: mean demand of the 24 hours before the origin.

    The value is read from `roll_avg_24h` in each zone's 00:00 row and repeated
    for every hour of that day, so no state is learned from training data.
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
        """Return the 24h average available at each day's origin (00:00).

        Args:
            rows (pd.DataFrame): rows are complete days.
            Must contain `zone_id`, `hour_ts`, `roll_avg_24h`.

        Raises:
            ValueError: if `zone_id`, `hour_ts` or `roll_avg_24h` are not in columns.
            ValueError: if any zone and day in rows has no 00:00 row.

        Returns:
            np.ndarray: predictions in the same order as `rows`. Rows without previous history
            (the first day of each zone) stay as NaN.
        """
        if (
            "zone_id" not in rows.columns
            or "hour_ts" not in rows.columns
            or "roll_avg_24h" not in rows.columns
        ):
            raise ValueError("rows must contain 'zone_id', 'hour_ts', 'roll_avg_24h' columns")

        origin_only = rows["roll_avg_24h"].where(rows["hour_ts"].dt.hour == 0)
        day = rows["hour_ts"].dt.normalize()

        has_origin = (rows["hour_ts"].dt.hour == 0).groupby([rows["zone_id"], day]).transform("any")

        if not has_origin.all():
            raise ValueError("every zone and day in rows must have a 00:00 row")

        by_zone_day = origin_only.groupby([rows["zone_id"], day])
        predictions = by_zone_day.transform("first")

        return predictions.to_numpy(dtype=float, copy=True)
