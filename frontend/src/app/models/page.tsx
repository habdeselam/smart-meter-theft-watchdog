"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, Award, RefreshCw, Upload } from "lucide-react";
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
import { api, type DriftResponse, type OverviewPayload } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { useToast } from "@/components/ToastProvider";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

const DRIFT_SCENARIOS = [
  { key: "normal", label: "Healthy validation" },
  { key: "heatwave_drop", label: "Heatwave drop (-65%)" },
  { key: "sensor_outage", label: "Telemetry outage (+45%)" },
  { key: "commercial_surge", label: "Commercial surge (2.8x)" },
];

type ModelSortKey =
  | "n_features"
  | "cv_ap_oof"
  | "cv_ap_mean"
  | "val_ap"
  | "val_top100_hits"
  | "val_roc_auc"
  | "val_ece"
  | "vac_fa_high_pct";

const CHART_METRICS: Array<{ key: ModelSortKey; label: string; isPct?: boolean }> = [
  { key: "cv_ap_oof", label: "CV OOF AP" },
  { key: "val_ap", label: "Val AP" },
  { key: "val_top100_hits", label: "Val Top-100 %", isPct: true },
  { key: "val_roc_auc", label: "Val ROC-AUC" },
  { key: "vac_fa_high_pct", label: "Vac FA@High %" },
];

