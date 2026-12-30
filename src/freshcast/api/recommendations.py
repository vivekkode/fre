"""Order-recommendation endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from freshcast import services
from freshcast.api.deps import get_forecaster
from freshcast.db import get_db
from freshcast.ml import registry
from freshcast.ml.forecaster import QuantileForecaster
from freshcast.models import Item, Location, Recommendation
from freshcast.schemas import RecommendRequest, RecommendResponse

router = APIRouter(tags=["recommendations"])


@router.post("/recommendations", response_model=RecommendResponse)
def recommend(
    payload: RecommendRequest,
    db: Session = Depends(get_db),
    forecaster: QuantileForecaster = Depends(get_forecaster),
) -> RecommendResponse:
    try:
        result = services.recommend_order(
            db,
            forecaster,
            sku=payload.sku,
            location_code=payload.location_code,
            target_day=payload.target_day,
            on_hand=payload.on_hand,
            on_hand_shelf_life_days=payload.on_hand_shelf_life_days,
        )
    except services.SeriesNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    # Persist the recommendation for audit / later outcome analysis.
    item = db.query(Item).filter(Item.sku == payload.sku).first()
    loc = db.query(Location).filter(Location.code == payload.location_code).first()
    if item and loc:
        db.add(
            Recommendation(
                item_id=item.id,
                location_id=loc.id,
                target_day=result["target_day"],
                recommended_order=result["recommended_order"],
                on_hand=result["on_hand"],
                demand_p50=result["demand_p50"],
                critical_ratio=result["critical_ratio"],
                rationale=result["rationale"][:1024],
            )
        )
        db.commit()

    meta = registry.load_metadata()
    return RecommendResponse(model_version=str(meta.get("version", "unknown")), **result)
