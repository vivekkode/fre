"use client";

import { useEffect, useState } from "react";

import { ForecastChart } from "@/components/ForecastChart";
import { StatCard } from "@/components/StatCard";
import { api } from "@/lib/api";
import type {
  ForecastResponse,
  Item,
  LocationItem,
  ModelMetrics,
  RecommendResponse,
} from "@/lib/types";

export default function Dashboard() {
  const [items, setItems] = useState<Item[]>([]);
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [sku, setSku] = useState("");
  const [loc, setLoc] = useState("");
  const [onHand, setOnHand] = useState(0);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [rec, setRec] = useState<RecommendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const [its, locs, mets] = await Promise.all([
          api.listItems(),
          api.listLocations(),
          api.metrics().catch(() => null),
        ]);
        setItems(its);
        setLocations(locs);
        setMetrics(mets);
        if (its.length) setSku(its[0].sku);
        if (locs.length) setLoc(locs[0].code);
      } catch (e) {
        setError(
          `Could not reach the API at ${api.base}. Start the backend (make run) ` +
            `and seed/train a model (make seed && make train).`,
        );
      }
    })();
  }, []);

  async function run() {
    if (!sku || !loc) return;
    setLoading(true);
    setError(null);
    try {
      const [f, r] = await Promise.all([
        api.forecast(sku, loc, 14),
        api.recommend(sku, loc, onHand),
      ]);
      setForecast(f);
      setRec(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  const selectedItem = items.find((i) => i.sku === sku);
  const waste = metrics?.waste_simulation ?? {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Fresh ordering dashboard</h1>
        <p className="text-sm text-slate-500">
          Pick an item and store, enter on-hand stock, and get a waste-cost-aware
          order recommendation with its rationale.
        </p>
      </div>

      {metrics ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            label="Model WAPE"
            value={fmt(metrics.forecast_metrics["wape"])}
            hint="weighted abs. % error (holdout)"
          />
          <StatCard
            label="Model MASE"
            value={fmt(metrics.forecast_metrics["mase"])}
            hint="<1 beats seasonal-naive"
          />
          <StatCard
            label="Cost vs mean-par"
            value={pct(waste["cost_reduction_vs_mean_pct"])}
            hint="lower total dollar loss"
          />
          <StatCard
            label="Waste vs safety-par"
            value={pct(waste["waste_reduction_vs_safety_pct"])}
            hint="at ~equal cost"
          />
        </div>
      ) : null}

      <div className="card">
        <div className="grid gap-4 sm:grid-cols-4">
          <div>
            <label className="label">Item</label>
            <select className="input" value={sku} onChange={(e) => setSku(e.target.value)}>
              {items.map((i) => (
                <option key={i.sku} value={i.sku}>
                  {i.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Store</label>
            <select className="input" value={loc} onChange={(e) => setLoc(e.target.value)}>
              {locations.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">On hand</label>
            <input
              type="number"
              className="input"
              min={0}
              value={onHand}
              onChange={(e) => setOnHand(Number(e.target.value))}
            />
          </div>
          <div className="flex items-end">
            <button className="btn w-full" onClick={run} disabled={loading}>
              {loading ? "Computing…" : "Get recommendation"}
            </button>
          </div>
        </div>
      </div>

      {error ? (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-800">
          {error}
        </div>
      ) : null}

      {rec ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <StatCard label="Recommended order" value={`${rec.recommended_order}`} hint={`order-up-to ${rec.order_up_to}`} />
          <StatCard label="Median demand (p50)" value={`${rec.demand_p50}`} />
          <StatCard
            label="Critical ratio"
            value={`${(rec.critical_ratio * 100).toFixed(0)}%`}
            hint="target service level from item economics"
          />
        </div>
      ) : null}

      {forecast ? (
        <div className="card">
          <h2 className="mb-3 font-semibold">
            14-day demand forecast — {selectedItem?.name}
          </h2>
          <ForecastChart data={forecast.forecasts} />
        </div>
      ) : null}

      {rec ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="card">
            <h3 className="mb-2 font-semibold">Why this order</h3>
            <p className="text-sm text-slate-600">{rec.rationale}</p>
          </div>
          <div className="card">
            <h3 className="mb-2 font-semibold">Markdown</h3>
            {rec.markdown.recommended ? (
              <p className="text-sm text-slate-600">
                <span className="font-semibold text-brand-700">
                  {(rec.markdown.markdown_pct * 100).toFixed(0)}% off
                </span>{" "}
                — {rec.markdown.rationale}
              </p>
            ) : (
              <p className="text-sm text-slate-600">{rec.markdown.rationale}</p>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function fmt(v: number | undefined): string {
  return v === undefined ? "—" : v.toFixed(2);
}
function pct(v: number | undefined): string {
  return v === undefined ? "—" : `${v.toFixed(1)}%`;
}