export default function ModelAndDriftLabPage() {
  const toast = useToast();
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [overviewError, setOverviewError] = useState<string | null>(null);

  const [scenario, setScenario] = useState("normal");
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null);
  const [drift, setDrift] = useState<DriftResponse | null>(null);
  const [driftLoading, setDriftLoading] = useState(false);
  const [driftError, setDriftError] = useState<string | null>(null);

  const [chartMetric, setChartMetric] = useState<ModelSortKey>("cv_ap_oof");
  const [sortKey, setSortKey] = useState<ModelSortKey>("cv_ap_oof");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const loadOverview = useCallback(() => {
    setOverviewError(null);
    api
      .overview()
      .then(setOverview)
      .catch((err) => setOverviewError(err instanceof Error ? err.message : String(err)));
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const loadScenarioDrift = useCallback((scen: string) => {
    setDriftLoading(true);
    setDriftError(null);
    api
      .analyzeDrift(scen)
      .then(setDrift)
      .catch((err) => setDriftError(err instanceof Error ? err.message : String(err)))
      .finally(() => setDriftLoading(false));
  }, []);

  useEffect(() => {
    if (scenario !== "upload") {
      loadScenarioDrift(scenario);
    }
  }, [scenario, loadScenarioDrift]);

  const handleUploadDrift = async (file: File) => {
    setScenario("upload");
    setUploadedFileName(file.name);
    setDriftLoading(true);
    setDriftError(null);
    try {
      const res = await api.analyzeDrift("upload", file);
      setDrift(res);
      toast.success(`Analyzed drift for ${file.name}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setDriftError(msg);
      toast.error(`Drift upload failed: ${msg}`);
    } finally {
      setDriftLoading(false);
    }
  };

  const psiChartData = useMemo(() => {
    if (!drift) return [];
    return [...drift.drifted_features]
      .sort((a, b) => b.psi - a.psi)
      .slice(0, 12)
      .reverse()
      .map((f) => ({
        ...f,
        shortLabel: f.label.length > 26 ? `${f.label.slice(0, 24)}...` : f.label,
      }));
  }, [drift]);

  const sortedLeaderboard = useMemo(() => {
    if (!overview) return [];
    const rows = [...overview.leaderboard_v3];
    rows.sort((a, b) => {
      const av = Number(a[sortKey] ?? -Infinity);
      const bv = Number(b[sortKey] ?? -Infinity);
      return sortDir === "asc" ? av - bv : bv - av;
    });
    return rows;
  }, [overview, sortKey, sortDir]);

  const topCvModelName = useMemo(() => {
    if (!overview || overview.leaderboard_v3.length === 0) return "";
    const best = [...overview.leaderboard_v3].sort((a, b) => Number(b.cv_ap_oof ?? 0) - Number(a.cv_ap_oof ?? 0))[0];
    return String(best?.model ?? "");
  }, [overview]);

  const chartMetricCfg = CHART_METRICS.find((m) => m.key === chartMetric) ?? CHART_METRICS[0];

  const modelChartData = useMemo(() => {
    if (!overview) return [];
    return [...overview.leaderboard_v3]
      .map((row) => {
        const raw = Number(row[chartMetric] ?? 0);
        const val = chartMetricCfg.isPct ? Number((raw * 100).toFixed(2)) : Number(raw.toFixed(4));
        const name = String(row.model);
        return {
          model: name.length > 24 ? `${name.slice(0, 22)}...` : name,
          fullModel: name,
          value: val,
          isTop: name === topCvModelName || name === overview.model_meta.model_name,
        };
      })
      .sort((a, b) => (chartMetric === "vac_fa_high_pct" ? a.value - b.value : b.value - a.value))
      .reverse();
  }, [overview, chartMetric, chartMetricCfg.isPct, topCvModelName]);

  const handleSort = (key: ModelSortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(key === "val_ece" || key === "vac_fa_high_pct" ? "asc" : "desc");
    }
  };

  const SortIcon = ({ col }: { col: ModelSortKey }) => {
    if (sortKey !== col) return <ArrowUpDown className="w-3 h-3 opacity-45" aria-hidden="true" />;
    return sortDir === "asc" ? (
      <ArrowUp className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    ) : (
      <ArrowDown className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Drift Monitoring &amp; 12-Model Benchmark Lab</h1>
        <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
          Compare all v3 classical ML candidates (5-fold CV &amp; validation) and simulate PSI / KS production drift.
        </p>
      </div>

      {/* Drift Simulator */}
      <section className="panel p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Production data-drift monitor (PSI + two-sample KS)</h2>
            <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
              {drift?.source || "Comparing incoming batch against 2,000-meter training reference"}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {DRIFT_SCENARIOS.map((s) => {
              const active = scenario === s.key;
              return (
                <button
                  key={s.key}
                  type="button"
                  onClick={() => {
                    setUploadedFileName(null);
                    setScenario(s.key);
                  }}
                  aria-pressed={active}
                  className="px-2.5 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
                  style={{
                    backgroundColor: active ? "var(--accent)" : "var(--bg-surface)",
                    borderColor: active ? "var(--accent)" : "var(--border-strong)",
                    color: active ? "#ffffff" : "var(--text-secondary)",
                  }}
                >
                  {s.label}
                </button>
              );
            })}

            <label
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
              style={{
                backgroundColor: scenario === "upload" ? "var(--accent-soft)" : undefined,
                borderColor: scenario === "upload" ? "var(--accent)" : undefined,
                color: scenario === "upload" ? "var(--accent)" : undefined,
              }}
            >
              <Upload className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{uploadedFileName ? `CSV: ${uploadedFileName.slice(0, 14)}` : "Test custom CSV"}</span>
              <input
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) handleUploadDrift(file);
                }}
              />
            </label>
          </div>
        </div>

        {driftError ? (
          <div
            className="panel-subtle p-3 flex items-center justify-between gap-2 text-xs"
            style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
          >
            <span>{driftError}</span>
            <button
              type="button"
              onClick={() => loadScenarioDrift(scenario === "upload" ? "normal" : scenario)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded border font-semibold cursor-pointer btn-secondary"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          </div>
        ) : null}

        {!drift && driftLoading ? (
          <div className="space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[0, 1, 2, 3].map((i) => (
                <div key={i} className="panel-subtle p-3 animate-pulse h-16" />
              ))}
            </div>
            <div className="panel-subtle animate-pulse h-64" />
          </div>
        ) : drift ? (
          <div className={`space-y-4 transition-opacity duration-150 ${driftLoading ? "opacity-65" : "opacity-100"}`}>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Overall health</div>
                <div className="mt-1.5">
                  <RiskBadge tier={drift.overall_status} />
                </div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Max PSI</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                  {drift.max_psi.toFixed(4)}
                </div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Mean PSI</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                  {drift.mean_psi.toFixed(4)}
                </div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Drifted features</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                  {drift.n_severe} severe / {drift.n_moderate} moderate
                </div>
              </div>
            </div>

            {/* PSI Horizontal Bar Chart */}
            {psiChartData.length > 0 ? (
              <div className="panel-subtle p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold">Feature PSI Severity (Thresholds: 0.10 Moderate · 0.25 Severe)</span>
                  <div className="flex items-center gap-3 text-[11px]" style={{ color: "var(--text-secondary)" }}>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.emerald }} /> Healthy
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.amber }} /> Moderate
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.red }} /> Severe
                    </span>
                  </div>
                </div>
                <div className="w-full h-[260px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={psiChartData} layout="vertical" margin={{ top: 6, right: 20, left: 6, bottom: 4 }}>
                      <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" tick={CHART_AXIS_TICK} tickLine={false} />
                      <YAxis
                        type="category"
                        dataKey="shortLabel"
                        width={165}
                        tick={{ fontSize: 11, fill: "var(--text-primary)" }}
                        tickLine={false}
                      />
                      <Tooltip
                        contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                        labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                        itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                        labelFormatter={(_label, payload) => payload?.[0]?.payload?.label || String(_label)}
                        formatter={(val: unknown) => [Number(val).toFixed(4), "PSI"]}
                      />
                      <ReferenceLine x={0.10} stroke={CHART_COLORS.amber} strokeDasharray="4 3" />
                      <ReferenceLine x={0.25} stroke={CHART_COLORS.red} strokeDasharray="4 3" />
                      <Bar dataKey="psi" radius={[4, 4, 4, 4]} isAnimationActive={false}>
                        {psiChartData.map((entry) => (
                          <Cell
                            key={entry.feature}
                            fill={
                              entry.psi >= 0.25
                                ? CHART_COLORS.red
                                : entry.psi >= 0.10
                                  ? CHART_COLORS.amber
                                  : CHART_COLORS.emerald
                            }
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            ) : null}

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <tr>
                    <th className="py-2 pr-3 font-medium">Feature</th>
                    <th className="py-2 pr-3 font-medium">Status</th>
                    <th className="py-2 pr-3 font-medium">PSI</th>
                    <th className="py-2 pr-3 font-medium">KS stat</th>
                    <th className="py-2 pr-3 font-medium">KS p-value</th>
                    <th className="py-2 pr-3 font-medium">Train mean</th>
                    <th className="py-2 pr-3 font-medium">Batch mean</th>
                    <th className="py-2 font-medium text-right">Mean shift</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {drift.drifted_features.map((f) => {
                    const shiftPct =
                      Math.abs(f.ref_mean) > 1e-6 ? ((f.batch_mean - f.ref_mean) / Math.abs(f.ref_mean)) * 100 : null;
                    return (
                      <tr key={f.feature} className="table-row-hover">
                        <td className="py-2 pr-3 font-medium">{f.label}</td>
                        <td className="py-2 pr-3">
                          <RiskBadge tier={f.status} />
                        </td>
                        <td className="py-2 pr-3 font-mono-code font-semibold">{f.psi.toFixed(4)}</td>
                        <td className="py-2 pr-3 font-mono-code">{f.ks_stat.toFixed(4)}</td>
                        <td className="py-2 pr-3 font-mono-code">{f.ks_pvalue}</td>
                        <td className="py-2 pr-3 tabular-nums">{f.ref_mean}</td>
                        <td className="py-2 pr-3 tabular-nums">{f.batch_mean}</td>
                        <td
                          className="py-2 text-right font-mono-code font-semibold tabular-nums"
                          style={{
                            color:
                              shiftPct === null
                                ? "var(--text-muted)"
                                : Math.abs(shiftPct) >= 25
                                  ? "var(--signal-high)"
                                  : Math.abs(shiftPct) >= 10
                                    ? "var(--signal-watch)"
                                    : "var(--text-secondary)",
                          }}
                        >
                          {shiftPct === null ? "-" : `${shiftPct >= 0 ? "+" : ""}${shiftPct.toFixed(1)}%`}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : null}
      </section>

      {/* 12-Model Leaderboard */}
      <section className="panel p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">v3 Classical ML leaderboard (5-fold CV &amp; validation)</h2>
            <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Winner selected strictly by 5-fold OOF CV average precision on 2,716 active labelled meters.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {CHART_METRICS.map((m) => (
              <button
                key={m.key}
                type="button"
                onClick={() => setChartMetric(m.key)}
                aria-pressed={chartMetric === m.key}
                className="px-2.5 py-1 rounded-md text-xs font-semibold border cursor-pointer"
                style={{
                  backgroundColor: chartMetric === m.key ? "var(--accent)" : "var(--bg-surface)",
                  borderColor: chartMetric === m.key ? "var(--accent)" : "var(--border-strong)",
                  color: chartMetric === m.key ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {overviewError ? (
          <div
            className="panel-subtle p-3 flex items-center justify-between gap-2 text-xs"
            style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
          >
            <span>Failed to load model leaderboard: {overviewError}</span>
            <button
              type="button"
              onClick={loadOverview}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded border font-semibold cursor-pointer btn-secondary"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          </div>
        ) : !overview ? (
          <div className="space-y-3">
            <div className="panel-subtle animate-pulse h-64" />
            <div className="panel-subtle animate-pulse h-48" />
          </div>
        ) : (
          <>
            {/* Visual Model Comparison Chart */}
            <div className="panel-subtle p-4">
              <div className="text-xs font-semibold mb-2">
                Candidate comparison by {chartMetricCfg.label}
              </div>
              <div className="w-full h-[270px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={modelChartData} layout="vertical" margin={{ top: 4, right: 20, left: 6, bottom: 4 }}>
                    <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" horizontal={false} />
                    <XAxis
                      type="number"
                      tick={CHART_AXIS_TICK}
                      tickLine={false}
                      unit={chartMetricCfg.isPct || chartMetric === "vac_fa_high_pct" ? "%" : ""}
                    />
                    <YAxis
                      type="category"
                      dataKey="model"
                      width={165}
                      tick={{ fontSize: 11, fill: "var(--text-primary)" }}
                      tickLine={false}
                    />
                    <Tooltip
                      contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                      labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                      itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                      labelFormatter={(_label, payload) => payload?.[0]?.payload?.fullModel || String(_label)}
                      formatter={(val: unknown) => [
                        `${val}${chartMetricCfg.isPct || chartMetric === "vac_fa_high_pct" ? "%" : ""}`,
                        chartMetricCfg.label,
                      ]}
                    />
                    <Bar dataKey="value" radius={[4, 4, 4, 4]} isAnimationActive={false}>
                      {modelChartData.map((entry) => (
                        <Cell
                          key={entry.fullModel}
                          fill={entry.isTop ? CHART_COLORS.emerald : CHART_COLORS.primary}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <tr>
                    <th className="py-2 pr-3 font-medium">Model</th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("n_features")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Feats <SortIcon col="n_features" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("cv_ap_oof")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        CV OOF AP <SortIcon col="cv_ap_oof" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("cv_ap_mean")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        CV Mean <SortIcon col="cv_ap_mean" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("val_ap")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Val AP <SortIcon col="val_ap" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("val_top100_hits")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Val Top-100 <SortIcon col="val_top100_hits" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("val_roc_auc")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Val ROC <SortIcon col="val_roc_auc" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("val_ece")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        ECE <SortIcon col="val_ece" />
                      </button>
                    </th>
                    <th className="py-2 font-medium">
                      <button type="button" onClick={() => handleSort("vac_fa_high_pct")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Vac FA@High <SortIcon col="vac_fa_high_pct" />
                      </button>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {sortedLeaderboard.map((row) => {
                    const modelName = String(row.model);
                    const isDeployed = modelName === overview.model_meta.model_name;
                    const isTopCv = modelName === topCvModelName;
                    return (
                      <tr
                        key={modelName}
                        className="table-row-hover"
                        style={{
                          backgroundColor: isDeployed || isTopCv ? "var(--accent-soft)" : undefined,
                        }}
                      >
                        <td className="py-2.5 pr-3 font-mono-code font-semibold">
                          <div className="flex flex-wrap items-center gap-2">
                            <span>{modelName}</span>
                            {isTopCv ? (
                              <span
                                className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-sans font-semibold text-white"
                                style={{ backgroundColor: "var(--signal-low)" }}
                              >
                                <Award className="w-2.5 h-2.5" aria-hidden="true" /> #1 CV
                              </span>
                            ) : null}
                            {isDeployed ? (
                              <span
                                className="px-1.5 py-0.5 rounded text-[10px] font-sans font-semibold text-white"
                                style={{ backgroundColor: "var(--accent)" }}
                              >
                                Deployed
                              </span>
                            ) : null}
                          </div>
                        </td>
                        <td className="py-2.5 pr-3 font-mono-code">{String(row.n_features)}</td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.cv_ap_oof).toFixed(4)}</td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.cv_ap_mean).toFixed(4)}</td>
                        <td className="py-2.5 pr-3 font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                          {Number(row.val_ap).toFixed(4)}
                        </td>
                        <td className="py-2.5 pr-3 font-mono-code">
                          {(Number(row.val_top100_hits) * 100).toFixed(1)}%
                        </td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.val_roc_auc).toFixed(4)}</td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.val_ece).toFixed(4)}</td>
                        <td className="py-2.5 font-mono-code">{Number(row.vac_fa_high_pct).toFixed(2)}%</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
