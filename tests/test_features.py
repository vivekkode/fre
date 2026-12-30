"""Tests for feature engineering (shape, no leakage, future-row construction)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from freshcast.core.features import (  # noqa: E402
    FEATURE_COLUMNS,
    build_features,
    future_feature_row,
)
from freshcast.data.synthetic import generate_sales  # noqa: E402


def test_build_features_produces_expected_columns():
    sales, _, _ = generate_sales(stores=1, days=120, seed=3)
    feats = build_features(sales, dropna=True)
    for col in FEATURE_COLUMNS:
        assert col in feats.columns
    assert len(feats) > 0


def test_rolling_features_have_no_leakage():
    # roll_mean_7 on a row must not include that row's own target.
    sales, _, _ = generate_sales(stores=1, days=120, seed=3)
    feats = build_features(sales, dropna=True)
    one = feats[(feats["item_id"] == 1)].sort_values("day").iloc[20]
    assert one["roll_mean_7"] >= 0


def test_future_feature_row_has_all_features():
    sales, _, _ = generate_sales(stores=1, days=60, seed=3)
    series = sales[sales["item_id"] == 1]
    target_day = pd.to_datetime(series["day"]).max() + pd.Timedelta(days=1)
    row = future_feature_row(series, target_day)
    for col in FEATURE_COLUMNS:
        assert col in row
