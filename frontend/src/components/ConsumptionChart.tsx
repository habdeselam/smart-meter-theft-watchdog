"use client";

import React, { useMemo } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DailyPoint } from "@/lib/api";

export function ConsumptionChart({
  daily,
  tamperDate,
  twinSeries,
  twinLabel,
}: {
  daily: DailyPoint[];
  tamperDate: string | null;
  twinSeries?: Array<{ date: string; rolling_30d: number }> | null;
  twinLabel?: string | null;
}) {
  const chartData = useMemo(() => {
    if (!daily || daily.length === 0) return [];
    if (!twinSeries || twinSeries.length === 0) return daily;
    const twinMap = new Map(twinSeries.map((pt) => [pt.date, pt.rolling_30d]));
    return daily.map((d) => ({
      ...d,
      twin_rolling_30d: twinMap.get(d.date) ?? null,
    }));
  }, [daily, twinSeries]);

  if (!daily || daily.length === 0) {
    return (
      <div className="h-[300px] flex items-center justify-center text-sm" style={{ color: "var(--text-secondary)" }}>
        No daily readings available.
      </div>
    );
  }

  return (
    <div className="w-full h-[320px]">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={chartData} margin={{ top: 14, right: 16, left: 0, bottom: 4 }}>
          <defs>
            <linearGradient id="kwhFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#1d4ed8" stopOpacity={0.22} />
              <stop offset="95%" stopColor="#1d4ed8" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
            minTickGap={48}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
            tickLine={false}
            axisLine={false}
            unit=" kWh"
            width={62}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-surface)",
              border: "1px solid var(--border-strong)",
              borderRadius: 8,
              fontSize: 12,
              color: "var(--text-primary)",
            }}
            formatter={(val: unknown, name: string) => {
              const num = typeof val === "number" ? val.toFixed(2) : String(val);
              return [`${num} kWh`, name];
            }}
          />
          {twinSeries && twinSeries.length > 0 ? <Legend wrapperStyle={{ fontSize: 11 }} /> : null}
          <Area
            type="monotone"
            dataKey="cleaned_kwh"
            name="Daily kWh (cleaned)"
            stroke="#60a5fa"
            strokeWidth={1.2}
            fill="url(#kwhFill)"
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="rolling_30d"
            name="30-day rolling mean"
            stroke="#1d4ed8"
            strokeWidth={2.2}
            dot={false}
            isAnimationActive={false}
          />
          {twinSeries && twinSeries.length > 0 ? (
            <Line
              type="monotone"
              dataKey="twin_rolling_30d"
              name={twinLabel || "Nearest thief twin (30d)"}
              stroke="#7c3aed"
              strokeWidth={2}
              strokeDasharray="4 3"
              dot={false}
              isAnimationActive={false}
            />
          ) : null}
          {tamperDate ? (
            <ReferenceLine
              x={tamperDate}
              stroke="#dc2626"
              strokeWidth={2}
              strokeDasharray="5 4"
              label={{
                value: `Tamper onset (${tamperDate})`,
                position: "insideTopLeft",
                fill: "#dc2626",
                fontSize: 11,
                fontWeight: 600,
              }}
            />
          ) : null}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
