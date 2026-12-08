"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

interface DriverItem {
  feature: string;
  label: string;
  value: number;
  shap_value: number;
  direction: "increases_risk" | "decreases_risk";
}

export function ShapChart({ drivers }: { drivers: DriverItem[] }) {
  if (!drivers || drivers.length === 0) {
    return null;
  }

  const data = [...drivers].reverse().map((d) => ({
    ...d,
    shortLabel: d.label.length > 26 ? `${d.label.slice(0, 24)}...` : d.label,
  }));

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-4 text-[11px]" style={{ color: "var(--text-secondary)" }}>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-xs" style={{ backgroundColor: CHART_COLORS.red }} />
          Increases theft risk (+log-odds)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-xs" style={{ backgroundColor: CHART_COLORS.emerald }} />
          Pulls toward honest (-log-odds)
        </span>
      </div>

      <div className="w-full h-[290px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 6, right: 20, left: 6, bottom: 4 }}>
            <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" tick={CHART_AXIS_TICK} tickLine={false} />
            <YAxis
              type="category"
              dataKey="shortLabel"
              width={165}
              tick={{ fontSize: 11, fill: "var(--text-primary)" }}
              tickLine={false}
            />
            <ReferenceLine x={0} stroke="var(--border-strong)" />
            <Tooltip
              contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
              labelStyle={CHART_TOOLTIP_LABEL_STYLE}
              itemStyle={CHART_TOOLTIP_ITEM_STYLE}
              labelFormatter={(_label, payload) => payload?.[0]?.payload?.label || String(_label)}
              formatter={(val: unknown, _name: string, item: { payload?: DriverItem }) => {
                const num = typeof val === "number" ? val.toFixed(4) : String(val);
                const rawVal = item?.payload ? ` (val: ${item.payload.value})` : "";
                return [`${Number(val) > 0 ? "+" : ""}${num} log-odds${rawVal}`, "SHAP impact"];
              }}
            />
            <Bar dataKey="shap_value" radius={[4, 4, 4, 4]} isAnimationActive={false}>
              {data.map((entry) => (
                <Cell
                  key={entry.feature}
                  fill={entry.shap_value >= 0 ? CHART_COLORS.red : CHART_COLORS.emerald}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
