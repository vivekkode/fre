"""SQLAlchemy ORM models.

Schema (star-ish):
    items (dim) + locations (dim) -> sales_daily (fact)
    recommendations / overrides / waste_events capture decisions and outcomes.
"""
from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from freshcast.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    department: Mapped[str] = mapped_column(String(64), index=True)
    unit_cost: Mapped[float] = mapped_column(Float)
    sell_price: Mapped[float] = mapped_column(Float)
    salvage_value: Mapped[float] = mapped_column(Float, default=0.0)
    shelf_life_days: Mapped[int] = mapped_column(Integer, default=3)
    case_pack: Mapped[int] = mapped_column(Integer, default=1)

    sales: Mapped[list[SalesDaily]] = relationship(back_populates="item")


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    region: Mapped[str] = mapped_column(String(64), default="")


class SalesDaily(Base):
    __tablename__ = "sales_daily"
    __table_args__ = (
        UniqueConstraint("item_id", "location_id", "day", name="uq_sales_item_loc_day"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    units_sold: Mapped[float] = mapped_column(Float)
    units_wasted: Mapped[float] = mapped_column(Float, default=0.0)
    on_promo: Mapped[int] = mapped_column(Integer, default=0)
    price: Mapped[float] = mapped_column(Float, default=0.0)
    temp_c: Mapped[float] = mapped_column(Float, default=15.0)

    item: Mapped[Item] = relationship(back_populates="sales")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    target_day: Mapped[date] = mapped_column(Date, index=True)
    recommended_order: Mapped[float] = mapped_column(Float)
    on_hand: Mapped[float] = mapped_column(Float, default=0.0)
    demand_p50: Mapped[float] = mapped_column(Float)
    critical_ratio: Mapped[float] = mapped_column(Float)
    rationale: Mapped[str] = mapped_column(String(1024), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class Override(Base):
    __tablename__ = "overrides"

    id: Mapped[int] = mapped_column(primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id"), index=True
    )
    override_order: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(String(512), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
