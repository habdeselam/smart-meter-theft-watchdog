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

export function RoiChart({ roi }: { roi: RoiResponse }) {
  if (!roi || !roi.curve || roi.curve.length === 0) return null;

  return (
    <div className="w-full h-[290px]">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={roi.curve} margin={{ top: 12, right: 18, left: 6, bottom: 4 }}>
          <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="k"
            tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
            tickLine={false}
            label={{ value: "Top-K inspections", position: "insideBottomRight", offset: -4, fontSize: 11 }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v: number) => `${Math.round(v / 1000)}k`}
            width={52}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-surface)",
              border: "1px solid var(--border-strong)",
              borderRadius: 8,
              fontSize: 12,
              color: "var(--text-primary)",
            }}
            formatter={(val: unknown, name: string) => [
              `${Number(val).toLocaleString()} DZD`,
              name,
            ]}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <ReferenceLine y={0} stroke="var(--border-strong)" />
          {roi.optimal_k > 0 ? (
            <ReferenceLine
              x={roi.optimal_k}
              stroke="#059669"
              strokeDasharray="4 4"
              strokeWidth={1.8}
              label={{
                value: `Optimal K=${roi.optimal_k}`,
                position: "insideTopRight",
                fill: "#059669",
                fontSize: 11,
                fontWeight: 600,
              }}
            />
          ) : null}
          <Line
            type="monotone"
            dataKey="net_profit_dzd"
            name="Expected Net Profit (DZD)"
            stroke="#059669"
            strokeWidth={2.5}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="gross_recovery_dzd"
            name="Gross Recovery (DZD)"
            stroke="#1d4ed8"
            strokeWidth={1.8}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="cost_dzd"
            name="Crew Visit Cost (DZD)"
            stroke="#d97706"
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
