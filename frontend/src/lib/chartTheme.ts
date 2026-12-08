import type { CSSProperties } from "react";

export const CHART_TOOLTIP_CONTENT_STYLE: CSSProperties = {
  backgroundColor: "var(--bg-surface)",
  border: "1px solid var(--border-strong)",
  borderRadius: 10,
  fontSize: 12,
  color: "var(--text-primary)",
  boxShadow: "var(--shadow-elevated)",
};

export const CHART_TOOLTIP_LABEL_STYLE: CSSProperties = {
  color: "var(--text-primary)",
  fontWeight: 600,
  marginBottom: 4,
};

export const CHART_TOOLTIP_ITEM_STYLE: CSSProperties = {
  color: "var(--text-secondary)",
  padding: "1px 0",
};

export const CHART_AXIS_TICK = {
  fontSize: 11,
  fill: "var(--text-secondary)",
};

export const CHART_GRID_STROKE = "var(--border-subtle)";

export const CHART_COLORS = {
  primary: "#3b82f6",
  primaryLight: "#60a5fa",
  emerald: "#10b981",
  amber: "#f59e0b",
  red: "#ef4444",
  purple: "#8b5cf6",
  muted: "#94a3b8",
} as const;

export const YEAR_SERIES_COLORS = ["#60a5fa", "#3b82f6", "#f59e0b", "#10b981"];
