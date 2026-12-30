# Data

FreshCast ships with a **deterministic synthetic data generator**
(`src/freshcast/data/synthetic.py`) so the project runs end-to-end with no
external downloads and no licensing concerns.

```bash
python scripts/generate_data.py --stores 3 --days 540 --out data/sales.csv
```

The synthetic series mirror the *shape* of real fresh-retail demand (weekly
seasonality, promotion spikes, weather sensitivity, over-dispersed counts) so
the modeling and optimization code is exercised realistically.

## Using real public datasets

The feature pipeline expects columns: `item_id, location_id, day, units_sold,
on_promo, price, temp_c`. Two well-known public datasets map cleanly onto it and
are recommended for deeper experiments (download separately, respecting their
licenses — they are **not** redistributed here):

- **M5 Forecasting – Accuracy** (Walmart hierarchical daily unit sales), Kaggle.
- **Corporación Favorita Grocery Sales Forecasting**, Kaggle.

Map each dataset's item/store/date/units columns to the schema above, add a
promotion flag and (optionally) weather, and point `scripts/train.py` at it.

No real, personal, or proprietary data is included in this repository.
