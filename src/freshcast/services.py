"""Service layer: orchestrates forecaster + optimizer + markdown + explanation.

Kept framework-agnostic (no FastAPI imports) so it is unit-testable and reusable.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from freshcast.core import explain
from freshcast.core.features import future_feature_row
from freshcast.core.markdown import recommend_markdown
from freshcast.core.optimizer import CostParams, optimize_order
from freshcast.ml.forecaster import QuantileForecaster
from freshcast.models import Item, Location, SalesDaily


class SeriesNotFoundError(LookupError):
    pass


def _load_history(db: Session, item: Item, location: Location) -> pd.DataFrame:
    rows = db.execute(
        select(SalesDaily)
        .where(SalesDaily.item_id == item.id, SalesDaily.location_id == location.id)
        .order_by(SalesDaily.day)
    ).scalars().all()
    if not rows:
        raise SeriesNotFoundError(
            f"No sales history for sku={item.sku} location={location.code}"
        )
    return pd.DataFrame(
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
            for r in rows
        ]
    )


def _resolve(db: Session, sku: str, location_code: str) -> tuple[Item, Location]:
    item = db.execute(select(Item).where(Item.sku == sku)).scalar_one_or_none()
    loc = db.execute(
        select(Location).where(Location.code == location_code)
    ).scalar_one_or_none()
    if item is None or loc is None:
        raise SeriesNotFoundError(f"Unknown sku={sku} or location={location_code}")
    return item, loc


def forecast_series(
    db: Session,
    forecaster: QuantileForecaster,
    sku: str,
    location_code: str,
    horizon_days: int,
) -> list[dict]:
    item, loc = _resolve(db, sku, location_code)
    history = _load_history(db, item, loc)
    results: list[dict] = []
    working = history.copy()
    last_day = pd.to_datetime(working["day"]).max()
    for h in range(1, horizon_days + 1):
        target_day = (last_day + pd.Timedelta(days=h)).normalize()
        row = future_feature_row(working, target_day)
        quantiles = forecaster.predict_quantiles(row)
        p50 = quantiles.get(0.5, list(quantiles.values())[len(quantiles) // 2])
        results.append(
            {
                "day": target_day.date(),
                "quantiles": {str(q): round(v, 2) for q, v in quantiles.items()},
                "p50": round(p50, 2),
            }
        )
        # Append the p50 as a pseudo-actual so multi-day lags roll forward.
        working = pd.concat(
            [
                working,
                pd.DataFrame(
                    [
                        {
                            "item_id": item.id,
                            "location_id": loc.id,
                            "day": target_day.date(),
                            "units_sold": results[-1]["p50"],
                            "on_promo": row["on_promo"],
                            "price": row["price"],
                            "temp_c": row["temp_c"],
                        }
                    ]
                ),
            ],
            ignore_index=True,
        )
    return results


def recommend_order(
    db: Session,
    forecaster: QuantileForecaster,
    *,
    sku: str,
    location_code: str,
    target_day: date | None,
    on_hand: float,
    on_hand_shelf_life_days: int | None,
) -> dict:
    item, loc = _resolve(db, sku, location_code)
    history = _load_history(db, item, loc)
    last_day = pd.to_datetime(history["day"]).max()
    target = pd.Timestamp(target_day) if target_day else last_day + pd.Timedelta(days=1)

    row = future_feature_row(history, target.normalize())
    quantiles = forecaster.predict_quantiles(row)
    p50 = quantiles.get(0.5, list(quantiles.values())[len(quantiles) // 2])

    costs = CostParams(
        unit_cost=item.unit_cost,
        sell_price=item.sell_price,
        salvage_value=item.salvage_value,
    )
    decision = optimize_order(
        quantiles=quantiles,
        costs=costs,
        on_hand=on_hand,
        case_pack=item.case_pack,
    )

    remaining_life = (
        on_hand_shelf_life_days
        if on_hand_shelf_life_days is not None
        else item.shelf_life_days
    )
    expected_demand_remaining = p50 * max(remaining_life, 1)
    md = recommend_markdown(
        on_hand=on_hand, expected_demand_remaining_life=expected_demand_remaining
    )

    rationale = explain.build_rationale(
        decision=decision,
        costs=costs,
        on_hand=on_hand,
        demand_p50=p50,
        on_promo=bool(row["on_promo"]),
        is_weekend=bool(row["is_weekend"]),
        markdown=md,
    )

    return {
        "sku": sku,
        "location_code": location_code,
        "target_day": target.date(),
        "recommended_order": decision.recommended_order,
        "order_up_to": round(decision.order_up_to, 2),
        "on_hand": on_hand,
        "demand_p50": round(p50, 2),
        "critical_ratio": round(decision.critical_ratio, 4),
        "expected_cost_at_recommended": round(decision.expected_cost, 2),
        "rationale": rationale,
        "markdown": {
            "recommended": md.recommended,
            "markdown_pct": md.markdown_pct,
            "expected_unsold_units_before": md.expected_unsold_before,
            "expected_unsold_units_after": md.expected_unsold_after,
            "rationale": md.rationale,
        },
    }
