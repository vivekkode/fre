"""Generate a synthetic sales dataset and write it to data/ as CSV.

Usage:
    python scripts/generate_data.py --stores 3 --days 540 --out data/sales.csv
"""
from __future__ import annotations

import argparse

import _bootstrap  # noqa: F401
from freshcast.data.synthetic import generate_sales


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stores", type=int, default=3)
    parser.add_argument("--days", type=int, default=540)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/sales.csv")
    parser.add_argument("--items-out", default="data/items.csv")
    args = parser.parse_args()

    sales, items, _ = generate_sales(stores=args.stores, days=args.days, seed=args.seed)
    sales.to_csv(args.out, index=False)
    items.to_csv(args.items_out, index=False)
    print(f"Wrote {len(sales):,} sales rows to {args.out}")
    print(f"Wrote {len(items):,} items to {args.items_out}")


if __name__ == "__main__":
    main()
