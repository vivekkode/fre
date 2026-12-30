"""Waste-reduction simulation.

Replays a holdout period with a realistic daily inventory model (order-up-to
policy, FIFO shelf-life expiry) and compares two policies:

  * Baseline  — safety-stock par = trailing 7-day mean + k * trailing 7-day std.
                This reflects the documented real-world habit of ordering a buffer
                above average to avoid stockouts (ReFED notes operators "want to
                avoid running out of food during service"), which drives overproduction.
  * FreshCast — newsvendor order-up-to = demand quantile at the item's critical ratio.

We report spoilage units, lost-sale units, and total dollar cost for each, plus
the percentage reduction FreshCast achieves. This is the product's core
"measurable business value" claim — computed, never asserted.

Assumptions (documented): zero order lead time; one review per day; demand is
exogenous (markdowns/stockouts don't alter the realized demand series). These
simplify the sim and are stated in docs/evaluation.md.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from freshcast.core.features import build_features
from freshcast.core.optimizer import CostParams
from freshcast.ml.forecaster import QuantileForecaster


@dataclass
class PolicyResult:
    waste_units: float
    lost_units: float
    sold_units: float
    dollar_cost: float


def simulate_order_up_to(
    actual: np.ndarray,
    order_up_to: np.ndarray,
    shelf_life: int,
    costs: CostParams,
) -> PolicyResult:
    inv: list[list[float]] = []  # [units, days_remaining]
    waste = lost = sold = 0.0
    for t in range(len(actual)):
        on_hand = sum(u for u, _ in inv)
        order = max(float(order_up_to[t]) - on_hand, 0.0)
        if order > 0:
            inv.append([order, float(shelf_life)])

        demand = float(actual[t])
        available = sum(u for u, _ in inv)
        sell = min(demand, available)
        lost += demand - sell

        inv.sort(key=lambda lot: lot[1])  # FIFO: soonest expiry first
        remaining = sell
        for lot in inv:
            if remaining <= 0:
                break
            take = min(lot[0], remaining)
            lot[0] -= take
            remaining -= take
        sold += sell

        for lot in inv:
            lot[1] -= 1
        waste += sum(u for u, r in inv if r <= 0)
        inv = [[u, r] for u, r in inv if r > 0 and u > 1e-9]

    cost = waste * costs.overage_cost + lost * costs.underage_cost
    return PolicyResult(waste, lost, sold, cost)


def run_waste_simulation(
    sales_df: pd.DataFrame,
    items_df: pd.DataFrame,
    forecaster: QuantileForecaster,
    holdout_days: int = 60,
    baseline_safety_k: float = 1.0,
) -> dict[str, float]:
    """Compare FreshCast against two manager heuristics over the last
    `holdout_days` of each series:

      * par_mean   — order up to the trailing 7-day mean (tends to UNDER-order a
                     perishable with a high critical ratio -> lost sales).
      * par_safety — mean + k*std safety stock (tends to OVER-order -> spoilage;
                     reflects the documented "avoid stockouts" habit).
      * freshcast  — newsvendor order-up-to at the item's critical ratio.

    The thesis: FreshCast sits at the economically optimal order quantity, so it
    should achieve the lowest TOTAL DOLLAR LOSS of the three — not merely the
    lowest waste or the lowest lost sales, which either extreme can "win" alone.
    """
    feats = build_features(sales_df, dropna=False)
    cutoff = feats["day"].max() - pd.Timedelta(days=holdout_days)
    item_lookup = items_df.set_index("item_id")

    acc = {
        name: {"cost": 0.0, "waste": 0.0, "lost": 0.0}
        for name in ("par_mean", "par_safety", "freshcast")
    }

    for (item_id, _loc_id), series in feats.groupby(["item_id", "location_id"]):
        series = series.sort_values("day")
        holdout = series[series["day"] > cutoff]
        if len(holdout) < 7:
            continue
        row = item_lookup.loc[item_id]
        costs = CostParams(
            unit_cost=float(row["unit_cost"]),
            sell_price=float(row["sell_price"]),
            salvage_value=float(row["salvage_value"]),
        )
        shelf_life = int(row["shelf_life_days"])
        cr = costs.critical_ratio

        actual = holdout["units_sold"].to_numpy(dtype=float)
        preds = forecaster.predict_frame(holdout)
        qlevels = sorted(forecaster.models_)
        target = np.array(
            [
                _interp_quantile({q: preds.iloc[i][f"q{q}"] for q in qlevels}, cr)
                for i in range(len(holdout))
            ]
        )
        mean_par = holdout["roll_mean_7"].to_numpy(dtype=float)
        safety_par = mean_par + baseline_safety_k * holdout["roll_std_7"].to_numpy(
            dtype=float
        )

        policies = {
            "par_mean": mean_par,
            "par_safety": safety_par,
            "freshcast": target,
        }
        for name, order_up_to in policies.items():
            res = simulate_order_up_to(actual, order_up_to, shelf_life, costs)
            acc[name]["cost"] += res.dollar_cost
            acc[name]["waste"] += res.waste_units
            acc[name]["lost"] += res.lost_units

    def pct_reduction(a: float, b: float) -> float:
        return float(100.0 * (a - b) / a) if a > 0 else 0.0

    out: dict[str, float] = {}
    for name, vals in acc.items():
        out[f"{name}_cost"] = round(vals["cost"], 2)
        out[f"{name}_waste_units"] = round(vals["waste"], 1)
        out[f"{name}_lost_units"] = round(vals["lost"], 1)

    best_baseline_cost = min(acc["par_mean"]["cost"], acc["par_safety"]["cost"])
    out["cost_reduction_vs_mean_pct"] = round(
        pct_reduction(acc["par_mean"]["cost"], acc["freshcast"]["cost"]), 2
    )
    out["cost_reduction_vs_safety_pct"] = round(
        pct_reduction(acc["par_safety"]["cost"], acc["freshcast"]["cost"]), 2
    )
    out["cost_reduction_vs_best_baseline_pct"] = round(
        pct_reduction(best_baseline_cost, acc["freshcast"]["cost"]), 2
    )
    out["waste_reduction_vs_safety_pct"] = round(
        pct_reduction(acc["par_safety"]["waste"], acc["freshcast"]["waste"]), 2
    )
    return out


def _interp_quantile(quantiles: dict[float, float], ratio: float) -> float:
    from freshcast.core.optimizer import quantile_from_forecast

    return quantile_from_forecast(quantiles, ratio)
