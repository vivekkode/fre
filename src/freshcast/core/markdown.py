"""Dynamic markdown recommendations for at-risk perishable inventory.

When on-hand stock with limited remaining shelf life is projected to exceed the
demand it can meet before expiry, a timely markdown can clear it at a smaller
loss than spoilage. We size the markdown using a transparent constant-elasticity
demand model:

    demand_multiplier = (1 - markdown_pct) ** price_elasticity      (elasticity < 0)

The default elasticity (-1.5) is a *documented assumption*, not a fitted value;
in production it would be estimated per category from historical markdown events.
"""
from __future__ import annotations

from dataclasses import dataclass

DEFAULT_ELASTICITY = -1.5
MAX_MARKDOWN = 0.5  # never recommend deeper than 50% off by default


@dataclass(frozen=True)
class MarkdownResult:
    recommended: bool
    markdown_pct: float
    expected_unsold_before: float
    expected_unsold_after: float
    rationale: str


def _demand_multiplier(markdown_pct: float, elasticity: float) -> float:
    base = max(1.0 - markdown_pct, 1e-6)
    return base**elasticity


def recommend_markdown(
    on_hand: float,
    expected_demand_remaining_life: float,
    elasticity: float = DEFAULT_ELASTICITY,
    max_markdown: float = MAX_MARKDOWN,
    step: float = 0.05,
) -> MarkdownResult:
    """Suggest the smallest markdown that clears projected unsold units.

    Args:
        on_hand: units in stock.
        expected_demand_remaining_life: expected demand before the stock expires
            (at the current, non-marked-down price).
    """
    unsold_before = max(on_hand - expected_demand_remaining_life, 0.0)
    if unsold_before <= 0:
        return MarkdownResult(
            recommended=False,
            markdown_pct=0.0,
            expected_unsold_before=0.0,
            expected_unsold_after=0.0,
            rationale=(
                "Projected demand covers on-hand stock before expiry; no markdown "
                "needed."
            ),
        )

    pct = step
    while pct <= max_markdown:
        lifted = expected_demand_remaining_life * _demand_multiplier(pct, elasticity)
        unsold_after = max(on_hand - lifted, 0.0)
        if unsold_after <= 0:
            return MarkdownResult(
                recommended=True,
                markdown_pct=round(pct, 2),
                expected_unsold_before=round(unsold_before, 2),
                expected_unsold_after=0.0,
                rationale=(
                    f"~{unsold_before:.0f} units projected to spoil before expiry. "
                    f"A {pct:.0%} markdown lifts expected demand enough to clear "
                    f"the stock (assumed elasticity {elasticity})."
                ),
            )
        pct += step

    # Even max markdown does not fully clear; recommend the cap.
    lifted = expected_demand_remaining_life * _demand_multiplier(max_markdown, elasticity)
    unsold_after = max(on_hand - lifted, 0.0)
    return MarkdownResult(
        recommended=True,
        markdown_pct=round(max_markdown, 2),
        expected_unsold_before=round(unsold_before, 2),
        expected_unsold_after=round(unsold_after, 2),
        rationale=(
            f"~{unsold_before:.0f} units projected to spoil. Recommending the maximum "
            f"{max_markdown:.0%} markdown; ~{unsold_after:.0f} units may still remain."
        ),
    )
