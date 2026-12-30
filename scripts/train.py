"""Train the quantile forecaster, evaluate it, and persist the model + metrics.

Pipeline:
  1. Load synthetic data (or --from-db).
  2. Build features; time-based split into train / holdout.
  3. Fit the LightGBM quantile models on train.
  4. Evaluate point + probabilistic accuracy on the holdout.
  5. Run the waste-reduction simulation (FreshCast vs par-level baseline).
  6. Save model artifact + metadata (versioned, with metrics) to the registry.

Usage:
    python scripts/train.py --stores 3 --days 540 --holdout-days 60
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

import _bootstrap  # noqa: F401
from freshcast.config import get_settings
from freshcast.core.features import TARGET, build_features
from freshcast.data.synthetic import generate_sales
from freshcast.eval.metrics import interval_coverage, mase, pinball_loss, wape
from freshcast.eval.simulate import run_waste_simulation
from freshcast.ml import registry
from freshcast.ml.forecaster import QuantileForecaster


def _load_from_db() -> tuple[pd.DataFrame, pd.DataFrame]:
    from freshcast.db import SessionLocal
    from freshcast.models import Item, SalesDaily

    db = SessionLocal()
    try:
        sales = pd.DataFrame(
            [
                {
                    "item_id": r.item_id,
                    "location_id": r.location_id,
                    "day": r.day,
                    "units_sold": r.units_sold,
                    "on_promo": r.on_promo,
                    "price": r.price,
                    "temp_c": r.temp_c,
                }
                for r in db.query(SalesDaily).all()
            ]
        )
        items = pd.DataFrame(
            [
                {
                    "item_id": i.id,
                    "sku": i.sku,
                    "name": i.name,
                    "department": i.department,
                    "unit_cost": i.unit_cost,
                    "sell_price": i.sell_price,
                    "salvage_value": i.salvage_value,
                    "shelf_life_days": i.shelf_life_days,
                    "case_pack": i.case_pack,
                }
                for i in db.query(Item).all()
            ]
        )
        return sales, items
    finally:
        db.close()


def evaluate_forecaster(
    forecaster: QuantileForecaster, feats: pd.DataFrame, holdout_days: int
) -> dict[str, float]:
    cutoff = feats["day"].max() - pd.Timedelta(days=holdout_days)
    holdout = feats[feats["day"] > cutoff]
    train = feats[feats["day"] <= cutoff]

    preds = forecaster.predict_frame(holdout)
    y_true = holdout[TARGET].to_numpy(dtype=float)
    p50 = preds["q0.5"].to_numpy(dtype=float)

    metrics = {
        "wape": round(wape(y_true, p50), 4),
        "mase": round(mase(y_true, p50, train[TARGET].to_numpy(dtype=float)), 4),
        "coverage_80pct": round(
            interval_coverage(
                y_true, preds["q0.1"].to_numpy(), preds["q0.9"].to_numpy()
            ),
            4,
        ),
        "n_holdout": int(len(holdout)),
    }
    for q in forecaster.quantiles:
        metrics[f"pinball_q{q}"] = round(
            pinball_loss(y_true, preds[f"q{q}"].to_numpy(), q), 4
        )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stores", type=int, default=3)
    parser.add_argument("--days", type=int, default=540)
    parser.add_argument("--holdout-days", type=int, default=60)
    parser.add_argument("--num-boost-round", type=int, default=200)
    parser.add_argument("--from-db", action="store_true")
    parser.add_argument("--report-out", default="artifacts/eval_report.json")
    args = parser.parse_args()

    if args.from_db:
        sales, items = _load_from_db()
    else:
        sales, items, _ = generate_sales(stores=args.stores, days=args.days)

    print(f"Loaded {len(sales):,} sales rows across {items.shape[0]} items.")
    feats = build_features(sales, dropna=True)

    cutoff = feats["day"].max() - pd.Timedelta(days=args.holdout_days)
    train = feats[feats["day"] <= cutoff]
    print(f"Training on {len(train):,} rows (holdout = last {args.holdout_days} days)...")

    settings = get_settings()
    forecaster = QuantileForecaster(
        quantiles=settings.quantiles, num_boost_round=args.num_boost_round
    )
    forecaster.fit(train)

    forecast_metrics = evaluate_forecaster(forecaster, feats, args.holdout_days)
    print("Forecast metrics:", json.dumps(forecast_metrics, indent=2))

    print("Running waste-reduction simulation...")
    waste = run_waste_simulation(sales, items, forecaster, holdout_days=args.holdout_days)
    print("Waste simulation:", json.dumps(waste, indent=2))

    registry.save_model(
        forecaster,
        metadata={"forecast_metrics": forecast_metrics, "waste_simulation": waste},
    )
    report = {"forecast_metrics": forecast_metrics, "waste_simulation": waste}
    from pathlib import Path

    Path(args.report_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report_out).write_text(json.dumps(report, indent=2))
    print(f"Saved model to '{settings.model_dir}' and report to '{args.report_out}'.")


if __name__ == "__main__":
    main()
