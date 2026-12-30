# Architecture

FreshCast is a modular Python service (FastAPI) with a LightGBM forecasting core,
a newsvendor optimization layer, and a Next.js dashboard.

```mermaid
flowchart LR
    subgraph Ingest
      A[POS / sales CSV or API] --> B[Validation + feature build]
      W[Weather / calendar / promos] --> B
    end
    B --> C[Quantile forecaster\nLightGBM, one model per quantile]
    C --> D[Waste-cost optimizer\nnewsvendor critical fractile]
    D --> E[Order + markdown recommendations]
    E --> F[FastAPI /api/v1]
    F --> G[Next.js dashboard]
    E --> H[(PostgreSQL)]
    G --> I[Manager overrides] --> H
    C --> J[Eval harness:\nWAPE / MASE / pinball + waste sim]
```

## Module map

| Path | Responsibility |
|---|---|
| `src/freshcast/data/synthetic.py` | Deterministic synthetic demand generator |
| `src/freshcast/core/features.py` | Leakage-safe feature engineering (lags, rolling, calendar) |
| `src/freshcast/ml/forecaster.py` | LightGBM quantile forecaster (predictive distribution) |
| `src/freshcast/ml/baseline.py` | Seasonal-naive / moving-average baselines |
| `src/freshcast/core/optimizer.py` | Newsvendor critical-fractile order optimization |
| `src/freshcast/core/markdown.py` | Elasticity-based markdown recommendation |
| `src/freshcast/core/explain.py` | Deterministic plain-English rationale |
| `src/freshcast/eval/` | Forecast metrics + waste-reduction simulation |
| `src/freshcast/services.py` | Orchestration (framework-agnostic) |
| `src/freshcast/api/` | FastAPI routers (thin HTTP layer) |

## Request flow (recommendation)

```mermaid
sequenceDiagram
    participant UI as Next.js dashboard
    participant API as FastAPI
    participant SVC as services.recommend_order
    participant FC as QuantileForecaster
    participant OPT as optimizer + markdown
    UI->>API: POST /recommendations {sku, location, on_hand}
    API->>SVC: resolve item/location, load history
    SVC->>FC: predict_quantiles(future_feature_row)
    FC-->>SVC: {0.1..0.9 demand}
    SVC->>OPT: optimize_order(quantiles, costs, on_hand)
    OPT-->>SVC: order qty + markdown + rationale
    SVC-->>API: RecommendResponse
    API-->>UI: JSON (order, rationale, markdown, critical ratio)
```

## Scale-up path (beyond the demo)

- Swap SQLite → PostgreSQL (already supported via `DATABASE_URL`).
- Move batch scoring/training to Celery workers (Redis broker).
- Add Airflow/dbt only when ingestion grows beyond a single feed.
- Deploy on AWS ECS/Fargate (API + workers), RDS Postgres, S3 for artifacts.
