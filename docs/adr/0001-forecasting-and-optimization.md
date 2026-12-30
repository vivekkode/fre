# ADR 0001 — Quantile gradient boosting + newsvendor optimization

- **Status:** Accepted
- **Date:** 2026-12-29

## Context
Perishable ordering needs (a) a demand *distribution*, not a point estimate, and
(b) a decision rule that respects the asymmetric economics of spoilage vs
stockout. We must be able to run end-to-end on commodity hardware for a demo.

## Decision
1. **Forecaster:** LightGBM with the quantile objective, one model per quantile
   level, trained as a single *global* model across all item/location series.
2. **Optimizer:** single-period newsvendor — order to the demand quantile at the
   critical ratio `Cu / (Cu + Co)`.
3. **Explanations:** deterministic, rule-based (no LLM) for cost, reproducibility,
   and auditability at the point of decision.

## Rationale
- Gradient-boosted trees are state-of-the-art on tabular/intermittent retail
  demand, train in seconds, and are easy to introspect — ideal for a demo and a
  strong production baseline.
- A global model lets sparse/new items borrow strength from similar series.
- The newsvendor result directly encodes the business objective (minimize
  expected dollar loss), which is the product's core differentiator over
  accuracy-only forecasting.

## Alternatives considered
- **Deep probabilistic models (Temporal Fusion Transformer, DeepAR):** stronger
  on long-range/covariate-rich problems but heavier to train/serve; documented as
  a future benchmark (see `notebooks/`).
- **Classical statistical models (ARIMA/ETS):** weak on promotions and
  cross-series learning.
- **Point forecast + fixed safety stock:** ignores item-specific economics; this
  is exactly the baseline FreshCast beats in the waste simulation.

## Consequences
- Need to maintain K boosters (one per quantile) and enforce non-crossing.
- Markdown elasticity is an assumption until fitted from markdown history.
