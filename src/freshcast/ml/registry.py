"""Persist and load trained forecasters, with metadata.

Artifacts live under settings.model_dir as:
    <name>.pkl    — pickled QuantileForecaster
    <name>.json   — human-readable metadata (version, metrics, trained_at)
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

from freshcast.config import get_settings
from freshcast.ml.forecaster import QuantileForecaster


def _paths(name: str | None = None) -> tuple[Path, Path]:
    settings = get_settings()
    name = name or settings.model_name
    base = Path(settings.model_dir)
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{name}.pkl", base / f"{name}.json"


def save_model(
    model: QuantileForecaster,
    metadata: dict[str, Any] | None = None,
    name: str | None = None,
) -> None:
    model_path, meta_path = _paths(name)
    with model_path.open("wb") as fh:
        pickle.dump(model, fh)
    meta = {
        "version": model.trained_at or "unknown",
        "trained_at": model.trained_at,
        "quantiles": list(model.quantiles),
        **(metadata or {}),
    }
    meta_path.write_text(json.dumps(meta, indent=2))


def load_model(name: str | None = None) -> QuantileForecaster:
    model_path, _ = _paths(name)
    if not model_path.exists():
        raise FileNotFoundError(
            f"No trained model at {model_path}. Run `python scripts/train.py` first."
        )
    with model_path.open("rb") as fh:
        return pickle.load(fh)


def load_metadata(name: str | None = None) -> dict[str, Any]:
    _, meta_path = _paths(name)
    if not meta_path.exists():
        return {}
    return json.loads(meta_path.read_text())


def model_exists(name: str | None = None) -> bool:
    model_path, _ = _paths(name)
    return model_path.exists()
