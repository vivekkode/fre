export interface Item {
  id: number;
  sku: string;
  name: string;
  department: string;
  unit_cost: number;
  sell_price: number;
  salvage_value: number;
  shelf_life_days: number;
  case_pack: number;
}

export interface LocationItem {
  id: number;
  code: string;
  name: string;
  region: string;
}

export interface QuantileForecast {
  day: string;
  quantiles: Record<string, number>;
  p50: number;
}

export interface ForecastResponse {
  sku: string;
  location_code: string;
  model_version: string;
  forecasts: QuantileForecast[];
}

export interface MarkdownSuggestion {
  recommended: boolean;
  markdown_pct: number;
  expected_unsold_units_before: number;
  expected_unsold_units_after: number;
  rationale: string;
}

export interface RecommendResponse {
  sku: string;
  location_code: string;
  target_day: string;
  recommended_order: number;
  order_up_to: number;
  on_hand: number;
  demand_p50: number;
  critical_ratio: number;
  expected_cost_at_recommended: number;
  rationale: string;
  markdown: MarkdownSuggestion;
  model_version: string;
}

export interface ModelMetrics {
  model_version: string;
  trained_at: string | null;
  forecast_metrics: Record<string, number>;
  waste_simulation: Record<string, number>;
}
