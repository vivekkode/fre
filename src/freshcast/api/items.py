"""Item and location catalog endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from freshcast.db import get_db
from freshcast.models import Item, Location
from freshcast.schemas import ItemCreate, ItemOut, LocationOut

router = APIRouter(tags=["catalog"])


@router.get("/items", response_model=list[ItemOut])
def list_items(db: Session = Depends(get_db)) -> list[Item]:
    return db.execute(select(Item).order_by(Item.sku)).scalars().all()


@router.post("/items", response_model=ItemOut, status_code=status.HTTP_201_CREATED)
def create_item(payload: ItemCreate, db: Session = Depends(get_db)) -> Item:
    if db.execute(select(Item).where(Item.sku == payload.sku)).scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, f"sku {payload.sku} exists")
    item = Item(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/locations", response_model=list[LocationOut])
def list_locations(db: Session = Depends(get_db)) -> list[Location]:
    return db.execute(select(Location).order_by(Location.code)).scalars().all()
