"use client";

import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MonthlyPoint } from "@/lib/api";
import {
  CHART_AXIS_TICK,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
  YEAR_SERIES_COLORS,
} from "@/lib/chartTheme";

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function MonthlyYoYChart({ monthly }: { monthly: MonthlyPoint[] }) {
  if (!monthly || monthly.length === 0) return null;

  const years = Array.from(new Set(monthly.map((m) => m.year))).sort((a, b) => a - b);
  const rows = MONTH_NAMES.map((name, idx) => {
    const mo = idx + 1;
    const obj: Record<string, string | number | null> = { month: name };
    for (const yr of years) {
      const found = monthly.find((r) => r.year === yr && r.month === mo);
      obj[String(yr)] = found ? found.kwh : null;
    }
    return obj;
  });

  return (
    <div className="w-full h-[270px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 10, right: 16, left: 0, bottom: 4 }}>
          <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="month" tick={CHART_AXIS_TICK} tickLine={false} />
          <YAxis tick={CHART_AXIS_TICK} tickLine={false} axisLine={false} unit=" kWh" width={58} />
          <Tooltip
            contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
            labelStyle={CHART_TOOLTIP_LABEL_STYLE}
            itemStyle={CHART_TOOLTIP_ITEM_STYLE}
            formatter={(val: unknown, name: string) => [`${Number(val).toFixed(2)} kWh`, name]}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          {years.map((yr, idx) => (
            <Line
              key={yr}
              type="monotone"
              dataKey={String(yr)}
              name={String(yr)}
              stroke={YEAR_SERIES_COLORS[idx % YEAR_SERIES_COLORS.length]}
              strokeWidth={idx === years.length - 1 ? 2.4 : 1.7}
              dot={{ r: 3 }}
              connectNulls={false}
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
