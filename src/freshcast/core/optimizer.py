"""Waste-cost-aware order optimization (single-period newsvendor model).

The key idea that differentiates FreshCast from accuracy-only forecasting:
a perishable ordering decision is economically *asymmetric*. Ordering one unit
too few costs the lost margin (underage cost, Cu); ordering one too many costs
the spoilage/markdown loss (overage cost, Co). The profit-maximizing order
quantity is the demand quantile at the *critical ratio* CR = Cu / (Cu + Co)
(Arrow–Harris–Marschak newsvendor result).

We read that quantile from the probabilistic forecast (interpolating between the
quantiles the model produces), then subtract usable on-hand inventory to get a
concrete order quantity, rounded to the item's case pack.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CostParams:
    unit_cost: float
    sell_price: float
    salvage_value: float = 0.0

    @property
    def underage_cost(self) -> float:
        """Cost of ordering one unit too few = lost gross margin."""
        return max(self.sell_price - self.unit_cost, 0.0)

    @property
    def overage_cost(self) -> float:
        """Cost of ordering one unit too many = unrecovered cost after salvage."""
        return max(self.unit_cost - self.salvage_value, 0.0)

    @property
    def critical_ratio(self) -> float:
        cu, co = self.underage_cost, self.overage_cost
        denom = cu + co
        if denom <= 0:
            return 0.5
        return cu / denom


@dataclass(frozen=True)
class OrderDecision:
    order_up_to: float
    recommended_order: float
    critical_ratio: float
    target_quantile_units: float
    expected_cost: float


def quantile_from_forecast(quantiles: dict[float, float], ratio: float) -> float:
    """Return the demand value at `ratio` by linear interpolation on the forecast
    quantiles. Clamps to the available range."""
    if not quantiles:
        raise ValueError("quantiles must not be empty")
    levels = sorted(quantiles)
    ratio = min(max(ratio, levels[0]), levels[-1])
    for lo, hi in zip(levels, levels[1:], strict=False):
        if lo <= ratio <= hi:
            if hi == lo:
                return quantiles[lo]
            w = (ratio - lo) / (hi - lo)
            return quantiles[lo] + w * (quantiles[hi] - quantiles[lo])
    # ratio equals the max level
    return quantiles[levels[-1]]


def expected_newsvendor_cost(
    order_qty: float, demand_samples: list[float], costs: CostParams
) -> float:
    """Monte-Carlo expected cost of an order given demand samples.

    Cost = overage_cost * max(order - demand, 0) + underage_cost * max(demand - order, 0)
    """
    if not demand_samples:
        return 0.0
    co, cu = costs.overage_cost, costs.underage_cost
    total = 0.0
    for d in demand_samples:
        total += co * max(order_qty - d, 0.0) + cu * max(d - order_qty, 0.0)
    return total / len(demand_samples)


def optimize_order(
    quantiles: dict[float, float],
    costs: CostParams,
    on_hand: float = 0.0,
    case_pack: int = 1,
    demand_samples: list[float] | None = None,
) -> OrderDecision:
    """Compute the recommended order quantity.

    Args:
        quantiles: forecast demand quantiles {level: units} for the target period.
        costs: item economics.
        on_hand: usable units already in stock.
        case_pack: round the final order up to a multiple of this.
        demand_samples: optional samples for expected-cost reporting.
    """
    cr = costs.critical_ratio
    target = quantile_from_forecast(quantiles, cr)
    order_up_to = max(target, 0.0)
    raw_order = max(order_up_to - on_hand, 0.0)
    if case_pack > 1 and raw_order > 0:
        recommended = math.ceil(raw_order / case_pack) * case_pack
    else:
        recommended = round(raw_order)

    exp_cost = (
        expected_newsvendor_cost(on_hand + recommended, demand_samples, costs)
        if demand_samples
        else 0.0
    )
    return OrderDecision(
        order_up_to=order_up_to,
        recommended_order=float(recommended),
        critical_ratio=cr,
        target_quantile_units=target,
        expected_cost=exp_cost,
    )
