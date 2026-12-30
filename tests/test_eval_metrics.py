"""Tests for evaluation metrics."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from freshcast.eval.metrics import (  # noqa: E402
    interval_coverage,
    mase,
    pinball_loss,
    wape,
)


def test_wape_perfect_forecast_is_zero():
    y = np.array([1.0, 2.0, 3.0])
    assert wape(y, y) == 0.0


def test_wape_scales_with_error():
    y = np.array([10.0, 10.0])
    assert abs(wape(y, np.array([9.0, 11.0])) - 0.1) < 1e-9


def test_pinball_asymmetry():
    y = np.array([10.0])
    # Under-prediction penalised more at high quantiles.
    under_high = pinball_loss(y, np.array([8.0]), 0.9)
    over_high = pinball_loss(y, np.array([12.0]), 0.9)
    assert under_high > over_high


def test_mase_relative_to_naive():
    train = np.array([1.0, 2.0, 1.0, 2.0, 1.0, 2.0, 1.0, 2.0])
    y = np.array([1.0, 2.0])
    assert mase(y, y, train, season=2) == 0.0


def test_coverage_bounds():
    y = np.array([5.0, 5.0, 5.0, 5.0])
    lo = np.array([0.0, 0.0, 6.0, 6.0])
    hi = np.array([10.0, 10.0, 10.0, 10.0])
    assert interval_coverage(y, lo, hi) == 0.5
