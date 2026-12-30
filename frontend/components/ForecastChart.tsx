"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { QuantileForecast } from "@/lib/types";

export function ForecastChart({ data }: { data: QuantileForecast[] }) {
  const rows = data.map((d) => {
    const low = d.quantiles["0.1"] ?? d.p50;
    const high = d.quantiles["0.9"] ?? d.p50;
    return {
      day: d.day.slice(5), // MM-DD
      p50: d.p50,
      low,
      band: Math.max(high - low, 0), // stacked on top of `low` to render the interval
    };
  });

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={rows} margin={{ top: 10, right: 10, bottom: 0, left: -10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="day" fontSize={12} stroke="#94a3b8" />
          <YAxis fontSize={12} stroke="#94a3b8" />
          <Tooltip
            formatter={(value: number, name: string) =>
              name === "band" ? [value.toFixed(1), "p10–p90 width"] : [value, name]
            }
          />
          <Area
            type="monotone"
            dataKey="low"
            stackId="interval"
            stroke="none"
            fill="transparent"
          />
          <Area
            type="monotone"
            dataKey="band"
            stackId="interval"
            stroke="none"
            fill="#a7f3d0"
            name="p10–p90"
          />
          <Line
            type="monotone"
            dataKey="p50"
            stroke="#059669"
            strokeWidth={2}
            dot={false}
            name="forecast (p50)"
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
