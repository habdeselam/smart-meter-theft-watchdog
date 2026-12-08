"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookOpen,
  Box,
  CornerDownLeft,
  FlaskConical,
  LayoutDashboard,
  ListOrdered,
  Search,
  Sparkles,
  X,
  Zap,
} from "lucide-react";
import { api, type SearchMeterItem } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";

const ROUTE_COMMANDS = [
  { href: "/", label: "Overview", description: "Executive ML telemetry, test metrics & conformal summary", keywords: "overview home dashboard metrics", icon: LayoutDashboard },
  { href: "/methodology", label: "Data & SSL Study", description: "SGCC preprocessing before/after, 10%/90% SSL split, 54+9 features & theory", keywords: "data cleaning preprocessing before after semi supervised ssl features theory", icon: BookOpen },
  { href: "/models", label: "Drift & Model Lab", description: "PSI / KS batch drift simulator & 4-generation 59-model benchmark lab", keywords: "drift psi ks models leaderboard v1 v2 v3 v4", icon: FlaskConical },
  { href: "/queue", label: "Audit Queue & ROI", description: "Prioritized inspection queue, filters & DZD budget optimizer", keywords: "queue roi audit table batch csv", icon: ListOrdered },
  { href: "/inspector", label: "Meter Inspector", description: "TreeSHAP drivers, tamper onset, counterfactuals & 3D meter", keywords: "inspector forensics shap meter simulation", icon: Search },
  { href: "/active-learning", label: "Active Learning", description: "Label high-value unlabelled meters & refit model live", keywords: "active learning uncertainty retrain feedback", icon: Sparkles },
  { href: "/grid-3d", label: "3D Grid Twin", description: "Interactive WebGL2 urban feeder sector & crew route", keywords: "3d grid twin feeder map building", icon: Box },
];

type PaletteItem =
  | { kind: "route"; href: string; label: string; description: string; icon: React.ComponentType<{ className?: string }> }
  | { kind: "meter"; meter: SearchMeterItem };

