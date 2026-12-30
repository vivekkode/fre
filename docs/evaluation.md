# Evaluation methodology

A successful API call is **not** evidence that the model works. FreshCast is
evaluated on held-out data with proper metrics, and the headline business claim
(waste/cost reduction) is **simulated**, not asserted.

## Forecast accuracy (held-out last N days)

| Metric | What it measures | Good |
|---|---|---|
| **WAPE** | Weighted absolute % error (robust to zeros) | lower |
| **MASE** | Error scaled by in-sample seasonal-naive | **< 1 beats naive** |
| **Pinball loss** (per quantile) | Proper scoring rule for quantile forecasts | lower |
| **80% interval coverage** | Calibration of the [q0.1, q0.9] band | ≈ 0.80 |

Example run (`scripts/train.py --stores 3 --days 540 --holdout-days 60`,
synthetic data; numbers vary by seed/params):

```
wape            ~0.32
mase            ~0.74   (beats seasonal-naive)
coverage_80pct  ~0.73
```

## Waste-reduction simulation

`src/freshcast/eval/simulate.py` replays the holdout with a daily inventory
model (order-up-to policy, FIFO shelf-life expiry) and compares three policies:

- **par_mean** — order up to the trailing 7-day mean (under-orders → lost sales).
- **par_safety** — mean + 1σ safety stock (over-orders → spoilage; mirrors the
  documented habit of buffering to avoid stockouts).
- **freshcast** — newsvendor order-up-to at the item's critical ratio.

**Thesis:** FreshCast should post the **lowest total dollar loss** of the three,
because it orders at the economically optimal point — not merely the lowest
waste (which the under-ordering policy "wins") nor the fewest lost sales (which
the over-ordering policy "wins").

Example run (synthetic; varies by seed):

```
par_mean_cost      ~39,800
par_safety_cost    ~30,100
freshcast_cost     ~30,000   <- lowest
cost_reduction_vs_mean_pct      ~25%
waste_reduction_vs_safety_pct   ~57%   (at essentially equal cost)
```

Read this as: **~25% lower economic loss than an under-ordering baseline, and
~57% less spoilage than an over-ordering baseline at equal cost.**

### Documented simulation assumptions
- Zero order lead time; one review per day.
- Demand is exogenous (markdowns/stockouts don't change the realized demand
  series in the replay).
- Costs: underage = lost gross margin; overage = unit cost minus salvage.

These simplify the sim and would be relaxed in a production backtest (lead
times, substitution effects, fitted price elasticity).

## CI quality gates
`.github/workflows/ci.yml` trains a small model on every push and **fails the
build** if `MASE >= 1.0` or `WAPE >= 0.6` — so regressions in model quality are
caught like any other bug.
