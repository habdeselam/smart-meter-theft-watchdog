"use client";

import React, { useEffect, useMemo, useState } from "react";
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
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

type ZoomRange = "all" | "12m" | "6m" | "tamper";

export function ConsumptionChart({
  daily,
  tamperDate,
  twinSeries,
  twinLabel,
  twinKind = "thief",
}: {
  daily: DailyPoint[];
  tamperDate: string | null;
  twinSeries?: Array<{ date: string; rolling_30d: number }> | null;
  twinLabel?: string | null;
  twinKind?: "thief" | "honest";
}) {
  const [zoom, setZoom] = useState<ZoomRange>("all");
  const [showDailyArea, setShowDailyArea] = useState(true);

  useEffect(() => {
    if (zoom === "tamper" && !tamperDate) {
      setZoom("all");
    }
  }, [tamperDate, zoom]);

  const mergedData = useMemo(() => {
    if (!daily || daily.length === 0) return [];
    if (!twinSeries || twinSeries.length === 0) return daily;
    const twinMap = new Map(twinSeries.map((pt) => [pt.date, pt.rolling_30d]));
    return daily.map((d) => ({
      ...d,
      twin_rolling_30d: twinMap.get(d.date) ?? null,
    }));
  }, [daily, twinSeries]);

  const chartData = useMemo(() => {
    if (mergedData.length === 0) return [];
    if (zoom === "12m") return mergedData.slice(-365);
    if (zoom === "6m") return mergedData.slice(-180);
    if (zoom === "tamper" && tamperDate) {
      const idx = mergedData.findIndex((pt) => pt.date >= tamperDate);
      if (idx >= 0) {
        const start = Math.max(0, idx - 90);
        const end = Math.min(mergedData.length, idx + 91);
        return mergedData.slice(start, end);
      }
    }
    return mergedData;
  }, [mergedData, zoom, tamperDate]);

  if (!daily || daily.length === 0) {
    return (
      <div className="h-[300px] flex items-center justify-center text-sm" style={{ color: "var(--text-secondary)" }}>
        No daily readings available.
      </div>
    );
  }

  const twinColor = twinKind === "honest" ? CHART_COLORS.emerald : CHART_COLORS.purple;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          {(
            [
              ["all", "All"],
              ["12m", "Last 12M"],
              ["6m", "Last 6M"],
              ...(tamperDate ? ([["tamper", "±90d Tamper"]] as const) : []),
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setZoom(key)}
              aria-pressed={zoom === key}
              className="px-2.5 py-1 rounded-md text-[11px] font-semibold border cursor-pointer"
              style={{
                backgroundColor: zoom === key ? "var(--accent)" : "var(--bg-canvas)",
                borderColor: zoom === key ? "var(--accent)" : "var(--border-strong)",
                color: zoom === key ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              {label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setShowDailyArea((v) => !v)}
          aria-pressed={showDailyArea}
          className="px-2.5 py-1 rounded-md text-[11px] font-medium border cursor-pointer"
          style={{
            backgroundColor: showDailyArea ? "var(--accent-soft)" : "var(--bg-canvas)",
            borderColor: showDailyArea ? "var(--accent)" : "var(--border-strong)",
            color: showDailyArea ? "var(--accent)" : "var(--text-secondary)",
          }}
        >
          Daily kWh: {showDailyArea ? "On" : "Off"}
        </button>
      </div>

      <div className="w-full h-[320px]">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData} margin={{ top: 14, right: 16, left: 0, bottom: 4 }}>
            <defs>
              <linearGradient id="kwhFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={CHART_COLORS.primary} stopOpacity={0.26} />
                <stop offset="95%" stopColor={CHART_COLORS.primary} stopOpacity={0.01} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="date" tick={CHART_AXIS_TICK} minTickGap={48} tickLine={false} />
            <YAxis tick={CHART_AXIS_TICK} tickLine={false} axisLine={false} unit=" kWh" width={62} />
            <Tooltip
              contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
              labelStyle={CHART_TOOLTIP_LABEL_STYLE}
              itemStyle={CHART_TOOLTIP_ITEM_STYLE}
              formatter={(val: unknown, name: string) => {
                const num = typeof val === "number" ? val.toFixed(2) : String(val);
                return [`${num} kWh`, name];
              }}
            />
            {twinSeries && twinSeries.length > 0 ? <Legend wrapperStyle={{ fontSize: 11 }} /> : null}
            {showDailyArea ? (
              <Area
                type="monotone"
                dataKey="cleaned_kwh"
                name="Daily kWh (cleaned)"
                stroke={CHART_COLORS.primaryLight}
                strokeWidth={1.2}
                fill="url(#kwhFill)"
                dot={false}
                isAnimationActive={false}
              />
            ) : null}
            <Line
              type="monotone"
              dataKey="rolling_30d"
              name="30-day rolling mean"
              stroke={CHART_COLORS.primary}
              strokeWidth={2.3}
              dot={false}
              isAnimationActive={false}
            />
            {twinSeries && twinSeries.length > 0 ? (
              <Line
                type="monotone"
                dataKey="twin_rolling_30d"
                name={twinLabel || "Peer twin (30d)"}
                stroke={twinColor}
                strokeWidth={2}
                strokeDasharray="4 3"
                dot={false}
                isAnimationActive={false}
              />
            ) : null}
            {tamperDate ? (
              <ReferenceLine
                x={tamperDate}
                stroke={CHART_COLORS.red}
                strokeWidth={2}
                strokeDasharray="5 4"
                label={{
                  value: `Tamper onset (${tamperDate})`,
                  position: "insideTopLeft",
                  fill: CHART_COLORS.red,
                  fontSize: 11,
                  fontWeight: 600,
                }}
              />
            ) : null}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
