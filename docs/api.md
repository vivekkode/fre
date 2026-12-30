# API reference

Base URL: `/api/v1`. Interactive docs (Swagger UI) are served at `/docs` and
the OpenAPI schema at `/openapi.json` when the app is running.

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness probe. |
| GET | `/ready` | Readiness; reports whether a model is trained. |
| GET | `/items` | List catalog items. |
| POST | `/items` | Create an item. |
| GET | `/locations` | List locations. |
| POST | `/forecast` | Quantile demand forecast for an item/location over a horizon. |
| POST | `/recommendations` | Order + markdown recommendation with rationale. |
| GET | `/metrics/model` | Latest model version + evaluation metrics. |

## POST /forecast

```json
{ "sku": "STRAWBERRY-1LB", "location_code": "S01", "horizon_days": 7 }
```

Response (truncated):

```json
{
  "sku": "STRAWBERRY-1LB",
  "location_code": "S01",
  "model_version": "2026-12-29T...",
  "forecasts": [
    {"day": "2026-07-02", "quantiles": {"0.1": 31.2, "0.5": 44.0, "0.9": 58.7}, "p50": 44.0}
  ]
}
```

## POST /recommendations

```json
{ "sku": "SALMON-FILLET", "location_code": "S01", "on_hand": 4,
  "on_hand_shelf_life_days": 2 }
```

Response (truncated):

```json
{
  "recommended_order": 12,
  "order_up_to": 15.8,
  "demand_p50": 14.0,
  "critical_ratio": 0.5431,
  "rationale": "Recommend ordering 12 units ... critical ratio 54% ...",
  "markdown": { "recommended": false, "markdown_pct": 0.0, "rationale": "..." }
}
```

Errors: `404` for unknown sku/location; `503` if no model has been trained yet
(run `make train`).
