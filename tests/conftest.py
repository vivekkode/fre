"""Test fixtures: an isolated SQLite DB, a small trained model, and a TestClient.

Environment variables are set *before* importing the application so the cached
settings pick up the temp database and model directory.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

_TMP = tempfile.mkdtemp(prefix="freshcast-test-")
os.environ.setdefault("FRESHCAST_DATABASE_URL", f"sqlite:///{_TMP}/test.db")
os.environ.setdefault("FRESHCAST_MODEL_DIR", f"{_TMP}/artifacts")


@pytest.fixture(scope="session")
def small_dataset():
    from freshcast.data.synthetic import generate_sales

    return generate_sales(stores=1, days=160, seed=1)


@pytest.fixture(scope="session")
def trained_forecaster(small_dataset):
    from freshcast.core.features import build_features
    from freshcast.ml import registry
    from freshcast.ml.forecaster import QuantileForecaster

    sales, _items, _ = small_dataset
    feats = build_features(sales, dropna=True)
    model = QuantileForecaster(quantiles=(0.1, 0.5, 0.9), num_boost_round=40)
    model.fit(feats)
    registry.save_model(model, metadata={"forecast_metrics": {}, "waste_simulation": {}})
    return model


@pytest.fixture(scope="session")
def client(small_dataset, trained_forecaster):
    from fastapi.testclient import TestClient

    from freshcast.api.deps import reset_model_cache
    from freshcast.db import SessionLocal, init_db
    from freshcast.main import app
    from freshcast.models import Item, Location, SalesDaily

    init_db()
    sales, items, _ = small_dataset
    db = SessionLocal()
    try:
        if db.query(Item).count() == 0:
            for _, r in items.iterrows():
                db.add(
                    Item(
                        id=int(r["item_id"]),
                        sku=r["sku"],
                        name=r["name"],
                        department=r["department"],
                        unit_cost=float(r["unit_cost"]),
                        sell_price=float(r["sell_price"]),
                        salvage_value=float(r["salvage_value"]),
                        shelf_life_days=int(r["shelf_life_days"]),
                        case_pack=int(r["case_pack"]),
                    )
                )
            for code in sorted(sales["location_code"].unique()):
                db.add(Location(code=code, name=f"Store {code}", region="demo"))
            db.commit()
            db.bulk_save_objects(
                [
                    SalesDaily(
                        item_id=int(r.item_id),
                        location_id=int(r.location_id),
                        day=r.day,
                        units_sold=float(r.units_sold),
                        on_promo=int(r.on_promo),
                        price=float(r.price),
                        temp_c=float(r.temp_c),
                    )
                    for r in sales.itertuples(index=False)
                ]
            )
            db.commit()
    finally:
        db.close()

    reset_model_cache()
    with TestClient(app) as c:
        yield c
