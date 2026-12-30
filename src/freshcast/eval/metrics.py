"""Forecast evaluation metrics.

We report metrics suited to intermittent/scaled retail demand:
  - WAPE  : weighted absolute percentage error (robust to zeros, unlike MAPE).
  - MASE  : mean absolute scaled error vs a seasonal-naive baseline (<1 = beats it).
  - Pinball (quantile) loss: proper scoring rule for the quantile forecasts.
  - Coverage: empirical coverage of a central prediction interval (calibration).
"""
from __future__ import annotations

import numpy as np


def wape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    denom = np.abs(y_true).sum()
    if denom == 0:
        return 0.0
    return float(np.abs(y_true - y_pred).sum() / denom)


def mase(
    y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray, season: int = 7
) -> float:
    """MASE using an in-sample seasonal-naive scale factor."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    y_train = np.asarray(y_train, dtype=float)
    if len(y_train) <= season:
        scale = np.mean(np.abs(np.diff(y_train))) if len(y_train) > 1 else 1.0
    else:
        scale = np.mean(np.abs(y_train[season:] - y_train[:-season]))
    scale = scale if scale > 1e-9 else 1.0
    return float(np.mean(np.abs(y_true - y_pred)) / scale)


def pinball_loss(y_true: np.ndarray, y_pred: np.ndarray, quantile: float) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    diff = y_true - y_pred
    return float(np.mean(np.maximum(quantile * diff, (quantile - 1) * diff)))


def interval_coverage(
    y_true: np.ndarray, lower: np.ndarray, upper: np.ndarray
) -> float:
    y_true = np.asarray(y_true, dtype=float)
    lower = np.asarray(lower, dtype=float)
    upper = np.asarray(upper, dtype=float)
    inside = (y_true >= lower) & (y_true <= upper)
    return float(inside.mean())