export function MeterQuickJumpModal({
  open,
  onOpen,
  onClose,
}: {
  open: boolean;
  onOpen: () => void;
  onClose: () => void;
}) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [query, setQuery] = useState("");
  const [meters, setMeters] = useState<SearchMeterItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);

  // Global keyboard shortcuts: Ctrl/Cmd+K, '/' when idle, Escape when open
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (open) onClose();
        else onOpen();
        return;
      }
      if (e.key === "/" && !open) {
        const target = e.target as HTMLElement | null;
        const tag = target?.tagName?.toLowerCase();
        if (tag !== "input" && tag !== "textarea" && tag !== "select" && !target?.isContentEditable) {
          e.preventDefault();
          onOpen();
        }
        return;
      }
      if (e.key === "Escape" && open) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onOpen, onClose]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIndex(0);
      const t = window.setTimeout(() => inputRef.current?.focus(), 20);
      return () => window.clearTimeout(t);
    }
  }, [open]);

  // Debounced live meter search
  useEffect(() => {
    if (!open) return;
    let active = true;
    setLoading(true);
    const timer = window.setTimeout(() => {
      api
        .searchMeters(query.trim(), 8, "all")
        .then((res) => {
          if (active) setMeters(res.items);
        })
        .catch(() => {
          if (active) setMeters([]);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, query.trim() ? 180 : 0);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [open, query]);

  const filteredRoutes = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return ROUTE_COMMANDS;
    return ROUTE_COMMANDS.filter(
      (r) =>
        r.label.toLowerCase().includes(q) ||
        r.description.toLowerCase().includes(q) ||
        r.keywords.toLowerCase().includes(q)
    );
  }, [query]);

  const items = useMemo<PaletteItem[]>(() => {
    const routeItems: PaletteItem[] = filteredRoutes.map((r) => ({
      kind: "route",
      href: r.href,
      label: r.label,
      description: r.description,
      icon: r.icon,
    }));
    const meterItems: PaletteItem[] = meters.map((m) => ({ kind: "meter", meter: m }));
    return query.trim() ? [...meterItems, ...routeItems] : [...routeItems, ...meterItems];
  }, [filteredRoutes, meters, query]);

  useEffect(() => {
    setActiveIndex(0);
  }, [items.length, query]);

  const selectItem = (item: PaletteItem) => {
    onClose();
    if (item.kind === "route") {
      router.push(item.href);
    } else {
      router.push(`/inspector?id=${encodeURIComponent(item.meter.cons_no)}`);
    }
  };

  const handleInputKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (items.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((prev) => (prev + 1) % items.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((prev) => (prev - 1 + items.length) % items.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      const target = items[activeIndex];
      if (target) selectItem(target);
      else if (query.trim()) {
        onClose();
        router.push(`/inspector?id=${encodeURIComponent(query.trim())}`);
      }
    }
  };

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-[10vh] px-4 bg-slate-950/55 backdrop-blur-xs"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Quick meter search and navigation"
    >
      <div
        className="panel w-full max-w-xl overflow-hidden"
        style={{ boxShadow: "var(--shadow-elevated)", borderColor: "var(--border-strong)" }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 px-4 py-3 border-b" style={{ borderColor: "var(--border-subtle)" }}>
          <Search className="w-4 h-4 shrink-0" style={{ color: "var(--accent)" }} aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleInputKeyDown}
            placeholder="Search meter CONS_NO or jump to a console page..."
            className="flex-1 bg-transparent text-sm focus:outline-none font-mono-code"
            style={{ color: "var(--text-primary)" }}
          />
          {loading ? (
            <span className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              Searching...
            </span>
          ) : null}
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-md border cursor-pointer"
            style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
            aria-label="Close search palette"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-2 space-y-1">
          {items.length === 0 ? (
            <div className="px-3 py-6 text-center text-xs" style={{ color: "var(--text-secondary)" }}>
              No matching pages or meters found. Press Enter to inspect &ldquo;{query.trim()}&rdquo; directly.
            </div>
          ) : (
            items.map((item, idx) => {
              const selected = idx === activeIndex;
              if (item.kind === "route") {
                const Icon = item.icon;
                return (
                  <button
                    key={`route-${item.href}`}
                    type="button"
                    onMouseEnter={() => setActiveIndex(idx)}
                    onClick={() => selectItem(item)}
                    className="w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-lg text-left cursor-pointer transition-colors"
                    style={{
                      backgroundColor: selected ? "var(--accent-soft)" : "transparent",
                    }}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div
                        className="w-7 h-7 rounded-md flex items-center justify-center shrink-0"
                        style={{
                          backgroundColor: selected ? "var(--accent)" : "var(--bg-subtle)",
                          color: selected ? "#ffffff" : "var(--text-secondary)",
                        }}
                      >
                        <Icon className="w-3.5 h-3.5" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-xs font-semibold" style={{ color: "var(--text-primary)" }}>
                          {item.label}
                        </div>
                        <div className="text-[11px] truncate" style={{ color: "var(--text-secondary)" }}>
                          {item.description}
                        </div>
                      </div>
                    </div>
                    <ArrowRight
                      className="w-3.5 h-3.5 shrink-0"
                      style={{ color: selected ? "var(--accent)" : "var(--text-muted)" }}
                    />
                  </button>
                );
              }

              const m = item.meter;
              return (
                <button
                  key={`meter-${m.cons_no}`}
                  type="button"
                  onMouseEnter={() => setActiveIndex(idx)}
                  onClick={() => selectItem(item)}
                  className="w-full flex items-center justify-between gap-3 px-3 py-2 rounded-lg text-left cursor-pointer transition-colors"
                  style={{
                    backgroundColor: selected ? "var(--accent-soft)" : "transparent",
                  }}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <Zap className="w-3.5 h-3.5 shrink-0" style={{ color: "var(--accent)" }} aria-hidden="true" />
                    <div className="min-w-0">
                      <div className="font-mono-code text-xs font-semibold truncate" style={{ color: "var(--text-primary)" }}>
                        {m.cons_no}
                      </div>
                      <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                        Split: {m.split} · {m.active ? "Active meter" : "All-zero inactive"}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="font-mono-code text-xs font-semibold tabular-nums" style={{ color: "var(--text-primary)" }}>
                      {m.probability !== null ? `${(m.probability * 100).toFixed(1)}%` : "N/A"}
                    </span>
                    <RiskBadge tier={m.risk_tier} />
                  </div>
                </button>
              );
            })
          )}
        </div>

        <div
          className="px-4 py-2 border-t flex items-center justify-between text-[11px]"
          style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-subtle)", color: "var(--text-muted)" }}
        >
          <span className="flex items-center gap-3">
            <span>↑↓ Navigate</span>
            <span className="inline-flex items-center gap-1">
              <CornerDownLeft className="w-3 h-3" /> Open
            </span>
            <span>Esc Close</span>
          </span>
          <span className="font-mono-code">Ctrl K / /</span>
        </div>
      </div>
    </div>
  );
}
