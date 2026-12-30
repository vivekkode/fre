"""Pydantic request/response models (the API's typed contract)."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ItemBase(BaseModel):
    sku: str
    name: str
    department: str
    unit_cost: float = Field(ge=0)
    sell_price: float = Field(ge=0)
    salvage_value: float = Field(ge=0, default=0.0)
    shelf_life_days: int = Field(ge=1, default=3)
    case_pack: int = Field(ge=1, default=1)


class ItemCreate(ItemBase):
    pass


class ItemOut(ItemBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    region: str


class QuantileForecast(BaseModel):
    day: date
    quantiles: dict[str, float] = Field(
        description="Mapping of quantile level (e.g. '0.5') to predicted units."
    )
    p50: float


class ForecastRequest(BaseModel):
    sku: str
    location_code: str
    horizon_days: int = Field(ge=1, le=28, default=7)


class ForecastResponse(BaseModel):
    sku: str
    location_code: str
    model_version: str
    forecasts: list[QuantileForecast]


class RecommendRequest(BaseModel):
    sku: str
    location_code: str
    target_day: date | None = None
    on_hand: float = Field(ge=0, default=0.0)
    on_hand_shelf_life_days: int | None = Field(
        default=None,
        description="Remaining shelf life of current on-hand stock (days).",
    )


class MarkdownSuggestion(BaseModel):
    recommended: bool
    markdown_pct: float = Field(description="Suggested price reduction, 0..1.")
    expected_unsold_units_before: float
    expected_unsold_units_after: float
    rationale: str


class RecommendResponse(BaseModel):
    sku: str
    location_code: str
    target_day: date
    recommended_order: float
    order_up_to: float
    on_hand: float
    demand_p50: float
    critical_ratio: float
    expected_cost_at_recommended: float
    rationale: str
    markdown: MarkdownSuggestion
    model_version: str


class MetricsResponse(BaseModel):
    model_version: str
    trained_at: str | None
    forecast_metrics: dict[str, float]
    waste_simulation: dict[str, float]
