"""Plain-English rationale generation for order recommendations.

Explanations are rule-based and deterministic (no LLM required) so they are
cheap, reproducible, and auditable for the frontline user who acts on them.
"""
from __future__ import annotations

from freshcast.core.markdown import MarkdownResult
from freshcast.core.optimizer import CostParams, OrderDecision


def build_rationale(
    *,
    decision: OrderDecision,
    costs: CostParams,
    on_hand: float,
    demand_p50: float,
    on_promo: bool,
    is_weekend: bool,
    markdown: MarkdownResult,
) -> str:
    parts: list[str] = []
    parts.append(
        f"Recommend ordering {decision.recommended_order:.0f} units "
        f"(order-up-to {decision.order_up_to:.0f}, on-hand {on_hand:.0f})."
    )
    skew = decision.critical_ratio
    if skew > 0.6:
        bias = "lost-sale cost outweighs spoilage cost"
    elif skew < 0.4:
        bias = "spoilage cost outweighs lost-sale cost"
    else:
        bias = "lost-sale and spoilage costs are roughly balanced"
    parts.append(
        f"Target service level = critical ratio {skew:.0%} "
        f"(margin ${costs.underage_cost:.2f} vs spoilage ${costs.overage_cost:.2f}; "
        f"{bias})."
    )
    parts.append(f"Median demand forecast is {demand_p50:.0f} units.")
    drivers = []
    if on_promo:
        drivers.append("an active promotion")
    if is_weekend:
        drivers.append("weekend uplift")
    if drivers:
        parts.append("Demand drivers considered: " + ", ".join(drivers) + ".")
    if markdown.recommended:
        parts.append(
            f"Markdown alert: {markdown.markdown_pct:.0%} off suggested — "
            + markdown.rationale
        )
    return " ".join(parts)
