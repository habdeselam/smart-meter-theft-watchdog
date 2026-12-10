"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Award,
  BookOpen,
  Download,
  RefreshCw,
  ShieldAlert,
  Upload,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type DriftResponse, type OverviewPayload, type ResearchSummaryPayload } from "@/lib/api";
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

type GenTab = "master" | "v1" | "v2" | "v3" | "v4";

type ModelSortKey =
  | "n_features"
  | "cv_ap_oof"
  | "cv_ap_mean"
  | "val_ap"
  | "val_top100_hits"
  | "val_roc_auc"
  | "val_ece"
  | "vac_fa_high_pct";

type V1SortKey = "pr_auc" | "top100_hits" | "roc_auc" | "f1 at 0.5";

const CHART_METRICS: Array<{ key: ModelSortKey; label: string; isPct?: boolean }> = [
  { key: "cv_ap_oof", label: "CV OOF AP" },
  { key: "val_ap", label: "Val AP" },
  { key: "val_top100_hits", label: "Val Top-100 %", isPct: true },
  { key: "val_roc_auc", label: "Val ROC-AUC" },
  { key: "vac_fa_high_pct", label: "Vac FA@High %" },
];

function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase();
  let bg = "var(--bg-subtle)";
  let color = "var(--text-secondary)";
  if (s.includes("live") || s.includes("#1")) {
    bg = "var(--signal-low)";
    color = "#ffffff";
  } else if (s.includes("cold-start") || s.includes("held") || s.includes("gate")) {
    bg = "var(--accent-soft)";
    color = "var(--accent)";
  } else if (s.includes("rejected")) {
    bg = "rgba(220,38,38,0.12)";
    color = "var(--signal-high)";
  } else if (s.includes("oracle")) {
    bg = "rgba(217,119,6,0.14)";
    color = "var(--signal-watch)";
  }
  return (
    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold whitespace-nowrap" style={{ backgroundColor: bg, color }}>
      {status}
    </span>
  );
}

