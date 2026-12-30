"""Integration tests for the API (DB + trained model + HTTP)."""
from __future__ import annotations


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ready_reports_model(client):
    r = client.get("/api/v1/ready")
    assert r.status_code == 200
    assert r.json()["model_trained"] is True


def test_list_items(client):
    r = client.get("/api/v1/items")
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 1
    assert "sku" in items[0]


def test_forecast_endpoint(client):
    items = client.get("/api/v1/items").json()
    sku = items[0]["sku"]
    r = client.post(
        "/api/v1/forecast",
        json={"sku": sku, "location_code": "S01", "horizon_days": 7},
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["forecasts"]) == 7
    assert "0.5" in body["forecasts"][0]["quantiles"]


def test_recommendation_endpoint(client):
    items = client.get("/api/v1/items").json()
    sku = items[0]["sku"]
    r = client.post(
        "/api/v1/recommendations",
        json={"sku": sku, "location_code": "S01", "on_hand": 5},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["recommended_order"] >= 0
    assert 0 <= body["critical_ratio"] <= 1
    assert body["rationale"]
    assert "markdown" in body


def test_unknown_sku_404(client):
    r = client.post(
        "/api/v1/recommendations",
        json={"sku": "NOPE", "location_code": "S01", "on_hand": 0},
    )
    assert r.status_code == 404
