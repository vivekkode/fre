"""Deterministic synthetic fresh-demand generator.

Produces realistic daily unit sales for a catalog of perishable items across
stores, with weekly seasonality, promotion spikes, a weather effect, mild trend,
and over-dispersed (negative-binomial) noise. Deterministic given a seed so demos
and tests are reproducible. This mirrors the shape of public datasets (M5,
Corporación Favorita) without redistributing them.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

DEPARTMENTS = ["produce", "bakery", "meat", "deli", "seafood"]


@dataclass(frozen=True)
class ItemSpec:
    sku: str
    name: str
    department: str
    unit_cost: float
    sell_price: float
    salvage_value: float
    shelf_life_days: int
    case_pack: int
    base_demand: float
    weekend_uplift: float
    promo_uplift: float
    temp_sensitivity: float  # units per degree C above 15C


def default_catalog() -> list[ItemSpec]:
    rng = np.random.default_rng(7)
    catalog: list[ItemSpec] = []
    templates = [
        ("STRAWBERRY-1LB", "Strawberries 1lb", "produce", 1.80, 3.99, 0.20, 3, 8, 40, 1.4, 1.8, 1.2),
        ("BAGUETTE", "Artisan Baguette", "bakery", 0.55, 2.49, 0.0, 1, 12, 55, 1.3, 1.5, -0.3),
        ("GROUND-BEEF-1LB", "Ground Beef 1lb", "meat", 3.20, 5.99, 1.50, 4, 6, 30, 1.5, 1.6, 0.4),
        ("ROTISSERIE", "Rotisserie Chicken", "deli", 3.90, 7.99, 0.0, 1, 4, 25, 1.6, 1.4, -0.2),
        ("SALMON-FILLET", "Salmon Fillet 6oz", "seafood", 4.50, 9.99, 1.00, 2, 6, 18, 1.5, 1.7, 0.1),
        ("SPRING-MIX", "Spring Mix 5oz", "produce", 1.10, 3.49, 0.10, 5, 10, 35, 1.2, 1.6, 0.8),
        ("CROISSANT-4PK", "Croissant 4pk", "bakery", 1.40, 4.49, 0.0, 2, 10, 28, 1.4, 1.5, -0.2),
        ("CHICKEN-BREAST", "Chicken Breast 1lb", "meat", 2.60, 4.99, 1.20, 4, 8, 42, 1.3, 1.5, 0.2),
    ]
    for sku, name, dept, cost, price, salvage, life, pack, base, we, promo, temp in templates:
        jitter = float(rng.uniform(0.85, 1.15))
        catalog.append(
            ItemSpec(
                sku=sku,
                name=name,
                department=dept,
                unit_cost=cost,
                sell_price=price,
                salvage_value=salvage,
                shelf_life_days=life,
                case_pack=pack,
                base_demand=base * jitter,
                weekend_uplift=we,
                promo_uplift=promo,
                temp_sensitivity=temp,
            )
        )
    return catalog


def _nb_sample(mean: float, dispersion: float, rng: np.random.Generator) -> int:
    """Negative-binomial sample parameterised by mean and dispersion (>0).
    Larger dispersion -> closer to Poisson. Captures demand over-dispersion."""
    mean = max(mean, 0.01)
    r = dispersion
    p = r / (r + mean)
    return int(rng.negative_binomial(r, p))


def generate_sales(
    *,
    stores: int = 3,
    days: int = 540,
    end: date | None = None,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, list[ItemSpec]]:
    """Return (sales_df, items_df, catalog).

    sales_df columns: item_id, location_id, sku, location_code, day, units_sold,
    on_promo, price, temp_c.
    """
    rng = np.random.default_rng(seed)
    catalog = default_catalog()
    end = end or date.today()
    start = end - timedelta(days=days - 1)
    all_days = [start + timedelta(days=i) for i in range(days)]

    items_df = pd.DataFrame(
        [
            {
                "item_id": idx + 1,
                "sku": spec.sku,
                "name": spec.name,
                "department": spec.department,
                "unit_cost": spec.unit_cost,
                "sell_price": spec.sell_price,
                "salvage_value": spec.salvage_value,
                "shelf_life_days": spec.shelf_life_days,
                "case_pack": spec.case_pack,
            }
            for idx, spec in enumerate(catalog)
        ]
    )

    # Seasonal temperature curve across the year (northern hemisphere-ish).
    def temp_for(d: date) -> float:
        doy = d.timetuple().tm_yday
        return 15.0 + 12.0 * np.sin(2 * np.pi * (doy - 110) / 365.0)

    rows: list[dict] = []
    for store in range(1, stores + 1):
        store_scale = float(rng.uniform(0.7, 1.3))
        for idx, spec in enumerate(catalog):
            item_id = idx + 1
            # Promotions: ~ every 3 weeks, lasting 2 days.
            promo_days = set()
            d0 = 0
            while d0 < days:
                if rng.random() < 0.9:
                    for k in range(2):
                        if d0 + k < days:
                            promo_days.add(d0 + k)
                d0 += int(rng.integers(18, 26))
            trend = np.linspace(1.0, float(rng.uniform(1.0, 1.25)), days)
            for di, d in enumerate(all_days):
                temp = temp_for(d)
                mean = spec.base_demand * store_scale * trend[di]
                if d.weekday() >= 5:
                    mean *= spec.weekend_uplift
                on_promo = 1 if di in promo_days else 0
                if on_promo:
                    mean *= spec.promo_uplift
                mean += spec.temp_sensitivity * max(temp - 15.0, 0.0)
                mean = max(mean, 0.1)
                units = _nb_sample(mean, dispersion=8.0, rng=rng)
                price = round(
                    spec.sell_price * (0.8 if on_promo else 1.0), 2
                )
                rows.append(
                    {
                        "item_id": item_id,
                        "location_id": store,
                        "sku": spec.sku,
                        "location_code": f"S{store:02d}",
                        "day": d,
                        "units_sold": float(units),
                        "on_promo": on_promo,
                        "price": price,
                        "temp_c": round(float(temp), 1),
                    }
                )
    sales_df = pd.DataFrame(rows)
    return sales_df, items_df, catalog
