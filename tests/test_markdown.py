"""Unit tests for the markdown engine."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshcast.core.markdown import recommend_markdown  # noqa: E402


def test_no_markdown_when_demand_covers_stock():
    result = recommend_markdown(on_hand=10, expected_demand_remaining_life=15)
    assert result.recommended is False
    assert result.markdown_pct == 0.0


def test_markdown_recommended_when_overstocked():
    result = recommend_markdown(on_hand=30, expected_demand_remaining_life=10)
    assert result.recommended is True
    assert 0 < result.markdown_pct <= 0.5
    assert result.expected_unsold_before > 0


def test_markdown_capped_at_max():
    result = recommend_markdown(on_hand=1000, expected_demand_remaining_life=1)
    assert result.markdown_pct <= 0.5
