"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Box, CheckCircle2, Search, ShieldCheck, TrendingUp, Zap } from "lucide-react";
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
import { api, type OverviewPayload } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";

export default function OverviewPage() {
  const router = useRouter();
  const [data, setData] = useState<OverviewPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [quickId, setQuickId] = useState("");

  useEffect(() => {
    api.overview().then(setData).catch((err) => setError(err.message));
  }, []);

  const handleQuickInspect = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = quickId.trim();
    if (cleaned) {
      router.push(`/inspector?id=${encodeURIComponent(cleaned)}`);
    } else {
      router.push("/inspector");
    }
  };

  if (error) {
    return (
      <div className="panel p-6">
        <h1 className="text-xl font-semibold mb-2">Backend connection unavailable</h1>
        <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
          Start the FastAPI backend on port 8000 (`uvicorn backend.main:app --port 8000`) and reload. Details: {error}
        </p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-4">
        <div className="panel p-8 animate-pulse h-40" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="panel p-6 animate-pulse h-28" />
          ))}
        </div>
      </div>
    );
  }

  const v1t = data.version_progression.v1.test;
  const v2t = data.version_progression.v2.test;
  const v3t = data.version_progression.v3.test;

  const progressionData = [
    {
      stage: "v1 k-NN (13 feat)",
      pr_auc: Number(v1t?.pr_auc ?? 0.2267),
      roc_auc: Number(v1t?.roc_auc ?? 0.6958),
      top100: Number(v1t?.top100_hits ?? 0.5) * 100,
    },
    {
      stage: "v2 LightGBM (36 feat)",
      pr_auc: Number(v2t?.pr_auc ?? 0.3109),
      roc_auc: Number(v2t?.roc_auc ?? 0.7614),
      top100: Number(v2t?.top100_hits ?? 0.69) * 100,
    },
    {
      stage: "v3 Stacking (54 feat)",
      pr_auc: Number(v3t?.pr_auc ?? 0.3254),
      roc_auc: Number(v3t?.roc_auc ?? 0.7693),
      top100: Number(v3t?.top100_hits ?? 0.68) * 100,
    },
  ];

  // Pivot early detection horizons by days
  const horizonDays = Array.from(new Set(data.early_detection_horizons.map((h) => h.horizon_days))).sort(
    (a, b) => a - b
  );
  const horizonRows = horizonDays.map((d) => {
    const lgb = data.early_detection_horizons.find((r) => r.horizon_days === d && r.model.includes("LightGBM"));
    const cb = data.early_detection_horizons.find((r) => r.horizon_days === d && r.model.includes("CatBoost"));
    return {
      label: `${Math.round(d / 30.4)}m (${d}d)`,
      LightGBM_Top100: lgb ? Math.round(lgb.val_top100_hits * 100) : null,
      CatBoost_Top100: cb ? Math.round(cb.val_top100_hits * 100) : null,
    };
  });

  // Pivot Active Learning curve by round
  const alRounds = Array.from(new Set(data.active_learning_curve.map((r) => r.round))).sort((a, b) => a - b);
  const alRows = alRounds.map((rnd) => {
    const unc = data.active_learning_curve.find((r) => r.round === rnd && r.strategy === "uncertainty");
    const hr = data.active_learning_curve.find((r) => r.round === rnd && r.strategy === "high_risk");
    const rand = data.active_learning_curve.find((r) => r.round === rnd && r.strategy === "random");
    return {
      audits: `${rnd * 25} audits`,
      Uncertainty: unc?.cumulative_audit_thieves ?? 0,
      HighRisk: hr?.cumulative_audit_thieves ?? 0,
      Random: rand?.cumulative_audit_thieves ?? 0,
    };
  });

  const testPrAuc = Number(v3t?.pr_auc ?? 0.3254);
  const testTop100 = Number(v3t?.top100_hits ?? 0.68);
  const testRoc = Number(v3t?.roc_auc ?? 0.7693);
  const vacFa = Number(v3t?.vac_fa_high_pct ?? 3.01);

  return (
    <div className="space-y-6">
      {/* Hero section */}
      <section className="panel p-6 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex items-center gap-2 text-xs font-medium" style={{ color: "var(--accent)" }}>
              <Zap className="w-4 h-4" />
              <span>Classical ML v{data.model_meta.version} · {data.model_meta.model_name}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold leading-tight">
              Catch electricity bypasses without flagging vacationing households
            </h1>
            <p className="text-sm leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              Random door-to-door field checks recover under 9% thieves. Watchdog combines{" "}
              <strong className="font-semibold" style={{ color: "var(--text-primary)" }}>
                54 behavioral smart-meter features
              </strong>{" "}
              with a 5-model calibrated stack (LightGBM, CatBoost, XGBoost, HistGBM, LogReg), Mondrian conformal
              confidence guarantees, and Sonelgaz DZD revenue recovery.
            </p>
          </div>

          <form onSubmit={handleQuickInspect} className="w-full lg:w-96 space-y-2">
            <label className="block text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
              Quick meter lookup
            </label>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search
                  className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2"
                  style={{ color: "var(--text-muted)" }}
                />
                <input
                  type="text"
                  value={quickId}
                  onChange={(e) => setQuickId(e.target.value)}
                  placeholder="CONS_NO (optional)"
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
                className="px-4 py-2 rounded-lg text-sm font-semibold text-white cursor-pointer shrink-0"
                style={{ backgroundColor: "var(--accent)" }}
              >
                Inspect
              </button>
            </div>
          </form>
        </div>

      {/* Showcase quick links + 3D Feeder Portal */}
        <div className="mt-6 pt-5 border-t space-y-4" style={{ borderColor: "var(--border-subtle)" }}>
          <Link
            href="/grid-3d"
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4 rounded-xl border transition-colors"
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
                <Box className="w-5 h-5" />
              </div>
              <div>
                <div className="text-sm font-semibold flex items-center gap-2">
                  <span>Explore the Interactive 3D Urban Feeder Digital Twin</span>
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-mono-code font-bold text-white" style={{ backgroundColor: "var(--accent)" }}>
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
                href={`/inspector?id=${encodeURIComponent(m.cons_no)}`}
                className="panel-subtle p-3.5 hover:border-blue-500 transition-colors flex flex-col justify-between gap-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold">{m.label}</span>
                  <RiskBadge tier={m.risk_tier} />
                </div>
                <p className="text-xs leading-snug" style={{ color: "var(--text-secondary)" }}>
                  {m.description}
                </p>
                <div className="flex items-center justify-between pt-1 text-xs">
                  <span className="font-mono-code" style={{ color: "var(--text-muted)" }}>
                    {m.cons_no.slice(0, 12)}...
                  </span>
                  <span className="font-semibold tabular-nums" style={{ color: "var(--accent)" }}>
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
          <div className="mt-1 text-xs font-medium" style={{ color: "var(--signal-low)" }}>
            +0.0987 over v1 baseline (0.2267)
          </div>
        </div>
        <div className="panel p-5 border-t-2" style={{ borderTopColor: "var(--signal-low)" }}>
          <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
            Untouched test Top-100 hits
          </div>
          <div className="mt-1.5 text-3xl font-bold font-display tabular-nums">{(testTop100 * 100).toFixed(1)}%</div>
          <div className="mt-1 text-xs font-medium" style={{ color: "var(--signal-low)" }}>
            {(testTop100 / 0.0901).toFixed(2)}x random door-to-door lift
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
              <h2 className="text-base font-semibold">v1 to v3 untouched test progression</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                PR-AUC &amp; ROC-AUC across frozen test holdout (7,914 meters)
              </p>
            </div>
            <TrendingUp className="w-4 h-4" style={{ color: "var(--accent)" }} />
          </div>
          <div className="w-full h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={progressionData} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="stage" tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} domain={[0, 0.9]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--bg-surface)",
                    border: "1px solid var(--border-strong)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="pr_auc" name="Test PR-AUC" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="roc_auc" name="Test ROC-AUC" fill="#059669" radius={[4, 4, 0, 0]} />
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
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                <YAxis
                  tick={{ fontSize: 11, fill: "var(--text-secondary)" }}
                  tickLine={false}
                  unit="%"
                  domain={[30, 70]}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--bg-surface)",
                    border: "1px solid var(--border-strong)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line
                  type="monotone"
                  dataKey="LightGBM_Top100"
                  name="LightGBM (v3)"
                  stroke="#1d4ed8"
                  strokeWidth={2.3}
                  dot={{ r: 4 }}
                />
                <Line
                  type="monotone"
                  dataKey="CatBoost_Top100"
                  name="CatBoost (v3)"
                  stroke="#d97706"
                  strokeWidth={2.3}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Active Learning & Conformal */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="panel p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-base font-semibold">Active learning yield (6 rounds x 25 field audits)</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Cumulative thieves uncovered across 150 inspections from the 24,988 unlabelled pool
              </p>
            </div>
            <Link
              href="/active-learning"
              className="text-xs font-semibold flex items-center gap-1"
              style={{ color: "var(--accent)" }}
            >
              Open lab <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="w-full h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={alRows} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="audits" tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--bg-surface)",
                    border: "1px solid var(--border-strong)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="HighRisk" name="High-Risk Querying" stroke="#dc2626" strokeWidth={2.3} />
                <Line type="monotone" dataKey="Uncertainty" name="Uncertainty Sampling" stroke="#1d4ed8" strokeWidth={2.3} />
                <Line
                  type="monotone"
                  dataKey="Random"
                  name="Random Audits"
                  stroke="#64748b"
                  strokeWidth={1.8}
                  strokeDasharray="4 3"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <ShieldCheck className="w-4 h-4" style={{ color: "var(--signal-low)" }} />
              <h2 className="text-base font-semibold">Mondrian conformal guarantee</h2>
            </div>
            <p className="text-xs mb-4" style={{ color: "var(--text-secondary)" }}>
              Finite-sample class-conditional error control calibrated on {data.dataset_summary.val_active.toLocaleString()}{" "}
              validation meters at 90% target coverage.
            </p>
            {data.conformal_val_coverage ? (
              <div className="space-y-2.5 text-sm">
                <div className="flex justify-between py-1.5 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                  <span style={{ color: "var(--text-secondary)" }}>Honest empirical coverage</span>
                  <span className="font-mono-code font-semibold">
                    {(data.conformal_val_coverage.honest_coverage * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="flex justify-between py-1.5 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                  <span style={{ color: "var(--text-secondary)" }}>Theft empirical coverage</span>
                  <span className="font-mono-code font-semibold">
                    {(data.conformal_val_coverage.theft_coverage * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="flex justify-between py-1.5 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                  <span style={{ color: "var(--text-secondary)" }}>Certain Honest verdicts</span>
                  <span className="font-mono-code font-semibold" style={{ color: "var(--signal-low)" }}>
                    {data.conformal_val_coverage.certain_honest_pct}%
                  </span>
                </div>
                <div className="flex justify-between py-1.5 border-b" style={{ borderColor: "var(--border-subtle)" }}>
                  <span style={{ color: "var(--text-secondary)" }}>Certain Theft verdicts</span>
                  <span className="font-mono-code font-semibold" style={{ color: "var(--signal-high)" }}>
                    {data.conformal_val_coverage.certain_theft_pct}%
                  </span>
                </div>
                <div className="flex justify-between py-1.5">
                  <span style={{ color: "var(--text-secondary)" }}>Uncertain (needs audit)</span>
                  <span className="font-mono-code font-semibold" style={{ color: "var(--signal-watch)" }}>
                    {data.conformal_val_coverage.uncertain_pct}%
                  </span>
                </div>
              </div>
            ) : null}
          </div>

          <div className="pt-4 mt-4 border-t flex gap-2" style={{ borderColor: "var(--border-subtle)" }}>
            <Link
              href="/queue"
              className="flex-1 text-center py-2 rounded-lg text-xs font-semibold text-white"
              style={{ backgroundColor: "var(--accent)" }}
            >
              Audit queue &amp; ROI
            </Link>
            <Link
              href="/models"
              className="flex-1 text-center py-2 rounded-lg text-xs font-semibold border"
              style={{ borderColor: "var(--border-strong)" }}
            >
              12-model lab
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
