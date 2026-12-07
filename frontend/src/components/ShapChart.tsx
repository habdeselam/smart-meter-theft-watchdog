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
    shortLabel: d.label.length > 32 ? `${d.label.slice(0, 30)}...` : d.label,
  }));

  return (
    <div className="w-full h-[290px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 6, right: 20, left: 10, bottom: 4 }}>
          <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
          <YAxis
            type="category"
            dataKey="shortLabel"
            width={185}
            tick={{ fontSize: 11, fill: "var(--text-primary)" }}
            tickLine={false}
          />
          <ReferenceLine x={0} stroke="var(--border-strong)" />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-surface)",
              border: "1px solid var(--border-strong)",
              borderRadius: 8,
              fontSize: 12,
              color: "var(--text-primary)",
            }}
            formatter={(val: unknown, _name: string, item: { payload?: DriverItem }) => {
              const num = typeof val === "number" ? val.toFixed(4) : String(val);
              const rawVal = item?.payload ? ` (feature value: ${item.payload.value})` : "";
              return [`${Number(val) > 0 ? "+" : ""}${num} log-odds${rawVal}`, "SHAP impact"];
            }}
          />
          <Bar dataKey="shap_value" radius={[4, 4, 4, 4]} isAnimationActive={false}>
            {data.map((entry) => (
              <Cell
                key={entry.feature}
                fill={entry.shap_value >= 0 ? "#dc2626" : "#059669"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
