"use client";

import React from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { RoiResponse } from "@/lib/api";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

export function RoiChart({ roi }: { roi: RoiResponse }) {
  if (!roi || !roi.curve || roi.curve.length === 0) return null;

  return (
    <div className="w-full h-[305px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={roi.curve} margin={{ top: 12, right: 18, left: 6, bottom: 22 }}>
          <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="k"
            tick={CHART_AXIS_TICK}
            tickLine={false}
            label={{
              value: "Top-K inspections",
              position: "insideBottom",
              offset: -10,
              fontSize: 11,
              fill: "var(--text-secondary)",
            }}
          />
          <YAxis
            tick={CHART_AXIS_TICK}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v: number) => `${Math.round(v / 1000)}k`}
            width={52}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
            labelStyle={CHART_TOOLTIP_LABEL_STYLE}
            itemStyle={CHART_TOOLTIP_ITEM_STYLE}
            labelFormatter={(label) => `Budget K = ${label} visits`}
            formatter={(val: unknown, name: string) => [
              `${Number(val).toLocaleString()} DZD`,
              name,
            ]}
          />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 14 }} />
          <ReferenceLine y={0} stroke="var(--border-strong)" />
          {roi.optimal_k > 0 ? (
            <ReferenceLine
              x={roi.optimal_k}
              stroke={CHART_COLORS.emerald}
              strokeDasharray="4 4"
              strokeWidth={1.8}
              label={{
                value: `Optimal K=${roi.optimal_k}`,
                position: "insideTopRight",
                fill: CHART_COLORS.emerald,
                fontSize: 11,
                fontWeight: 600,
              }}
            />
          ) : null}
          <Line
            type="monotone"
            dataKey="net_profit_dzd"
            name="Expected Net Profit (DZD)"
            stroke={CHART_COLORS.emerald}
            strokeWidth={2.5}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="gross_recovery_dzd"
            name="Gross Recovery (DZD)"
            stroke={CHART_COLORS.primary}
            strokeWidth={1.8}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="cost_dzd"
            name="Crew Visit Cost (DZD)"
            stroke={CHART_COLORS.amber}
            strokeWidth={1.5}
            strokeDasharray="4 3"
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
