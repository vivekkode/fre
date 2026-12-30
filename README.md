# 🥬 FreshCast — Perishable Demand Intelligence

> Probabilistic demand forecasting **+** waste-cost-aware order optimization and
> dynamic markdowns for fresh/perishable retail and foodservice.

![status](https://img.shields.io/badge/status-prototype-blue)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![ci](https://img.shields.io/badge/CI-GitHub%20Actions-informational)

FreshCast turns daily perishable ordering from gut-feel into a decision that
**minimizes expected dollar loss** — cutting both spoilage and stockouts in a
business built on razor-thin margins.

> **Prototype notice.** This is a portfolio/reference implementation that runs on
> **synthetic data**. It is not a production or certified system.

---

## 1. The business problem

In 2024 the US generated ~70M tons of surplus food (~29% of supply); surplus food
was worth **$384B**, of which **$339B** was food *waste* (ReFED). A large share is
driven by ordering decisions made under volatile demand and short shelf lives:
over-order and it spoils; under-order and you lose the sale. Legacy par-level and
moving-average methods treat those two errors as equally bad — but they are not.

## 2. The solution

FreshCast pairs a **probabilistic forecast** with a **newsvendor optimizer**:

1. A LightGBM quantile model predicts the full demand distribution (p10–p90) per
   item / store / day.
2. The optimizer orders to the demand quantile at the item's **critical ratio**
   `Cu / (Cu + Co)` — the profit-maximizing trade-off between lost margin (`Cu`)
   and spoilage (`Co`).
3. A markdown engine flags at-risk stock and sizes a clearance discount.
4. Every recommendation ships with a plain-English rationale.

## 3. Who it's for

| | |
|---|---|
| **Target customers** | Grocery chains (fresh depts), restaurant/foodservice groups, cloud kitchens, distributors |
| **Primary users** | Store/department managers, category buyers, kitchen managers |
| **Secondary users** | Supply-chain & merchandising analysts |

## 4. Features

- 📈 **Probabilistic forecasting** — quantile LightGBM, one global model across series.
- 💸 **Waste-cost-aware ordering** — newsvendor critical-fractile optimization.
- 🏷️ **Dynamic markdowns** — elasticity-based clearance suggestions.
- 🧠 **Explainable** — deterministic, auditable rationale per recommendation.
- 🧪 **Evaluation harness** — WAPE / MASE / pinball + a waste-reduction simulation.
- 🔌 **Clean REST API** (FastAPI, OpenAPI docs) + **Next.js dashboard**.

## 5. Architecture

```mermaid
flowchart LR
    A[POS / sales + promos + weather] --> B[Feature build]
    B --> C[Quantile forecaster\nLightGBM per quantile]
    C --> D[Newsvendor optimizer]
    D --> E[Order + markdown + rationale]
    E --> F[FastAPI /api/v1]
    F --> G[Next.js dashboard]
    E --> H[(PostgreSQL)]
    C --> J[Eval: WAPE/MASE/pinball + waste sim]
```

See [`docs/architecture.md`](docs/architecture.md) for module map and sequence diagrams.

## 6. Tech stack

**Backend:** Python 3.11+, FastAPI, Pydantic, SQLAlchemy, Alembic, LightGBM,
pandas/NumPy. **DB:** SQLite (dev) / PostgreSQL (prod). **Frontend:** Next.js 14,
React 18, TypeScript, Tailwind, Recharts. **Infra:** Docker, docker-compose,
GitHub Actions.

## 7. Quickstart (local, no services needed)

```bash
# 1. Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

make seed        # generate synthetic data into a local SQLite DB
make train       # train the forecaster + run evaluation (writes artifacts/)
make run         # serve the API at http://localhost:8000  (docs at /docs)

# 2. Frontend (in a second terminal)
cd frontend
cp .env.local.example .env.local
npm install
npm run dev      # http://localhost:3000
```

### Or the whole stack with Docker

```bash
docker compose up --build
# API:       http://localhost:8000/docs
# Dashboard: http://localhost:3000
```
The API container auto-runs migrations, seeds demo data, and trains a model on
first boot (see `docker/entrypoint.sh`).

## 8. Configuration

All config is environment-based with safe defaults (see [`.env.example`](.env.example)).
Key vars: `FRESHCAST_DATABASE_URL`, `FRESHCAST_MODEL_DIR`,
`NEXT_PUBLIC_API_BASE_URL`. **No secrets are committed.**

## 9. API

Base path `/api/v1`; interactive docs at `/docs`. Full reference:
[`docs/api.md`](docs/api.md).

```
GET  /health              GET  /ready
GET  /items   POST /items GET  /locations
POST /forecast            POST /recommendations
GET  /metrics/model
```

## 10. AI methodology

- **Model:** gradient-boosted quantile regression (LightGBM), one booster per
  quantile, trained as a single global model; non-crossing enforced.
- **Decision rule:** single-period newsvendor (critical fractile) — encodes the
  asymmetric economics directly.
- **Why not deep learning by default?** LightGBM is SOTA on tabular/intermittent
  demand, trains in seconds, and is interpretable. A TFT benchmark is a documented
  next step. See [`docs/adr/0001-forecasting-and-optimization.md`](docs/adr/0001-forecasting-and-optimization.md).

## 11. Evaluation results

Metrics are computed on a held-out window; the business claim is **simulated**, not
asserted. Representative synthetic run (`--stores 3 --days 540 --holdout-days 60`):

| Metric | Value | Note |
|---|---|---|
| WAPE | ~0.32 | weighted abs. % error |
| **MASE** | **~0.74** | **< 1 → beats seasonal-naive** |
| 80% interval coverage | ~0.73 | calibration of p10–p90 |
| Cost vs under-ordering (mean-par) baseline | **~−25%** | lower total dollar loss |
| Waste vs over-ordering (safety-par) baseline | **~−57%** | at ~equal cost |

FreshCast posts the **lowest total dollar loss of all three policies** — the point
of the newsvendor approach. Methodology & assumptions: [`docs/evaluation.md`](docs/evaluation.md).
CI **fails the build** if `MASE ≥ 1.0` or `WAPE ≥ 0.6`.

## 12. Demo / screenshots

Run the stack (section 7) and open `http://localhost:3000/dashboard`:
pick an item + store, enter on-hand units, and get a recommendation with its
14-day forecast band, critical ratio, rationale, and any markdown alert. The API's
Swagger UI (`/docs`) lets you exercise every endpoint directly.

## 13. Security

Env-based secrets (never committed), input validation via Pydantic, least-privilege
DB usage, structured logging, pinned dependencies, and CI linting. See
`docs/architecture.md` for the production hardening path (authN/Z, rate limiting).

## 14. Known limitations

- Synthetic data by default; real datasets (M5, Favorita) map onto the schema
  (see [`data/README.md`](data/README.md)).
- Markdown elasticity is an assumption (−1.5), not fitted from markdown history.
- Simulation assumes zero lead time, daily review, and exogenous demand.
- Single-period newsvendor (not multi-echelon / multi-period inventory).
- AuthN/Z is scaffolded, not production-grade.

## 15. Roadmap

- Fit price elasticity from historical markdown events.
- TFT / DeepAR probabilistic benchmark.
- Multi-period inventory with lead times and substitution effects.
- Promo-aware uplift modeling; weather API integration.
- Online override feedback loop → periodic retraining.

## License

MIT — see [LICENSE](LICENSE).
