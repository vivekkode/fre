import type {
  ForecastResponse,
  Item,
  LocationItem,
  ModelMetrics,
  RecommendResponse,
} from "./types";

const BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API ${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  base: BASE,
  listItems: () => request<Item[]>("/items"),
  listLocations: () => request<LocationItem[]>("/locations"),
  forecast: (sku: string, location_code: string, horizon_days = 7) =>
    request<ForecastResponse>("/forecast", {
      method: "POST",
      body: JSON.stringify({ sku, location_code, horizon_days }),
    }),
  recommend: (sku: string, location_code: string, on_hand: number) =>
    request<RecommendResponse>("/recommendations", {
      method: "POST",
      body: JSON.stringify({ sku, location_code, on_hand }),
    }),
  metrics: () => request<ModelMetrics>("/metrics/model"),
};
