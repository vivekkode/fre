"""Feature engineering for demand forecasting.

Builds a model-ready frame from daily sales history: calendar features, lags,
rolling statistics, promotion flag, price, and temperature. Designed to work as
a *global* model (one model across many item/location series) so cold-start
items borrow strength from similar series.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LAGS = (1, 7, 14)
ROLL_WINDOWS = (7, 14)
FEATURE_COLUMNS = [
    "dow",
    "month",
    "day_of_year",
    "is_weekend",
    "on_promo",
    "price",
    "temp_c",
    *[f"lag_{lag}" for lag in LAGS],
    *[f"roll_mean_{w}" for w in ROLL_WINDOWS],
    *[f"roll_std_{w}" for w in ROLL_WINDOWS],
]
TARGET = "units_sold"
GROUP_KEYS = ["item_id", "location_id"]


def _calendar_features(frame: pd.DataFrame) -> pd.DataFrame:
    day = pd.to_datetime(frame["day"])
    frame = frame.copy()
    frame["dow"] = day.dt.dayofweek
    frame["month"] = day.dt.month
    frame["day_of_year"] = day.dt.dayofyear
    frame["is_weekend"] = (day.dt.dayofweek >= 5).astype(int)
    return frame


def build_features(frame: pd.DataFrame, *, dropna: bool = True) -> pd.DataFrame:
    """Return a feature frame. Expects columns:
    item_id, location_id, day, units_sold, on_promo, price, temp_c.
    """
    required = {
        "item_id", "location_id", "day", "units_sold", "on_promo", "price", "temp_c",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"missing columns for feature build: {sorted(missing)}")

    frame = frame.sort_values([*GROUP_KEYS, "day"]).reset_index(drop=True)
    frame = _calendar_features(frame)

    grouped = frame.groupby(GROUP_KEYS, group_keys=False)
    for lag in LAGS:
        frame[f"lag_{lag}"] = grouped[TARGET].shift(lag)
    for w in ROLL_WINDOWS:
        # shift(1) so the rolling window never sees the target day (no leakage).
        shifted = grouped[TARGET].shift(1)
        by_series = shifted.groupby([frame["item_id"], frame["location_id"]])
        frame[f"roll_mean_{w}"] = by_series.transform(
            lambda s, win=w: s.rolling(win, min_periods=1).mean()
        )
        frame[f"roll_std_{w}"] = by_series.transform(
            lambda s, win=w: s.rolling(win, min_periods=1).std().fillna(0.0)
        )

    if dropna:
        frame = frame.dropna(subset=[f"lag_{max(LAGS)}"]).reset_index(drop=True)
    else:
        frame = frame.fillna(0.0)
    return frame


def future_feature_row(history: pd.DataFrame, target_day: pd.Timestamp) -> dict:
    """Construct a single feature row for a future day from recent history.

    `history` is one series (single item/location), sorted by day, containing at
    least the recent `units_sold`, `on_promo`, `price`, `temp_c`.
    """
    hist = history.sort_values("day")
    recent = hist[TARGET].to_numpy(dtype=float)
    last = hist.iloc[-1]
    row = {
        "dow": target_day.dayofweek,
        "month": target_day.month,
        "day_of_year": target_day.dayofyear,
        "is_weekend": int(target_day.dayofweek >= 5),
        "on_promo": int(last.get("on_promo", 0)),
        "price": float(last.get("price", 0.0)),
        "temp_c": float(last.get("temp_c", 15.0)),
    }
    for lag in LAGS:
        row[f"lag_{lag}"] = float(recent[-lag]) if len(recent) >= lag else float(
            recent.mean() if len(recent) else 0.0
        )
    for w in ROLL_WINDOWS:
        window = recent[-w:] if len(recent) else np.array([0.0])
        row[f"roll_mean_{w}"] = float(window.mean())
        row[f"roll_std_{w}"] = float(window.std()) if len(window) > 1 else 0.0
    return row
