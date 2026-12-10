"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BookOpen,
  Box,
  ClipboardCheck,
  ExternalLink,
  FileText,
  FlaskConical,
  GitBranch,
  RefreshCw,
  Search,
  ShieldCheck,
  TrendingUp,
  Zap,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type CaseStatus, type OverviewPayload, type SearchMeterItem } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

export default function OverviewPage() {
  const router = useRouter();
  const [data, setData] = useState<OverviewPayload | null>(null);
  const [caseCounts, setCaseCounts] = useState<Record<CaseStatus, number> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);

  const [quickId, setQuickId] = useState("");
  const [quickMatches, setQuickMatches] = useState<SearchMeterItem[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const lookupRef = useRef<HTMLFormElement | null>(null);

  const loadDashboard = useCallback(() => {
    setRetrying(true);
    setError(null);
    Promise.allSettled([api.overview(), api.cases()])
      .then(([ovRes, casesRes]) => {
        if (ovRes.status === "fulfilled") {
          setData(ovRes.value);
        } else {
          setError(ovRes.reason instanceof Error ? ovRes.reason.message : String(ovRes.reason));
        }
        if (casesRes.status === "fulfilled") {
          setCaseCounts(casesRes.value.counts);
        }
      })
      .finally(() => setRetrying(false));
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  // Debounced live autocomplete for hero quick lookup
  useEffect(() => {
    const trimmed = quickId.trim();
    if (!trimmed) {
      setQuickMatches([]);
      return;
    }
    let active = true;
    const t = window.setTimeout(() => {
      api
        .searchMeters(trimmed, 5, "all")
        .then((res) => {
          if (active) setQuickMatches(res.items);
        })
        .catch(() => {
          if (active) setQuickMatches([]);
        });
    }, 180);
    return () => {
      active = false;
      window.clearTimeout(t);
    };
  }, [quickId]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (lookupRef.current && !lookupRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleQuickInspect = (e: React.FormEvent) => {
    e.preventDefault();
    setShowDropdown(false);
    const cleaned = quickId.trim();
    if (cleaned) {
      router.push(`/?id=${encodeURIComponent(cleaned)}`);
    } else {
      router.push("/");
    }
  };

  if (error) {
    return (
      <div className="panel p-6 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold">Backend connection unavailable</h1>
            <p className="text-sm mt-1" style={{ color: "var(--text-secondary)" }}>
              Start the FastAPI backend on port 8000 and retry. Details: {error}
            </p>
          </div>
          <button
            type="button"
            onClick={loadDashboard}
            disabled={retrying}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-primary shrink-0"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${retrying ? "animate-spin" : ""}`} />
            {retrying ? "Connecting..." : "Retry connection"}
          </button>
        </div>
        <pre
          className="p-3 rounded-lg border text-xs font-mono-code overflow-x-auto"
          style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
        >
          <code>uvicorn backend.main:app --host 127.0.0.1 --port 8000</code>
        </pre>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <div className="panel p-6 sm:p-8 space-y-5 animate-pulse">
          <div className="h-4 w-56 rounded" style={{ backgroundColor: "var(--bg-subtle)" }} />
          <div className="h-8 w-3/4 rounded" style={{ backgroundColor: "var(--bg-subtle)" }} />
          <div className="h-12 w-full rounded" style={{ backgroundColor: "var(--bg-subtle)" }} />
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3 pt-2">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="h-24 rounded-lg" style={{ backgroundColor: "var(--bg-subtle)" }} />
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="panel p-5 animate-pulse h-28" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="panel p-5 animate-pulse h-[320px]" />
          <div className="panel p-5 animate-pulse h-[320px]" />
        </div>
      </div>
    );
  }

  const v1t = data.version_progression.v1.test;
  const v2t = data.version_progression.v2.test;
  const v3t = data.version_progression.v3.test;

  const progressionData = [
    {
      stage: "Approach 2: Self-Train (13)",
      pr_auc: Number(v1t?.pr_auc ?? 0.2258),
      roc_auc: Number(v1t?.roc_auc ?? 0.7089),
      top100: Number(v1t?.top100_hits ?? 0.48) * 100,
    },
    {
      stage: "Approach 3: LogReg (45)",
      pr_auc: Number(v2t?.pr_auc ?? 0.2714),
      roc_auc: Number(v2t?.roc_auc ?? 0.7349),
      top100: Number(v2t?.top100_hits ?? 0.56) * 100,
    },
    {
      stage: "Approach 3: Stacking (63)",
      pr_auc: Number(v3t?.pr_auc ?? 0.3261),
      roc_auc: Number(v3t?.roc_auc ?? 0.768),
      top100: Number(v3t?.top100_hits ?? 0.69) * 100,
    },
  ];

  // Pivot early detection horizons by days
  const horizonDays = Array.from(new Set(data.early_detection_horizons.map((h) => h.horizon_days))).sort(
    (a, b) => a - b
  );
  const horizonRows = horizonDays.map((d) => {
    const lgb = data.early_detection_horizons.find((r) => r.horizon_days === d && r.model.includes("LightGBM"));
    const cb = data.early_detection_horizons.find((r) => r.horizon_days === d && r.model.includes("CatBoost"));
    const ifor = data.early_detection_horizons.find((r) => r.horizon_days === d && r.model.includes("Isolation"));
    return {
      label: `${Math.round(d / 30.4)}m (${d}d)`,
      LightGBM_Top100: lgb ? Math.round(lgb.val_top100_hits * 100) : null,
      CatBoost_Top100: cb ? Math.round(cb.val_top100_hits * 100) : null,
      IForest_Top100: ifor ? Math.round(ifor.val_top100_hits * 100) : null,
    };
  });

  // Pivot Audit Budget Efficiency across SSL & Unsupervised models
  const budgets = Array.from(new Set((data.audit_budget_comparison ?? []).map((r) => r.budget))).sort(
    (a, b) => a - b
  );
  const budgetRows = budgets.map((b) => {
    const pick = (needle: string) =>
      data.audit_budget_comparison.find((r) => r.budget === b && r.model.includes(needle))?.thieves_found ?? 0;
    return {
      budget: `Top ${b}`,
      SSLStack: pick("v3_stacking_63feat"),
      SelfTraining: pick("Self-Training"),
      LabelSpreading: pick("Label Spreading"),
      IForest: pick("Isolation Forest"),
      Random: pick("Random"),
    };
  });

  const v1PrAuc = Number(v1t?.pr_auc ?? 0.2258);
  const v1Top100 = Number(v1t?.top100_hits ?? 0.48);
  const testPrAuc = Number(v3t?.pr_auc ?? 0.3261);
  const testTop100 = Number(v3t?.top100_hits ?? 0.69);
  const testRoc = Number(v3t?.roc_auc ?? 0.768);
  const vacFa = Number(v3t?.vac_fa_high_pct ?? 3.3);
  const netRoiPct = ((testTop100 * 100 * 9630 - 250000) / 250000) * 100;

  const prAucDelta = testPrAuc - v1PrAuc;
  const top100DeltaPts = (testTop100 - v1Top100) * 100;
  const baseRate = data.dataset_summary.base_theft_rate || 0.0901;

  return (
    <div className="space-y-6">
      {/* Hero section */}
      <section className="panel p-6 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-medium" style={{ color: "var(--accent)" }}>
              <Zap className="w-4 h-4" aria-hidden="true" />
              <span>
                Semi-Supervised &amp; Unsupervised ML · Chosen Model: Two-Stage SSL Stacking ({data.model_meta.model_name})
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold leading-tight">
              Catch electricity bypasses without flagging vacationing households
            </h1>
            <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Random checks find under 9% thieves. Across{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                42,372 SGCC smart meters
              </strong>{" "}
              ({data.dataset_summary.active_meters.toLocaleString()} active), only{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                10% ({data.dataset_summary.labelled_active.toLocaleString()}) have verified labels
              </strong>{" "}
              while{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                90% ({data.dataset_summary.unlabelled_active.toLocaleString()}) are unknown
              </strong>
              . Watchdog uses those unknown meters to extract 9 grid clues (+54 customer behaviors = 63 features), combines
              5 specialist models via Stacking, catches{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                69% of thieves per 100 visits
              </strong>
              , holds holiday false alarms to{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                {vacFa.toFixed(2)}%
              </strong>
              , and delivers +{netRoiPct.toFixed(1)}% audit ROI.
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Link
                href="/methodology"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary"
              >
                <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Data, Cleaning &amp; SSL Study</span>
              </Link>
              <Link
                href="/models"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold btn-secondary"
              >
                <FlaskConical className="w-3.5 h-3.5" aria-hidden="true" />
                <span>39-Model SSL Lab</span>
              </Link>
              <a
                href={api.reportPdfUrl(false)}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold btn-secondary"
              >
                <FileText className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Full Report (PDF)</span>
              </a>
              <a
                href="https://github.com/habdeselam/smart-meter-theft-watchdog"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold btn-secondary"
              >
                <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                <span>GitHub Repository</span>
              </a>
            </div>
          </div>

          <form ref={lookupRef} onSubmit={handleQuickInspect} className="w-full lg:w-96 space-y-2 relative">
            <label htmlFor="overview-quick-lookup" className="block text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
              Quick meter lookup
            </label>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search
                  className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2"
                  style={{ color: "var(--text-muted)" }}
                  aria-hidden="true"
                />
                <input
                  id="overview-quick-lookup"
                  type="text"
                  value={quickId}
                  onFocus={() => setShowDropdown(true)}
                  onChange={(e) => {
                    setQuickId(e.target.value);
                    setShowDropdown(true);
                  }}
                  placeholder="CONS_NO (or Ctrl+K)..."
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border font-mono-code focus:outline-none"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-strong)",
                    color: "var(--text-primary)",
                  }}
                />
              </div>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg text-sm font-semibold cursor-pointer shrink-0 btn-primary"
              >
                Inspect
              </button>
            </div>
            {showDropdown && quickId.trim() && quickMatches.length > 0 ? (
              <div
                className="absolute left-0 right-0 top-full mt-1.5 z-30 panel p-1.5 space-y-1"
                style={{ boxShadow: "var(--shadow-elevated)", borderColor: "var(--border-strong)" }}
              >
                {quickMatches.map((m) => (
                  <button
                    key={m.cons_no}
                    type="button"
                    onClick={() => {
                      setShowDropdown(false);
                      router.push(`/?id=${encodeURIComponent(m.cons_no)}`);
                    }}
                    className="w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-md text-left text-xs cursor-pointer table-row-hover"
                  >
                    <span className="font-mono-code font-medium truncate">{m.cons_no}</span>
                    <span className="flex items-center gap-2 shrink-0">
                      <span className="font-mono-code tabular-nums" style={{ color: "var(--text-secondary)" }}>
                        {m.probability !== null ? `${(m.probability * 100).toFixed(1)}%` : "0 kWh"}
                      </span>
                      <RiskBadge tier={m.risk_tier} />
                    </span>
                  </button>
                ))}
              </div>
            ) : null}
          </form>
        </div>

        {/* Semi-Supervised Split Bar */}
        <div
          className="mt-5 p-3 rounded-xl border flex flex-wrap items-center justify-between gap-2 text-xs"
          style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
        >
          <div className="flex items-center gap-2 font-semibold">
            <GitBranch className="w-4 h-4" style={{ color: "var(--accent)" }} aria-hidden="true" />
            <span>Stratified Semi-Supervised Split</span>
          </div>
          <div className="flex flex-wrap items-center gap-2 font-mono-code text-[11px]">
            <span className="px-2.5 py-1 rounded-full border" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}>
              <strong>{data.dataset_summary.labelled_active.toLocaleString()}</strong> Labelled (10% train)
            </span>
            <span className="px-2.5 py-1 rounded-full border" style={{ backgroundColor: "var(--accent-soft)", borderColor: "var(--accent)", color: "var(--accent)" }}>
              <strong>{data.dataset_summary.unlabelled_active.toLocaleString()}</strong> Unlabelled (90% train)
            </span>
            <span className="px-2.5 py-1 rounded-full border" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}>
              <strong>{data.dataset_summary.val_active.toLocaleString()}</strong> Val
            </span>
            <span className="px-2.5 py-1 rounded-full border" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}>
              <strong>{data.dataset_summary.test_active.toLocaleString()}</strong> Locked Test
            </span>
            <span className="px-2.5 py-1 rounded-full border" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
              <strong>{data.dataset_summary.inactive_meters.toLocaleString()}</strong> Excluded All-Zero
            </span>
          </div>
        </div>

        {/* How Watchdog Uses the 90% Unknown Meters (3 Approaches) */}
        <div
          className="mt-4 p-4 rounded-xl border space-y-3"
          style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-semibold">
              How Watchdog Uses the 90% Unknown Meters (3 Plain Approaches)
            </div>
            <div className="flex items-center gap-3 text-xs">
              <Link href="/methodology" className="font-semibold hover:underline" style={{ color: "var(--accent)" }}>
                How each works →
              </Link>
              <Link href="/models" className="font-semibold hover:underline" style={{ color: "var(--accent)" }}>
                Compare all 39 models →
              </Link>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="panel-subtle p-3 space-y-1">
              <div className="font-semibold">1. Unsupervised (0% Labels)</div>
              <p style={{ color: "var(--text-secondary)" }}>
                <strong>Isolation Forest &amp; LOF</strong> ignore labels and flag the weirdest consumption curves
                (catches 64% in Top-50 cold-start checks).
              </p>
            </div>
            <div className="panel-subtle p-3 space-y-1">
              <div className="font-semibold">2. Guess / Spread Labels (?)</div>
              <p style={{ color: "var(--text-secondary)" }}>
                <strong>Self-Training, Label Spreading &amp; Conformal SSL</strong> infer labels on confident unknown
                meters before retraining (up to 0.3392 Val AP).
              </p>
            </div>
            <div
              className="panel-subtle p-3 space-y-1 border"
              style={{ backgroundColor: "var(--accent-soft)", borderColor: "var(--accent)" }}
            >
              <div className="font-semibold" style={{ color: "var(--accent)" }}>
                3. Chosen: 9 Grid Clues + Stacking
              </div>
              <p style={{ color: "var(--text-secondary)" }}>
                Extracts 9 unsupervised clues from the 24,988 unknown meters (+54 behaviors = 63 clues) and blends 5
                specialists → <strong>69% Test Top-100</strong>.
              </p>
            </div>
          </div>
        </div>

        {/* Live Field Audit Pipeline strip */}
        {caseCounts ? (
          <div
            className="mt-5 p-3 rounded-xl border flex flex-wrap items-center justify-between gap-3 text-xs"
            style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
          >
            <div className="flex items-center gap-2 font-semibold">
              <ClipboardCheck className="w-4 h-4" style={{ color: "var(--accent)" }} aria-hidden="true" />
              <span>Live Field Audit Pipeline (SQLite)</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-1 rounded-full border font-mono-code" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}>
                Queued: <strong>{caseCounts.queued ?? 0}</strong>
              </span>
              <span className="px-2.5 py-1 rounded-full border font-mono-code" style={{ backgroundColor: "var(--accent-soft)", borderColor: "var(--accent)", color: "var(--accent)" }}>
                Dispatched: <strong>{caseCounts.dispatched ?? 0}</strong>
              </span>
              <span className="px-2.5 py-1 rounded-full border font-mono-code" style={{ backgroundColor: "rgba(220,38,38,0.12)", borderColor: "rgba(220,38,38,0.3)", color: "var(--signal-high)" }}>
                Confirmed Theft: <strong>{caseCounts.confirmed_theft ?? 0}</strong>
              </span>
              <span className="px-2.5 py-1 rounded-full border font-mono-code" style={{ backgroundColor: "rgba(5,150,105,0.12)", borderColor: "rgba(5,150,105,0.3)", color: "var(--signal-low)" }}>
                False Alarm: <strong>{caseCounts.false_alarm ?? 0}</strong>
              </span>
              <Link href="/queue" className="inline-flex items-center gap-1 font-semibold hover:underline ml-1" style={{ color: "var(--accent)" }}>
                Manage queue <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        ) : null}

        {/* Showcase quick links + 3D Feeder Portal */}
        <div className="mt-5 pt-5 border-t space-y-4" style={{ borderColor: "var(--border-subtle)" }}>
          <Link
            href="/grid-3d"
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl border card-interactive"
            style={{
              backgroundColor: "var(--accent-soft)",
              borderColor: "var(--border-strong)",
            }}
          >
            <div className="flex items-start sm:items-center gap-3">
              <div
                className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0 text-white"
                style={{ backgroundColor: "var(--accent)" }}
              >
                <Box className="w-5 h-5" aria-hidden="true" />
              </div>
              <div>
                <div className="text-sm font-semibold flex flex-wrap items-center gap-2">
                  <span>Explore the Interactive 3D Urban Feeder Digital Twin</span>
                  <span
                    className="px-1.5 py-0.5 rounded text-[10px] font-mono-code font-bold text-white"
                    style={{ backgroundColor: "var(--accent)" }}
                  >
                    WebGL2 PBR
                  </span>
                </div>
                <p className="text-xs mt-0.5" style={{ color: "var(--text-secondary)" }}>
                  Inspect 48 live meters in a realistic distribution streetscape with MV/LV substation, physical bypass jumpers, solar shifts &amp; crew routing.
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold shrink-0" style={{ color: "var(--accent)" }}>
              Launch 3D Scene <ArrowRight className="w-3.5 h-3.5" />
            </span>
          </Link>

          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Inspect curated validation showcase meters
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
            {data.showcase_meters.map((m) => (
              <Link
                key={m.key}
                href={`/?id=${encodeURIComponent(m.cons_no)}`}
                className="panel-subtle p-3.5 card-interactive flex flex-col justify-between gap-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold">{m.label}</span>
                  <RiskBadge tier={m.risk_tier} />
                </div>
                <p className="text-xs leading-snug" style={{ color: "var(--text-secondary)" }}>
                  {m.description}
                </p>
                <div className="flex items-center justify-between pt-1.5 border-t text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                  <span className="font-mono-code" style={{ color: "var(--text-muted)" }}>
                    {m.lvl_mean.toFixed(1)} kWh/d · {m.drop_longest_low_run}d low
                  </span>
                  <span className="font-semibold font-mono-code tabular-nums" style={{ color: "var(--accent)" }}>
                    {(m.probability * 100).toFixed(1)}%
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Primary KPI row */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="panel p-5 border-t-2" style={{ borderTopColor: "var(--accent)" }}>
          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Untouched test PR-AUC
          </div>
          <div className="mt-1.5 text-3xl font-bold font-display tabular-nums">{testPrAuc.toFixed(4)}</div>
          <div
            className="mt-1 text-xs font-medium"
            style={{ color: prAucDelta >= 0 ? "var(--signal-low)" : "var(--signal-high)" }}
          >
            {prAucDelta >= 0 ? "+" : ""}
            {prAucDelta.toFixed(4)} over v1 baseline ({v1PrAuc.toFixed(4)})
          </div>
        </div>
        <div className="panel p-5 border-t-2" style={{ borderTopColor: "var(--signal-low)" }}>
          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Untouched test Top-100 hits
          </div>
          <div className="mt-1.5 text-3xl font-bold font-display tabular-nums">{(testTop100 * 100).toFixed(1)}%</div>
          <div className="mt-1 text-xs font-medium" style={{ color: "var(--signal-low)" }}>
            {(testTop100 / baseRate).toFixed(2)}x random lift ({top100DeltaPts >= 0 ? "+" : ""}
            {top100DeltaPts.toFixed(1)} pts vs v1)
          </div>
        </div>
        <div className="panel p-5 border-t-2" style={{ borderTopColor: "var(--accent)" }}>
          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Untouched test ROC-AUC
          </div>
          <div className="mt-1.5 text-3xl font-bold font-display tabular-nums">{testRoc.toFixed(4)}</div>
          <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
            {data.dataset_summary.test_active.toLocaleString()} held-out meters
          </div>
        </div>
        <div className="panel p-5 border-t-2" style={{ borderTopColor: "var(--signal-watch)" }}>
          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Vacation honest false alarms
          </div>
          <div className="mt-1.5 text-3xl font-bold font-display tabular-nums">{vacFa.toFixed(2)}%</div>
          <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
            High tier (&gt;= {(data.model_meta.risk_cutoffs.High * 100).toFixed(1)}%) on recovered dips
          </div>
        </div>
      </section>

      {/* Charts Grid */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="panel p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-base font-semibold">How Our Models Improved on Untouched Test Meters</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Sealed test results from Classical Self-Training (13 clues) to Approach 3 LogReg (45) to Chosen Stacking (63 clues)
              </p>
            </div>
            <TrendingUp className="w-4 h-4" style={{ color: "var(--accent)" }} aria-hidden="true" />
          </div>
          <div className="w-full h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={progressionData} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="stage" tick={CHART_AXIS_TICK} tickLine={false} />
                <YAxis tick={CHART_AXIS_TICK} tickLine={false} domain={[0, 0.9]} />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                  labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                  itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                  formatter={(value: unknown, name: string) => [Number(value).toFixed(4), name]}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="pr_auc" name="Test PR-AUC" fill={CHART_COLORS.primary} radius={[4, 4, 0, 0]} />
                <Bar dataKey="roc_auc" name="Test ROC-AUC" fill={CHART_COLORS.emerald} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-base font-semibold">Early-detection horizon (6 to 34 months)</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Validation Top-100 hit rate (%) as historical smart-meter window grows
              </p>
            </div>
          </div>
          <div className="w-full h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={horizonRows} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={CHART_AXIS_TICK} tickLine={false} />
                <YAxis tick={CHART_AXIS_TICK} tickLine={false} unit="%" domain={[0, 75]} />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                  labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                  itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                  formatter={(value: unknown, name: string) => [`${value}%`, name]}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line
                  type="monotone"
                  dataKey="LightGBM_Top100"
                  name="SSL LightGBM (63D)"
                  stroke={CHART_COLORS.primary}
                  strokeWidth={2.3}
                  dot={{ r: 4 }}
                />
                <Line
                  type="monotone"
                  dataKey="CatBoost_Top100"
                  name="SSL CatBoost (63D)"
                  stroke={CHART_COLORS.amber}
                  strokeWidth={2.3}
                  dot={{ r: 4 }}
                />
                <Line
                  type="monotone"
                  dataKey="IForest_Top100"
                  name="Unsup. IForest (0-label)"
                  stroke={CHART_COLORS.muted}
                  strokeWidth={1.8}
                  strokeDasharray="4 3"
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* SSL & Unsupervised Audit Yield & Conformal */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="panel p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-base font-semibold">SSL &amp; Unsupervised audit yield (50 / 100 / 500 field visits)</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Confirmed thieves recovered across inspection budgets on {data.dataset_summary.val_active.toLocaleString()}{" "}
                validation meters vs. random checks
              </p>
            </div>
            <Link
              href="/queue"
              className="text-xs font-semibold flex items-center gap-1 hover:underline shrink-0"
              style={{ color: "var(--accent)" }}
            >
              Open queue <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="w-full h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={budgetRows} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="budget" tick={CHART_AXIS_TICK} tickLine={false} />
                <YAxis tick={CHART_AXIS_TICK} tickLine={false} />
                <Tooltip
                  contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                  labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                  itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="SSLStack" name="v3 SSL Stack (63D)" fill={CHART_COLORS.primary} radius={[3, 3, 0, 0]} />
                <Bar dataKey="SelfTraining" name="Self-Training SSL (63D)" fill={CHART_COLORS.emerald} radius={[3, 3, 0, 0]} />
                <Bar dataKey="LabelSpreading" name="Label Spreading (63D)" fill={CHART_COLORS.amber} radius={[3, 3, 0, 0]} />
                <Bar dataKey="IForest" name="Isolation Forest (0-label)" fill="#EA580C" radius={[3, 3, 0, 0]} />
                <Bar dataKey="Random" name="Random Checks (9%)" fill={CHART_COLORS.muted} radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <ShieldCheck className="w-4 h-4" style={{ color: "var(--signal-low)" }} aria-hidden="true" />
              <h2 className="text-base font-semibold">Mondrian conformal guarantee</h2>
            </div>
            <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
              Finite-sample class-conditional error control calibrated on{" "}
              {data.dataset_summary.val_active.toLocaleString()} validation meters at 90% target coverage.
            </p>
            {data.conformal_val_coverage ? (
              <div className="space-y-3">
                {/* Visual verdict split bar */}
                <div className="space-y-1.5">
                  <div className="h-2.5 w-full rounded-full overflow-hidden flex" style={{ backgroundColor: "var(--bg-subtle)" }}>
                    <div
                      style={{
                        width: `${data.conformal_val_coverage.certain_honest_pct}%`,
                        backgroundColor: CHART_COLORS.emerald,
                      }}
                      title={`Certain Honest: ${data.conformal_val_coverage.certain_honest_pct}%`}
                    />
                    <div
                      style={{
                        width: `${data.conformal_val_coverage.uncertain_pct}%`,
                        backgroundColor: CHART_COLORS.amber,
                      }}
                      title={`Uncertain: ${data.conformal_val_coverage.uncertain_pct}%`}
                    />
                    <div
                      style={{
                        width: `${data.conformal_val_coverage.certain_theft_pct}%`,
                        backgroundColor: CHART_COLORS.red,
                      }}
                      title={`Certain Theft: ${data.conformal_val_coverage.certain_theft_pct}%`}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[10px]" style={{ color: "var(--text-muted)" }}>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.emerald }} /> Honest
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.amber }} /> Uncertain
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CHART_COLORS.red }} /> Theft
                    </span>
                  </div>
                </div>

                <div className="space-y-2 text-sm">
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                    <span style={{ color: "var(--text-secondary)" }}>Honest empirical coverage</span>
                    <span className="font-mono-code font-semibold">
                      {(data.conformal_val_coverage.honest_coverage * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                    <span style={{ color: "var(--text-secondary)" }}>Theft empirical coverage</span>
                    <span className="font-mono-code font-semibold">
                      {(data.conformal_val_coverage.theft_coverage * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                    <span style={{ color: "var(--text-secondary)" }}>Certain Honest verdicts</span>
                    <span className="font-mono-code font-semibold" style={{ color: "var(--signal-low)" }}>
                      {data.conformal_val_coverage.certain_honest_pct}%
                    </span>
                  </div>
                  <div className="flex justify-between py-1 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                    <span style={{ color: "var(--text-secondary)" }}>Certain Theft verdicts</span>
                    <span className="font-mono-code font-semibold" style={{ color: "var(--signal-high)" }}>
                      {data.conformal_val_coverage.certain_theft_pct}%
                    </span>
                  </div>
                  <div className="flex justify-between py-1">
                    <span style={{ color: "var(--text-secondary)" }}>Uncertain (needs audit)</span>
                    <span className="font-mono-code font-semibold" style={{ color: "var(--signal-watch)" }}>
                      {data.conformal_val_coverage.uncertain_pct}%
                    </span>
                  </div>
                </div>
              </div>
            ) : null}
          </div>

          <div className="pt-4 mt-4 border-t flex gap-2" style={{ borderColor: "var(--border-subtle)" }}>
            <Link href="/queue" className="flex-1 text-center py-2 rounded-lg text-xs font-semibold btn-primary">
              Audit queue &amp; ROI
            </Link>
            <Link href="/models" className="flex-1 text-center py-2 rounded-lg text-xs font-semibold btn-secondary">
              39-model SSL lab
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
