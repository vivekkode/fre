# Notebooks

Exploratory notebooks are intentionally kept out of the core package so the
library stays import-light and testable. Suggested notebooks to add for
exploration (each can import `freshcast` directly):

- `01_eda.ipynb` — explore the synthetic/real demand series, seasonality, promos.
- `02_forecaster_benchmark.ipynb` — LightGBM quantile vs seasonal-naive vs a
  Temporal Fusion Transformer baseline.
- `03_newsvendor_intuition.ipynb` — how the critical ratio shifts the order for
  different item economics.

Run `make seed && make train` first to generate data and a model to explore.
