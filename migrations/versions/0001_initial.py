"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("sku", sa.String(64), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("department", sa.String(64), nullable=False, index=True),
        sa.Column("unit_cost", sa.Float, nullable=False),
        sa.Column("sell_price", sa.Float, nullable=False),
        sa.Column("salvage_value", sa.Float, nullable=False, server_default="0"),
        sa.Column("shelf_life_days", sa.Integer, nullable=False, server_default="3"),
        sa.Column("case_pack", sa.Integer, nullable=False, server_default="1"),
    )
    op.create_index("ix_items_sku", "items", ["sku"], unique=True)

    op.create_table(
        "locations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("region", sa.String(64), nullable=False, server_default=""),
    )
    op.create_index("ix_locations_code", "locations", ["code"], unique=True)

    op.create_table(
        "sales_daily",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("item_id", sa.Integer, sa.ForeignKey("items.id"), nullable=False),
        sa.Column("location_id", sa.Integer, sa.ForeignKey("locations.id"), nullable=False),
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("units_sold", sa.Float, nullable=False),
        sa.Column("units_wasted", sa.Float, nullable=False, server_default="0"),
        sa.Column("on_promo", sa.Integer, nullable=False, server_default="0"),
        sa.Column("price", sa.Float, nullable=False, server_default="0"),
        sa.Column("temp_c", sa.Float, nullable=False, server_default="15"),
        sa.UniqueConstraint("item_id", "location_id", "day", name="uq_sales_item_loc_day"),
    )
    op.create_index("ix_sales_daily_day", "sales_daily", ["day"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("item_id", sa.Integer, sa.ForeignKey("items.id"), nullable=False),
        sa.Column("location_id", sa.Integer, sa.ForeignKey("locations.id"), nullable=False),
        sa.Column("target_day", sa.Date, nullable=False),
        sa.Column("recommended_order", sa.Float, nullable=False),
        sa.Column("on_hand", sa.Float, nullable=False, server_default="0"),
        sa.Column("demand_p50", sa.Float, nullable=False),
        sa.Column("critical_ratio", sa.Float, nullable=False),
        sa.Column("rationale", sa.String(1024), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime, nullable=True),
    )

    op.create_table(
        "overrides",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "recommendation_id",
            sa.Integer,
            sa.ForeignKey("recommendations.id"),
            nullable=False,
        ),
        sa.Column("override_order", sa.Float, nullable=False),
        sa.Column("reason", sa.String(512), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime, nullable=True),
    )


def downgrade() -> None:
    op.drop_table("overrides")
    op.drop_table("recommendations")
    op.drop_index("ix_sales_daily_day", table_name="sales_daily")
    op.drop_table("sales_daily")
    op.drop_index("ix_locations_code", table_name="locations")
    op.drop_table("locations")
    op.drop_index("ix_items_sku", table_name="items")
    op.drop_table("items")
