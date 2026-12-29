from typing import Self

import lightgbm as lgb
import numpy as np
import pandas as pd

DEFAULT_PARAMS = {
    "objective": "poisson",
    "learning_rate": 0.05,
    "n_estimators": 500,
    "num_leaves": 31,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "random_state": 42,
    "verbose": -1,
    "n_jobs": -1,
}

DEFAULT_FEATURES = [
    "lag_24h",
    "lag_168h",
    "mean_7d_same_hour",
    "mean_prev_day",
    "is_holiday",
    "is_holiday_adjacent",
    "hour_of_day",
    "dow",
    "month",
    "zone_id",
]

CATEGORICAL_FEATURES = ["zone_id"]

TUNED_PARAMS = {"num_leaves": 63, "learning_rate": 0.1, "min_child_samples": 100, "objective": "l1"}


class LightGBMForecaster:
    """LightGBM forecaster of hourly `pickups` per zone.

    Uses only features computed before the forecast origin. It shares the
    interface of the baselines, so it can be passed directly to `run_backtest`.
    Features must already be built with `build_features` on the full table,
    before splitting into train and test.

    Attributes:
        params (dict): complete LightGBM parameters (defaults merged with the
            ones passed to the constructor).
        features (list[str]): input columns of the model, in order.
        model: trained LightGBM model, `None` until `fit` is called.
    """

    def __init__(self, params: dict | None = None, features: list[str] | None = None):
        """Create the model without training it.

        Args:
            params (dict | None, optional): LightGBM parameters that override the ones in
                `DEFAULT_PARAMS`. Only the ones to change are needed. If None, the defaults
                are used.
            features (list[str] | None, optional): input columns of the model. If None,
                `DEFAULT_FEATURES` is used.
        """
        if features is None:
            features = DEFAULT_FEATURES.copy()

        self.params = {**DEFAULT_PARAMS, **(params or {})}
        self.features = list(features)
        self.model = None
        self._zone_categories = None

    def fit(self, train: pd.DataFrame) -> Self:
        """Train the LightGBM model on the training rows.

        Stores the zone categories seen in `train` so `predict` encodes
        `zone_id` the same way. Each call builds a new model, so nothing
        is carried over from a previous fit (one fit per backtest fold).

        Args:
            train (pd.DataFrame): training rows with `pickups` and the
                columns in `self.features`.

        Raises:
            ValueError: if `pickups` is not in train.

        Returns:
            Self: the same instance, with `model` trained.
        """
        if "pickups" not in train.columns:
            raise ValueError("missing target column `pickups` in train")

        if "zone_id" in self.features:
            self._zone_categories = sorted(train["zone_id"].unique())

        X, y = self._prepare(train), train["pickups"]
        self.model = lgb.LGBMRegressor(**self.params)
        self.model.fit(X, y)

        return self

    def predict(self, rows: pd.DataFrame) -> np.ndarray:
        """Predict hourly `pickups` for each row.

        Rows keep their order. `pickups` is not needed, so the rows
        can be the test rows with the target already removed.

        Args:
            rows (pd.DataFrame): rows with the columns in `self.features`.

        Raises:
            RuntimeError: if `fit` has not been called.

        Returns:
            np.ndarray: predictions clipped at zero in the same order as `rows`.
        """
        if self.model is None:
            raise RuntimeError("model is not fitted, call fit first")

        X = self._prepare(rows)
        pred = np.clip(self.model.predict(X), 0, None)

        return np.asarray(pred, dtype=float)

    def _prepare(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Select the model features and apply the categorical encoding.

        Args:
            rows (pd.DataFrame): rows with at least the columns in `self.features`.

        Raises:
            ValueError: if any column in `self.features` is not in `rows`.

        Returns:
            pd.DataFrame: copy of `rows` with only `self.features`, in order, and
            categorical columns converted using the categories seen in `fit`.
            Zones not seen in `fit` are encoded as NaN.
        """
        missing = set(self.features) - set(rows.columns.tolist())
        if len(missing) != 0:
            raise ValueError(f"missing feature columns: {sorted(missing)}")

        pre = rows[self.features].copy()

        for cat in CATEGORICAL_FEATURES:
            if cat not in self.features:
                continue

            mask = pre[cat].isin(self._zone_categories)
            pre[cat] = pre[cat].where(mask)
            pre[cat] = pd.Categorical(pre[cat], categories=self._zone_categories)

        return pre

    @property
    def zone_categories(self) -> list | None:
        return self._zone_categories

    @classmethod
    def from_booster(
        cls, booster: lgb.Booster, params: dict, features: list[str], zone_categories: list
    ) -> Self:
        forecaster = cls(params=params, features=features)
        forecaster.model = booster
        forecaster._zone_categories = list(zone_categories)

        return forecaster
