"""Re-run evaluation on a trained model and print the report.

Usage:
    python scripts/evaluate.py
"""
from __future__ import annotations

import json

import _bootstrap  # noqa: F401
from freshcast.ml import registry


def main() -> None:
    meta = registry.load_metadata()
    if not meta:
        raise SystemExit("No model metadata found. Run scripts/train.py first.")
    print(json.dumps(
        {
            "version": meta.get("version"),
            "forecast_metrics": meta.get("forecast_metrics", {}),
            "waste_simulation": meta.get("waste_simulation", {}),
        },
        indent=2,
    ))


if __name__ == "__main__":
    main()
