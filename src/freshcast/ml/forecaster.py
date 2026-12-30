"""Probabilistic demand forecaster: gradient-boosted quantile regression.

We train one LightGBM model per quantile level with the pinball (quantile) loss.
Together they produce a predictive *distribution* per item/location/day rather
than a single point — which is exactly what the newsvendor optimizer needs.

LightGBM is chosen over a deep model as the default because it is state-of-the-art
on tabular/intermittent demand, trains in seconds on commodity hardware, and is
easy to introspect. A Temporal Fusion Transformer benchmark is documented as a
future comparison (see docs/adr/0001).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC

import lightgbm as lgb
import numpy as np
import pandas as pd

from freshcast.core.features import FEATURE_COLUMNS, TARGET

DEFAULT_PARAMS: dict = {
    "objective": "quantile",
    "metric": "quantile",
    "num_leaves": 31,
    "learning_rate": 0.05,
    "min_data_in_leaf": 20,
    "feature_fraction": 0.9,
    "bagging_fraction": 0.9,
    "bagging_freq": 1,
    "verbosity": -1,
}


@dataclass
class QuantileForecaster:
    quantiles: tuple[float, ...] = (0.1, 0.25, 0.5, 0.75, 0.9)
    num_boost_round: int = 200
    params: dict = field(default_factory=lambda: dict(DEFAULT_PARAMS))
    models_: dict[float, lgb.Booster] = field(default_factory=dict)
    feature_columns: list[str] = field(default_factory=lambda: list(FEATURE_COLUMNS))
    trained_at: str | None = None

    def fit(self, frame: pd.DataFrame) -> QuantileForecaster:
        X = frame[self.feature_columns]
        y = frame[TARGET]
        dataset = lgb.Dataset(X, label=y, free_raw_data=False)
        self.models_ = {}
        for q in self.quantiles:
            params = dict(self.params)
            params["alpha"] = q
            booster = lgb.train(
                params,
                dataset,
                num_boost_round=self.num_boost_round,
            )
            self.models_[q] = booster
        from datetime import datetime

        self.trained_at = datetime.now(UTC).isoformat()
        return self

    def predict_quantiles(self, feature_row: dict) -> dict[float, float]:
        """Predict all quantiles for a single feature row. Enforces monotonicity
        (sorting) so that higher quantiles are never below lower ones."""
        if not self.models_:
            raise RuntimeError("forecaster is not trained")
        X = pd.DataFrame([feature_row])[self.feature_columns]
        preds = {q: max(float(m.predict(X)[0]), 0.0) for q, m in self.models_.items()}
        # Enforce non-crossing quantiles.
        levels = sorted(preds)
        values = np.maximum.accumulate([preds[q] for q in levels])
        return {q: float(v) for q, v in zip(levels, values, strict=False)}

    def predict_frame(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Vectorized quantile prediction over a feature frame."""
        X = frame[self.feature_columns]
        out = pd.DataFrame(index=frame.index)
        for q, m in self.models_.items():
            out[f"q{q}"] = np.maximum(m.predict(X), 0.0)
        # non-crossing
        qcols = [f"q{q}" for q in sorted(self.models_)]
        out[qcols] = np.maximum.accumulate(out[qcols].to_numpy(), axis=1)
        return out
