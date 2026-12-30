"""Unit tests for the newsvendor optimizer."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshcast.core.optimizer import (  # noqa: E402
    CostParams,
    optimize_order,
    quantile_from_forecast,
)


def test_critical_ratio_high_margin_low_spoilage():
    # High margin, cheap to waste -> order aggressively (CR high).
    costs = CostParams(unit_cost=1.0, sell_price=5.0, salvage_value=0.9)
    assert costs.underage_cost == 4.0
    assert abs(costs.overage_cost - 0.1) < 1e-9
    assert costs.critical_ratio > 0.9


def test_critical_ratio_low_margin_expensive_waste():
    costs = CostParams(unit_cost=4.0, sell_price=4.5, salvage_value=0.0)
    # Cu=0.5, Co=4.0 -> CR small -> conservative ordering.
    assert costs.critical_ratio < 0.2


def test_quantile_interpolation():
    q = {0.1: 10.0, 0.5: 20.0, 0.9: 30.0}
    assert quantile_from_forecast(q, 0.5) == 20.0
    # halfway between 0.1 and 0.5 -> halfway between 10 and 20
    assert abs(quantile_from_forecast(q, 0.3) - 15.0) < 1e-9


def test_optimize_subtracts_on_hand_and_rounds_to_case_pack():
    q = {0.1: 10.0, 0.5: 20.0, 0.9: 40.0}
    costs = CostParams(unit_cost=1.0, sell_price=5.0, salvage_value=0.9)  # CR high
    decision = optimize_order(q, costs, on_hand=5.0, case_pack=6)
    assert decision.recommended_order % 6 == 0
    assert decision.order_up_to >= 30.0  # high CR pushes toward upper quantile


def test_higher_critical_ratio_orders_more():
    q = {0.1: 10.0, 0.5: 20.0, 0.9: 40.0}
    conservative = optimize_order(
        q, CostParams(unit_cost=4.0, sell_price=4.5, salvage_value=0.0)
    )
    aggressive = optimize_order(
        q, CostParams(unit_cost=1.0, sell_price=5.0, salvage_value=0.9)
    )
    assert aggressive.order_up_to > conservative.order_up_to
