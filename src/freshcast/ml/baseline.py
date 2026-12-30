"""Baseline forecasters used as honest comparison points in evaluation.

A model is only "good" relative to a sensible baseline. We use:
  - SeasonalNaive: predict the value from `season` days ago (default weekly).
  - MovingAverage: predict the trailing mean.
"""
from __future__ import annotations

import numpy as np


class SeasonalNaive:
    def __init__(self, season: int = 7) -> None:
        self.season = season

    def predict_next(self, history: np.ndarray) -> float:
        if len(history) >= self.season:
            return float(history[-self.season])
        return float(history[-1]) if len(history) else 0.0


class MovingAverage:
    def __init__(self, window: int = 7) -> None:
        self.window = window

    def predict_next(self, history: np.ndarray) -> float:
        if not len(history):
            return 0.0
        return float(history[-self.window :].mean())
