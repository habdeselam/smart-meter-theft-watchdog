import React from "react";

export function RiskBadge({ tier }: { tier: string }) {
  const styles: Record<string, { bg: string; color: string; border: string }> = {
    High: {
      bg: "rgba(220, 38, 38, 0.12)",
      color: "var(--signal-high)",
      border: "rgba(220, 38, 38, 0.30)",
    },
    Watchlist: {
      bg: "rgba(217, 119, 6, 0.12)",
      color: "var(--signal-watch)",
      border: "rgba(217, 119, 6, 0.30)",
    },
    Low: {
      bg: "rgba(5, 150, 105, 0.12)",
      color: "var(--signal-low)",
      border: "rgba(5, 150, 105, 0.30)",
    },
    "Certain Theft": {
      bg: "rgba(220, 38, 38, 0.12)",
      color: "var(--signal-high)",
      border: "rgba(220, 38, 38, 0.30)",
    },
    "Certain Honest": {
      bg: "rgba(5, 150, 105, 0.12)",
      color: "var(--signal-low)",
      border: "rgba(5, 150, 105, 0.30)",
    },
    "Uncertain — Needs Audit": {
      bg: "rgba(217, 119, 6, 0.12)",
      color: "var(--signal-watch)",
      border: "rgba(217, 119, 6, 0.30)",
    },
    Healthy: {
      bg: "rgba(5, 150, 105, 0.12)",
      color: "var(--signal-low)",
      border: "rgba(5, 150, 105, 0.30)",
    },
    "Moderate Drift": {
      bg: "rgba(217, 119, 6, 0.12)",
      color: "var(--signal-watch)",
      border: "rgba(217, 119, 6, 0.30)",
    },
    "Severe Drift": {
      bg: "rgba(220, 38, 38, 0.12)",
      color: "var(--signal-high)",
      border: "rgba(220, 38, 38, 0.30)",
    },
  };

  const s = styles[tier] ?? {
    bg: "var(--bg-subtle)",
    color: "var(--text-secondary)",
    border: "var(--border-subtle)",
  };

  return (
    <span
      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap"
      style={{ backgroundColor: s.bg, color: s.color, border: `1px solid ${s.border}` }}
    >
      {tier}
    </span>
  );
}