export default function ModelAndDriftLabPage() {
  const toast = useToast();
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [research, setResearch] = useState<ResearchSummaryPayload | null>(null);
  const [overviewError, setOverviewError] = useState<string | null>(null);

  const [scenario, setScenario] = useState("normal");
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null);
  const [drift, setDrift] = useState<DriftResponse | null>(null);
  const [driftLoading, setDriftLoading] = useState(false);
  const [driftError, setDriftError] = useState<string | null>(null);

  const [genTab, setGenTab] = useState<GenTab>("master");
  const [chartMetric, setChartMetric] = useState<ModelSortKey>("cv_ap_oof");
  const [sortKey, setSortKey] = useState<ModelSortKey>("cv_ap_oof");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [v1SortKey, setV1SortKey] = useState<V1SortKey>("pr_auc");
  const [v1SortDir, setV1SortDir] = useState<"asc" | "desc">("desc");

  const loadOverviewAndResearch = useCallback(() => {
    setOverviewError(null);
    Promise.all([api.overview(), api.researchSummary()])
      .then(([ov, res]) => {
        setOverview(ov);
        setResearch(res);
      })
      .catch((err) => setOverviewError(err instanceof Error ? err.message : String(err)));
  }, []);

  useEffect(() => {
    loadOverviewAndResearch();
  }, [loadOverviewAndResearch]);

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

  const activeCvRows = useMemo(() => {
    if (genTab === "v2") return research?.v2_leaderboard ?? [];
    if (genTab === "v4") return research?.v4_leaderboard ?? [];
    return research?.v3_leaderboard ?? overview?.leaderboard_v3 ?? [];
  }, [genTab, research, overview]);

  const sortedCvRows = useMemo(() => {
    const rows = [...activeCvRows];
    rows.sort((a, b) => {
      const av = Number(a[sortKey] ?? -Infinity);
      const bv = Number(b[sortKey] ?? -Infinity);
      return sortDir === "asc" ? av - bv : bv - av;
    });
    return rows;
  }, [activeCvRows, sortKey, sortDir]);

  const topCvModelName = useMemo(() => {
    if (activeCvRows.length === 0) return "";
    const best = [...activeCvRows].sort((a, b) => Number(b.cv_ap_oof ?? 0) - Number(a.cv_ap_oof ?? 0))[0];
    return String(best?.model ?? "");
  }, [activeCvRows]);

  const topValModelName = useMemo(() => {
    if (activeCvRows.length === 0) return "";
    const best = [...activeCvRows].sort((a, b) => Number(b.val_ap ?? 0) - Number(a.val_ap ?? 0))[0];
    return String(best?.model ?? "");
  }, [activeCvRows]);

  const sortedV1Rows = useMemo(() => {
    if (!research) return [];
    const rows = [...research.v1_leaderboard];
    rows.sort((a, b) => {
      const av = Number(a[v1SortKey] ?? -Infinity);
      const bv = Number(b[v1SortKey] ?? -Infinity);
      return v1SortDir === "asc" ? av - bv : bv - av;
    });
    return rows;
  }, [research, v1SortKey, v1SortDir]);

  const masterChartData = useMemo(() => {
    if (!research) return [];
    return research.master_progression.map((m) => ({
      model: m.model.replace(" (PowerTr.)", "").replace(", tuned", ""),
      val_pr_auc: Number(m.val_pr_auc.toFixed(4)),
      test_pr_auc: m.test_pr_auc !== null ? Number(m.test_pr_auc.toFixed(4)) : 0,
    }));
  }, [research]);

  const chartMetricCfg = CHART_METRICS.find((m) => m.key === chartMetric) ?? CHART_METRICS[0];

  const modelChartData = useMemo(() => {
    return [...activeCvRows]
      .map((row) => {
        const raw = Number(row[chartMetric] ?? 0);
        const val = chartMetricCfg.isPct ? Number((raw * 100).toFixed(2)) : Number(raw.toFixed(4));
        const name = String(row.model);
        return {
          model: name.length > 24 ? `${name.slice(0, 22)}...` : name,
          fullModel: name,
          value: val,
          isTop: name === topCvModelName || name === overview?.model_meta.model_name,
        };
      })
      .sort((a, b) => (chartMetric === "vac_fa_high_pct" ? a.value - b.value : b.value - a.value))
      .reverse();
  }, [activeCvRows, chartMetric, chartMetricCfg.isPct, topCvModelName, overview?.model_meta.model_name]);

  const pairedBootstrapTests = useMemo(() => {
    if (!research) return [];
    return research.statistical_tests.filter((t) => String(t.test_type) === "paired_bootstrap_delta_ap");
  }, [research]);

  const handleSort = (key: ModelSortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(key === "val_ece" || key === "vac_fa_high_pct" ? "asc" : "desc");
    }
  };

  const handleV1Sort = (key: V1SortKey) => {
    if (v1SortKey === key) {
      setV1SortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setV1SortKey(key);
      setV1SortDir("desc");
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

  const V1SortIcon = ({ col }: { col: V1SortKey }) => {
    if (v1SortKey !== col) return <ArrowUpDown className="w-3 h-3 opacity-45" aria-hidden="true" />;
    return v1SortDir === "asc" ? (
      <ArrowUp className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    ) : (
      <ArrowDown className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Model Evaluation, Test Results &amp; Live Drift Monitor (39 Models)</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Compare all 39 Unsupervised &amp; Semi-Supervised models across our 3 approaches, see why Two-Stage SSL
            Stacking won, and test live data drift.
          </p>
        </div>
        <Link
          href="/methodology"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold btn-secondary shrink-0"
        >
          <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Data &amp; SSL Study</span>
        </Link>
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

            <a
              href={api.sampleCsvUrl("batch")}
              download="sample_batch_25_meters.csv"
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium btn-secondary"
              title="Download a 25-meter wide-format sample CSV to test drift or batch upload"
            >
              <Download className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Sample CSV</span>
            </a>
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
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{drift.max_psi.toFixed(4)}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Mean PSI</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{drift.mean_psi.toFixed(4)}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Drifted features</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                  {drift.n_severe} severe / {drift.n_moderate} moderate
                </div>
              </div>
            </div>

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
                <div className="w-full h-[250px]">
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
                      <ReferenceLine x={0.1} stroke={CHART_COLORS.amber} strokeDasharray="4 3" />
                      <ReferenceLine x={0.25} stroke={CHART_COLORS.red} strokeDasharray="4 3" />
                      <Bar dataKey="psi" radius={[4, 4, 4, 4]} isAnimationActive={false}>
                        {psiChartData.map((entry) => (
                          <Cell
                            key={entry.feature}
                            fill={
                              entry.psi >= 0.25
                                ? CHART_COLORS.red
                                : entry.psi >= 0.1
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

            <div className="overflow-x-auto max-h-72 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b sticky top-0" style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-surface)", color: "var(--text-secondary)" }}>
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

      {/* 4-Generation Comparative Benchmark */}
      <section className="panel p-5 space-y-5">
        <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Model Comparison, Test Results &amp; Winner Selection</h2>
            <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
              All 39 candidates evaluated on identical splits (2,716 known + 24,988 unknown meters, verified on 3,995 val,
              tested once on 7,914 locked meters).
            </p>
          </div>

          <div
            className="flex flex-wrap gap-1 p-1 rounded-xl border w-fit"
            style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
            role="tablist"
            aria-label="Model benchmark generations"
          >
            {(
              [
                ["master", "Summary & Winner"],
                ["v1", "13-Feat Classic (12)"],
                ["v2", "45-Feat Grid SSL (7)"],
                ["v3", "63-Feat Stacking (13)"],
                ["v4", "MiniROCKET Gate (7)"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={genTab === key}
                onClick={() => setGenTab(key)}
                className="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition-colors"
                style={{
                  backgroundColor: genTab === key ? "var(--accent)" : "transparent",
                  color: genTab === key ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {overviewError ? (
          <div
            className="panel-subtle p-3 flex items-center justify-between gap-2 text-xs"
            style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
          >
            <span>Failed to load model benchmarks: {overviewError}</span>
            <button
              type="button"
              onClick={loadOverviewAndResearch}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded border font-semibold cursor-pointer btn-secondary"
            >
              <RefreshCw className="w-3 h-3" /> Retry
            </button>
          </div>
        ) : !overview || !research ? (
          <div className="space-y-3">
            <div className="panel-subtle animate-pulse h-64" />
            <div className="panel-subtle animate-pulse h-48" />
          </div>
        ) : genTab === "master" ? (
          <div className="space-y-5">
            <div
              className="panel-subtle p-4 border space-y-1.5"
              style={{ backgroundColor: "var(--accent-soft)", borderColor: "var(--accent)" }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-sm font-semibold" style={{ color: "var(--accent)" }}>
                  Chosen Production Winner: Two-Stage SSL Stacking (v3_stacking_63feat)
                </div>
                <span
                  className="px-2 py-0.5 rounded-full text-[10px] font-semibold"
                  style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
                >
                  69.0% Test Top-100 · +165.8% ROI
                </span>
              </div>
              <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                Stage 1 learns 9 grid clues (PCA, K-Means, Isolation Forest, 30-NN) from the 24,988 unknown meters and
                adds them to 54 customer behaviors (63 clues total). Stage 2 trains 5 specialist models (LightGBM,
                CatBoost, XGBoost, HistGradientBoosting, Logistic Regression) and combines them with a Logistic
                Regression judge — catching <strong>69 thieves per 100 visits</strong> with only{" "}
                <strong>3.30% vacation false alarms</strong> on the untouched 7,914-meter test set.
              </p>
            </div>

            <div className="panel-subtle p-4">
              <div className="text-xs font-semibold mb-2">
                Cross-Generation PR-AUC Progression (Validation vs. Locked Test Holdout)
              </div>
              <div className="w-full h-[260px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={masterChartData} margin={{ top: 8, right: 16, left: 0, bottom: 24 }}>
                    <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="model"
                      tick={{ fontSize: 10, fill: "var(--text-secondary)" }}
                      tickLine={false}
                      interval={0}
                      angle={-18}
                      textAnchor="end"
                      height={54}
                    />
                    <YAxis tick={CHART_AXIS_TICK} tickLine={false} domain={[0, 0.38]} />
                    <Tooltip
                      contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                      labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                      itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                      formatter={(v: unknown, n: string) => [Number(v) === 0 ? "Locked / n/a" : Number(v).toFixed(4), n]}
                    />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="val_pr_auc" name="Val PR-AUC" fill={CHART_COLORS.primary} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="test_pr_auc" name="Test PR-AUC (unlocked winners)" fill={CHART_COLORS.emerald} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <tr>
                    <th className="py-2 pr-3 font-medium">Model</th>
                    <th className="py-2 pr-3 font-medium">Approach (3 Ways)</th>
                    <th className="py-2 pr-3 font-medium">Feats</th>
                    <th className="py-2 pr-3 font-medium">5-Fold CV AP</th>
                    <th className="py-2 pr-3 font-medium">Val PR-AUC</th>
                    <th className="py-2 pr-3 font-medium">Val Top-100</th>
                    <th className="py-2 pr-3 font-medium">Test PR-AUC</th>
                    <th className="py-2 pr-3 font-medium">Test Top-100</th>
                    <th className="py-2 pr-3 font-medium">Test ROC</th>
                    <th className="py-2 font-medium">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {research.master_progression.map((row) => (
                    <tr
                      key={row.model}
                      className="table-row-hover"
                      style={{ backgroundColor: row.status === "LIVE PROD" ? "var(--accent-soft)" : undefined }}
                    >
                      <td className="py-2.5 pr-3 font-mono-code font-semibold">{row.model}</td>
                      <td className="py-2.5 pr-3">{row.paradigm}</td>
                      <td className="py-2.5 pr-3 font-mono-code">{row.n_features.toLocaleString()}</td>
                      <td className="py-2.5 pr-3 font-mono-code">
                        {row.cv_ap_oof !== null ? row.cv_ap_oof.toFixed(4) : "n/a"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono-code">{row.val_pr_auc.toFixed(4)}</td>
                      <td className="py-2.5 pr-3 font-mono-code">{(row.val_top100 * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-3 font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                        {row.test_pr_auc !== null ? row.test_pr_auc.toFixed(4) : "Locked"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono-code font-semibold">
                        {row.test_top100 !== null ? `${(row.test_top100 * 100).toFixed(1)}%` : "Locked"}
                      </td>
                      <td className="py-2.5 pr-3 font-mono-code">
                        {row.test_roc !== null ? row.test_roc.toFixed(4) : "Locked"}
                      </td>
                      <td className="py-2.5">
                        <StatusBadge status={row.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : genTab === "v1" ? (
          <div className="space-y-6">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <tr>
                    <th className="py-2 pr-3 font-medium">v1 Candidate (13 features)</th>
                    <th className="py-2 pr-3 font-medium">Paradigm</th>
                    <th className="py-2 pr-3 font-medium">Settings</th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleV1Sort("pr_auc")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Val PR-AUC <V1SortIcon col="pr_auc" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleV1Sort("top100_hits")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Top-100 <V1SortIcon col="top100_hits" />
                      </button>
                    </th>
                    <th className="py-2 pr-3 font-medium">
                      <button type="button" onClick={() => handleV1Sort("roc_auc")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        ROC-AUC <V1SortIcon col="roc_auc" />
                      </button>
                    </th>
                    <th className="py-2 font-medium">
                      <button type="button" onClick={() => handleV1Sort("f1 at 0.5")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        F1 @ 0.5 <V1SortIcon col="f1 at 0.5" />
                      </button>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {sortedV1Rows.map((row) => (
                    <tr
                      key={`${row.model}-${row.settings}`}
                      className="table-row-hover"
                      style={{ backgroundColor: row["tied with best"] ? "var(--accent-soft)" : undefined }}
                    >
                      <td className="py-2 pr-3 font-semibold">
                        <div className="flex items-center gap-2">
                          <span>{row.model}</span>
                          {row["tied with best"] ? <StatusBadge status="#1 v1" /> : null}
                        </div>
                      </td>
                      <td className="py-2 pr-3">
                        <StatusBadge status={row.paradigm} />
                      </td>
                      <td className="py-2 pr-3 font-mono-code text-[11px]" style={{ color: "var(--text-secondary)" }}>
                        {row.settings}
                      </td>
                      <td className="py-2 pr-3 font-mono-code font-semibold">
                        {Number(row.pr_auc).toFixed(4)}
                        {row["pr_auc std"] ? ` +/- ${Number(row["pr_auc std"]).toFixed(4)}` : ""}
                      </td>
                      <td className="py-2 pr-3 font-mono-code">{(Number(row.top100_hits) * 100).toFixed(1)}%</td>
                      <td className="py-2 pr-3 font-mono-code">{Number(row.roc_auc).toFixed(4)}</td>
                      <td className="py-2 font-mono-code">{Number(row["f1 at 0.5"]).toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* Self-training audit */}
              <div className="panel-subtle p-4 space-y-2.5">
                <div className="text-xs font-semibold">Self-Training Confirmation-Bias Audit (vs. Hidden Unlabelled Truth)</div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                      <tr>
                        <th className="py-1.5 pr-2 font-medium">Setting</th>
                        <th className="py-1.5 pr-2 font-medium">Val PR-AUC</th>
                        <th className="py-1.5 pr-2 font-medium">Top-100</th>
                        <th className="py-1.5 font-medium">Pseudo-Thieves Wrong</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                      {research.v1_self_training_audit.map((st) => (
                        <tr key={st.setting}>
                          <td className="py-1.5 pr-2 font-mono-code">{st.setting}</td>
                          <td className="py-1.5 pr-2 font-mono-code">{Number(st.pr_auc).toFixed(4)}</td>
                          <td className="py-1.5 pr-2 font-mono-code">{(Number(st.top100_hits) * 100).toFixed(1)}%</td>
                          <td className="py-1.5 font-medium" style={{ color: st.pseudo_thieves_wrong.includes("wrong") ? "var(--signal-high)" : "var(--text-secondary)" }}>
                            {st.pseudo_thieves_wrong}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Audit Budget Yield */}
              <div className="panel-subtle p-4 space-y-2.5">
                <div className="text-xs font-semibold">Audit Budget Efficiency (Top 50 / 100 / 500 Field Visits)</div>
                <div className="overflow-x-auto max-h-56 overflow-y-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b sticky top-0" style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-subtle)", color: "var(--text-secondary)" }}>
                      <tr>
                        <th className="py-1.5 pr-2 font-medium">Budget</th>
                        <th className="py-1.5 pr-2 font-medium">Model</th>
                        <th className="py-1.5 pr-2 font-medium">Thieves</th>
                        <th className="py-1.5 pr-2 font-medium">Hit Rate</th>
                        <th className="py-1.5 font-medium">Lift</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                      {research.v1_audit_budget.map((b, idx) => (
                        <tr key={`${b.budget}-${b.model}-${idx}`}>
                          <td className="py-1.5 pr-2 font-mono-code">Top {b.budget}</td>
                          <td className="py-1.5 pr-2">{b.model}</td>
                          <td className="py-1.5 pr-2 font-mono-code">{b.thieves_found}</td>
                          <td className="py-1.5 pr-2 font-mono-code font-semibold">{b.hit_rate_pct}%</td>
                          <td className="py-1.5 font-mono-code">{b.lift_vs_random}x</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="panel-subtle p-3 space-y-2">
                <div className="text-xs font-semibold">All 12 First-Generation SSL &amp; Unsupervised Candidates (13 Features)</div>
                <div className="rounded-lg border bg-white p-2" style={{ borderColor: "var(--border-subtle)" }}>
                  <img
                    src={api.reportFigureUrl("day8_01_model_comparison.png")}
                    alt="First-generation validation leaderboard across 12 SSL and Unsupervised models"
                    className="w-full h-72 object-contain mx-auto"
                    loading="lazy"
                  />
                </div>
              </div>
              <div className="panel-subtle p-3 space-y-2">
                <div className="text-xs font-semibold">Zero-Label Unsupervised Cold-Start Comparison</div>
                <div className="rounded-lg border bg-white p-2" style={{ borderColor: "var(--border-subtle)" }}>
                  <img
                    src={api.reportFigureUrl("anom_02_comparison.png")}
                    alt="Unsupervised Isolation Forest vs Local Outlier Factor comparison"
                    className="w-full h-72 object-contain mx-auto"
                    loading="lazy"
                  />
                </div>
              </div>
            </div>
          </div>
        ) : (
          /* v2, v3, v4 CV/Val Unified View */
          <div className="space-y-4">
            {genTab === "v4" ? (
              <div
                className="panel-subtle p-4 flex items-start gap-3 text-xs"
                style={{ borderColor: "var(--accent)", backgroundColor: "var(--accent-soft)" }}
              >
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--accent)" }} aria-hidden="true" />
                <div className="space-y-1">
                  <div className="font-semibold text-sm">
                    Why We Kept <code className="font-mono-code">{research.v4_promotion_gate.ref_model}</code> Instead of MiniROCKET Challengers
                  </div>
                  <p style={{ color: "var(--text-secondary)" }}>
                    {research.v4_promotion_gate.decision} Winner baseline:{" "}
                    <strong className="font-mono-code">
                      5-Fold CV {research.v4_promotion_gate.ref_cv_ap_oof} / Val {research.v4_promotion_gate.ref_val_ap}
                    </strong>
                    . Best CV challenger (Conformal SSL):{" "}
                    <strong className="font-mono-code">{research.v4_promotion_gate.best_cv_challenger}</strong> (
                    {research.v4_promotion_gate.best_cv_ap_oof} CV, slipped on Val). Best Val challenger:{" "}
                    <strong className="font-mono-code">{research.v4_promotion_gate.best_val_challenger}</strong> (
                    {research.v4_promotion_gate.best_val_ap} Val, slipped on CV).
                  </p>
                </div>
              </div>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                {genTab === "v2"
                  ? "Approach 3 (45 clues): combined 36 customer behaviors + 9 unlabelled grid clues (45-feat winner: v2_logreg_45feat, Test PR-AUC 0.2714, 56% Top-100)."
                  : genTab === "v3"
                    ? "Approach 3 + Conformal SSL (63 clues): added 18 episode/drop-streak clues + 9 unlabelled grid clues (Chosen Winner: v3_stacking_63feat, 69% Test Top-100)."
                    : "High-dimensional challengers: tested adding 1,008 MiniROCKET curve patterns + 14 grid residuals + Conformal filtering (neither beat our winner on both CV & Val)."}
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

            <div className="panel-subtle p-4">
              <div className="text-xs font-semibold mb-2">
                {genTab.toUpperCase()} Candidate Comparison by {chartMetricCfg.label}
              </div>
              <div className="w-full" style={{ height: `${Math.max(250, modelChartData.length * 22 + 40)}px` }}>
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
                      width={175}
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
                        <Cell key={entry.fullModel} fill={entry.isTop ? CHART_COLORS.emerald : CHART_COLORS.primary} />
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
                  {sortedCvRows.map((row) => {
                    const modelName = String(row.model);
                    const isDeployed = modelName === overview.model_meta.model_name;
                    const isTopCv = modelName === topCvModelName;
                    const isTopVal = modelName === topValModelName && !isTopCv;
                    return (
                      <tr
                        key={modelName}
                        className="table-row-hover"
                        style={{ backgroundColor: isDeployed || isTopCv ? "var(--accent-soft)" : undefined }}
                      >
                        <td className="py-2.5 pr-3 font-mono-code font-semibold">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span>{modelName}</span>
                            {isTopCv ? (
                              <span
                                className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-sans font-semibold text-white"
                                style={{ backgroundColor: "var(--signal-low)" }}
                              >
                                <Award className="w-2.5 h-2.5" aria-hidden="true" /> #1 CV
                              </span>
                            ) : null}
                            {isTopVal ? <StatusBadge status="#1 Val" /> : null}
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
                        <td className="py-2.5 pr-3 font-mono-code">{(Number(row.val_top100_hits) * 100).toFixed(1)}%</td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.val_roc_auc).toFixed(4)}</td>
                        <td className="py-2.5 pr-3 font-mono-code">{Number(row.val_ece).toFixed(4)}</td>
                        <td className="py-2.5 font-mono-code">{Number(row.vac_fa_high_pct).toFixed(2)}%</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

      {/* Post-Audit Calibration & Statistical Tests */}
      {research ? (
        <section className="panel p-5 space-y-5">
          <div>
            <h2 className="text-base font-semibold">Post-Audit Probability Calibration &amp; Statistical Significance</h2>
            <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Probability calibration curves, expected calibration error (ECE), and paired bootstrap significance across
              SSL and Unsupervised models.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="panel-subtle p-4 space-y-2.5">
              <div className="text-xs font-semibold">SSL Calibration Impact on Vacation False Alarms (Val n=3,995)</div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                    <tr>
                      <th className="py-1.5 pr-2 font-medium">Model</th>
                      <th className="py-1.5 pr-2 font-medium">Calib.</th>
                      <th className="py-1.5 pr-2 font-medium">Val ECE</th>
                      <th className="py-1.5 pr-2 font-medium">Mean Prob</th>
                      <th className="py-1.5 font-medium">Vac FA (p&gt;=0.20)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                    {research.post_audit_calibration.map((row, idx) => (
                      <tr key={`${row.model}-${row.calibration}-${idx}`}>
                        <td className="py-1.5 pr-2 font-medium">{String(row.model)}</td>
                        <td className="py-1.5 pr-2 font-mono-code">{String(row.calibration)}</td>
                        <td className="py-1.5 pr-2 font-mono-code">{Number(row.val_ece).toFixed(4)}</td>
                        <td className="py-1.5 pr-2 font-mono-code">{Number(row.mean_pred_prob).toFixed(4)}</td>
                        <td className="py-1.5 font-mono-code font-semibold">
                          {Number(row["vac_fa_p>=0.20_pct"]).toFixed(2)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel-subtle p-4 space-y-2.5">
              <div className="text-xs font-semibold">
                Paired Bootstrap AP Difference Tests (B = 2,000) &amp; McNemar Audit
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                    <tr>
                      <th className="py-1.5 pr-2 font-medium">Comparison</th>
                      <th className="py-1.5 pr-2 font-medium">Delta AP [95% CI]</th>
                      <th className="py-1.5 pr-2 font-medium">Holm p</th>
                      <th className="py-1.5 font-medium">Delta Top-100</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                    {pairedBootstrapTests.map((t) => (
                      <tr key={String(t.name)}>
                        <td className="py-1.5 pr-2 font-medium">{String(t.name)}</td>
                        <td className="py-1.5 pr-2 font-mono-code">
                          {Number(t.estimate) >= 0 ? "+" : ""}
                          {Number(t.estimate).toFixed(4)} [{Number(t.ci95_low).toFixed(3)}, {Number(t.ci95_high).toFixed(3)}]
                        </td>
                        <td className="py-1.5 pr-2 font-mono-code">{Number(t.p_holm).toFixed(4)}</td>
                        <td className="py-1.5 font-mono-code">+{Math.round(Number(t.delta_top100) * 100)} pts</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                Paired bootstrap (B = 2,000, Holm-Bonferroni corrected) confirms <code className="font-mono-code">v3_stacking_63feat</code>{" "}
                significantly outperforms zero-label Isolation Forest, Graph Label Spreading, and Wrapper Self-Training.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="panel-subtle p-3 space-y-2">
              <div className="text-xs font-semibold">5-Fold CV Calibration Curves (Unscaled vs. Sigmoid)</div>
              <div className="rounded-lg border bg-white p-2" style={{ borderColor: "var(--border-subtle)" }}>
                <img
                  src={api.reportFigureUrl("diag_01_cv_calibration.png")}
                  alt="5-fold CV calibration curve comparison"
                  className="w-full h-64 object-contain mx-auto"
                  loading="lazy"
                />
              </div>
            </div>
            <div className="panel-subtle p-3 space-y-2">
              <div className="text-xs font-semibold">Paired Bootstrap Statistical Difference Distribution</div>
              <div className="rounded-lg border bg-white p-2" style={{ borderColor: "var(--border-subtle)" }}>
                <img
                  src={api.reportFigureUrl("diag_04_statistical_comparison.png")}
                  alt="Paired bootstrap statistical comparison"
                  className="w-full h-64 object-contain mx-auto"
                  loading="lazy"
                />
              </div>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
