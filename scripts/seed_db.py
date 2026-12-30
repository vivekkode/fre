"""Seed the database with synthetic items, locations, and sales history.

Usage:
    python scripts/seed_db.py --stores 3 --days 540
"""
from __future__ import annotations

import argparse

import _bootstrap  # noqa: F401
from freshcast.data.synthetic import generate_sales
from freshcast.db import SessionLocal, init_db
from freshcast.models import Item, Location, SalesDaily


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stores", type=int, default=3)
    parser.add_argument("--days", type=int, default=540)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    init_db()
    sales, items, _ = generate_sales(stores=args.stores, days=args.days, seed=args.seed)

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

        if db.query(SalesDaily).count() == 0:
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
        print(
            f"Seeded {db.query(Item).count()} items, "
            f"{db.query(Location).count()} locations, "
            f"{db.query(SalesDaily).count():,} sales rows."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
