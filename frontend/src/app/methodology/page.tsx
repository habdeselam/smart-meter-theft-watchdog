"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Database,
  ExternalLink,
  FileText,
  GitBranch,
  Layers,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  X,
  ZoomIn,
} from "lucide-react";
import { api, type ResearchSummaryPayload } from "@/lib/api";

type MethodTab = "cleaning" | "ssl" | "features" | "theory";

interface LightboxFigure {
  filename: string;
  title: string;
  caption: string;
}

function FigureCard({
  filename,
  title,
  caption,
  onZoom,
}: {
  filename: string;
  title: string;
  caption: string;
  onZoom: (fig: LightboxFigure) => void;
}) {
  return (
    <div className="panel-subtle p-3.5 flex flex-col justify-between gap-2.5">
      <div className="flex items-start justify-between gap-2">
        <div className="text-xs font-semibold leading-snug">{title}</div>
        <button
          type="button"
          onClick={() => onZoom({ filename, title, caption })}
          className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-medium cursor-pointer btn-secondary shrink-0"
          aria-label={`Zoom figure ${title}`}
        >
          <ZoomIn className="w-3 h-3" aria-hidden="true" /> Zoom
        </button>
      </div>
      <button
        type="button"
        onClick={() => onZoom({ filename, title, caption })}
        className="w-full rounded-lg border bg-white p-2 cursor-pointer overflow-hidden text-left hover:opacity-95 transition-opacity"
        style={{ borderColor: "var(--border-subtle)" }}
      >
        <img
          src={api.reportFigureUrl(filename)}
          alt={title}
          className="w-full h-56 object-contain mx-auto"
          loading="lazy"
        />
      </button>
      <p className="text-[11px] leading-relaxed" style={{ color: "var(--text-secondary)" }}>
        {caption}
      </p>
    </div>
  );
}

export default function MethodologyPage() {
  const [data, setData] = useState<ResearchSummaryPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<MethodTab>("cleaning");
  const [featurePrefix, setFeaturePrefix] = useState<string>("all");
  const [featureQuery, setFeatureQuery] = useState("");
  const [lightbox, setLightbox] = useState<LightboxFigure | null>(null);

  const loadData = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .researchSummary()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (!lightbox) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setLightbox(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [lightbox]);

  const filteredCategories = useMemo(() => {
    if (!data) return [];
    const q = featureQuery.trim().toLowerCase();
    return data.feature_taxonomy
      .filter((cat) => featurePrefix === "all" || cat.prefix === featurePrefix)
      .map((cat) => ({
        ...cat,
        features: cat.features.filter(
          (f) => !q || f.name.toLowerCase().includes(q) || f.label.toLowerCase().includes(q)
        ),
      }))
      .filter((cat) => cat.features.length > 0);
  }, [data, featurePrefix, featureQuery]);

  if (error) {
    return (
      <div className="panel p-6 flex items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold">Failed to load methodology data</h1>
          <p className="text-sm mt-1" style={{ color: "var(--text-secondary)" }}>
            {error}
          </p>
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-primary"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      </div>
    );
  }

  if (loading || !data) {
    return (
      <div className="space-y-5">
        <div className="panel p-6 animate-pulse h-32" />
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="panel p-5 animate-pulse h-24" />
          ))}
        </div>
        <div className="panel p-6 animate-pulse h-96" />
      </div>
    );
  }

  const audit = data.dataset_audit;

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="panel p-6 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2 max-w-3xl">
            <div
              className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full text-xs font-semibold border"
              style={{
                backgroundColor: "var(--accent-soft)",
                borderColor: "var(--accent)",
                color: "var(--accent)",
              }}
            >
              <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Semi-Supervised Learning · 10% Labelled / 90% Unlabelled</span>
            </div>
            <h1 className="text-2xl font-bold leading-tight">
              Data Audit, Preprocessing &amp; Semi-Supervised Methodology
            </h1>
            <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
              Complete dataset forensics before and after <code className="font-mono-code">clean()</code>, stratified
              10%/90% semi-supervised data splitting, 63 engineered SSL features (54 behavioral + 9 unlabelled-pool
              peer geometry), algorithm theory, and winner selection criteria.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <a
              href={api.reportPdfUrl(false)}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold btn-secondary"
            >
              <FileText className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Full Report (PDF)</span>
            </a>
            <a
              href={data.repository.github_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold btn-secondary"
            >
              <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
              <span>GitHub Repo</span>
            </a>
            <Link
              href="/models"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold btn-primary"
            >
              <span>Explore 39-Model SSL Lab</span>
              <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>

        {/* Tab Bar */}
        <div
          className="flex flex-wrap gap-1.5 p-1 rounded-xl border w-fit"
          style={{ backgroundColor: "var(--bg-subtle)", borderColor: "var(--border-subtle)" }}
          role="tablist"
          aria-label="Methodology sections"
        >
          {(
            [
              ["cleaning", "1. Dataset & Cleaning (Before/After)", Database],
              ["ssl", "2. Semi-Supervised Setup (10%/90%)", GitBranch],
              ["features", "3. 54 + 9 Engineered Features", Layers],
              ["theory", "4. Algorithm Theory & Selection Criteria", BookOpen],
            ] as const
          ).map(([key, label, Icon]) => {
            const active = tab === key;
            return (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setTab(key)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer transition-colors"
                style={{
                  backgroundColor: active ? "var(--accent)" : "transparent",
                  color: active ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                <Icon className="w-3.5 h-3.5" aria-hidden="true" />
                <span>{label}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* TAB 1: DATASET & CLEANING */}
      {tab === "cleaning" ? (
        <div className="space-y-6">
          <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="panel p-4 border-t-2" style={{ borderTopColor: "var(--accent)" }}>
              <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                SGCC Smart-Meter Panel
              </div>
              <div className="mt-1 text-2xl font-bold font-display tabular-nums">
                {audit.raw_meters.toLocaleString()}
              </div>
              <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
                {audit.active_meters.toLocaleString()} active scorable ({audit.inactive_meters.toLocaleString()} all-zero)
              </div>
            </div>
            <div className="panel p-4 border-t-2" style={{ borderTopColor: "var(--signal-high)" }}>
              <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                Natural Theft Prevalence
              </div>
              <div className="mt-1 text-2xl font-bold font-display tabular-nums">{audit.raw_theft_rate_pct}%</div>
              <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
                {audit.raw_thieves.toLocaleString()} confirmed thieves (severe imbalance)
              </div>
            </div>
            <div className="panel p-4 border-t-2" style={{ borderTopColor: "var(--signal-watch)" }}>
              <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                Extreme Glitch Cap
              </div>
              <div className="mt-1 text-2xl font-bold font-display tabular-nums">
                {audit.raw_max_kwh.toLocaleString()} → {audit.clean_max_kwh.toLocaleString()}
              </div>
              <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
                kWh max via per-customer trimmed 3 std cap
              </div>
            </div>
            <div className="panel p-4 border-t-2" style={{ borderTopColor: "var(--signal-low)" }}>
              <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                Missingness Audited
              </div>
              <div className="mt-1 text-2xl font-bold font-display tabular-nums">{audit.raw_missing_pct}%</div>
              <div className="mt-1 text-xs" style={{ color: "var(--text-secondary)" }}>
                {audit.late_start_missing_pct}% late starts · {audit.post_install_gap_pct}% real gaps
              </div>
            </div>
          </section>

          {/* SHA-256 Integrity Banner */}
          <section className="panel p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <ShieldCheck className="w-5 h-5 shrink-0 mt-0.5" style={{ color: "var(--signal-low)" }} aria-hidden="true" />
              <div className="text-xs space-y-1">
                <div className="font-semibold text-sm">Cryptographic Dataset Integrity Verification</div>
                <p style={{ color: "var(--text-secondary)" }}>
                  Verified original SGCC archive (<code className="font-mono-code">SHA-256: {audit.sha256.slice(0, 24)}...</code>
                  ) across {audit.date_range} ({audit.reindexed_days} calendar days after restoring{" "}
                  <code className="font-mono-code">{audit.missing_calendar_day}</code>). Avoided an alternative Kaggle
                  re-upload where{" "}
                  <strong>{audit.kaggle_misaligned_ids.toLocaleString()} CONS_NO IDs</strong> were misaligned onto wrong
                  rows and labels.
                </p>
              </div>
            </div>
          </section>

          {/* Hero Before vs After Cleaning Comparison */}
          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Before vs. After Deterministic Cleaning (`clean()`)</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Four real problem subscribers (late installation, internal gaps, exact zeros, and 800,003 kWh transmission
                glitch) shown before and after applying strict per-customer cleaning. Click any figure to zoom.
              </p>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FigureCard
                filename="dq_05_before_cleaning.png"
                title="Before Cleaning — Raw SGCC Series"
                caption="Alphabetical string date headers, missing 2016-09-18 calendar gap, leading NaNs before activation, and extreme outlier spikes."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="dq_06_before_after_cleaning.png"
                title="After clean() — Reindexed & Leak-Free"
                caption="Chronological 1,035-day alignment, trimmed 3-std spike cap, interior linear interpolation, edge customer median fill, and untouched zeros."
                onZoom={setLightbox}
              />
            </div>
          </section>

          {/* 5 Cleaning Rules + Spike Ablation */}
          <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="panel p-5 space-y-3">
              <h2 className="text-base font-semibold">5-Step Deterministic `clean()` Contract</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Every rule uses strictly that customer&apos;s own readings (zero cross-customer leakage, exact single-meter vs.
                batch parity).
              </p>
              <div className="space-y-2.5">
                {audit.cleaning_rules.map((r) => (
                  <div key={r.step} className="panel-subtle p-3 text-xs space-y-1">
                    <div className="font-semibold">
                      Rule {r.step}: {r.title}
                    </div>
                    <p style={{ color: "var(--text-secondary)" }}>{r.detail}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="panel p-5 space-y-4">
              <div>
                <h2 className="text-base font-semibold">Spike-Capping Threshold Ablation</h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Standard <code className="font-mono-code">mean + 3 std</code> fails when an 800,003 kWh glitch inflates
                  that customer&apos;s own standard deviation past the spike. Excluding the top 1% before computing mean/std
                  solves it cleanly.
                </p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                    <tr>
                      <th className="py-2 pr-3 font-medium">Per-Customer Cap Rule</th>
                      <th className="py-2 pr-3 font-medium">Capped</th>
                      <th className="py-2 font-medium">Worst Customer (3.55 kWh median)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                    {audit.spike_capping_ablation.map((row) => (
                      <tr
                        key={row.rule}
                        style={{ backgroundColor: row.selected ? "var(--accent-soft)" : undefined }}
                      >
                        <td className="py-2.5 pr-3 font-medium">
                          <div className="flex items-center gap-1.5">
                            {row.selected ? (
                              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" style={{ color: "var(--signal-low)" }} />
                            ) : null}
                            <span>{row.rule}</span>
                          </div>
                        </td>
                        <td className="py-2.5 pr-3 font-mono-code">{row.readings_capped}</td>
                        <td className="py-2.5" style={{ color: "var(--text-secondary)" }}>
                          {row.worst_cap}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <FigureCard
                filename="dq_03_spike_capping.png"
                title="Top 3 Extreme Outliers Before & After Trimmed Cap"
                caption="Capping before interpolation prevents gaps adjacent to transmission glitches from interpolating from inflated spikes."
                onZoom={setLightbox}
              />
            </div>
          </section>

          {/* Additional EDA & Behavioral Figures */}
          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Fleet Rollout, Missingness &amp; Behavioral Profiles</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Thieves exhibit significantly more post-install telemetry gaps ({audit.thief_gap_rate_pct}% vs.{" "}
                {audit.honest_gap_rate_pct}%) and fewer zero-kWh days (12.0% vs. 18.5%). Behavioral EDA ran strictly on
                non-test meters to preserve test integrity.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              <FigureCard
                filename="dq_04_class_balance.png"
                title="SGCC Class Imbalance (8.53% Thieves)"
                caption="3,615 thieves vs 38,757 honest customers. Accuracy is misleading because always-honest scores 91.5% with 0% recall."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="dq_01_first_reading_dates.png"
                title="Rollout Waves by First Reading Date"
                caption="Over 12,000 meters joined in Jan 2016; edge-median imputation prevents late starts from mimicking step-ups."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="dq_02_missing_per_day.png"
                title="Daily Fleet Missingness Spikes"
                caption="Identifies grid-wide telemetry outages (2016-09-18 at 100%, 2014-10-03 at 99.96%, 2014-03-19 at 50.75%)."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="behaviour_01_examples_4_profiles.png"
                title="Four Real SGCC Consumption Profiles"
                caption="Steady household, recovering vacation dip (near 1.0 recovery), sustained bypass (<0.35), and erratic toggling."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="behaviour_03_drops_and_recovery.png"
                title="Drop Duration & Recovery Separation"
                caption="Honest vacation dips stay brief (median 4 days) and rebound, while sustained bypasses stay collapsed."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="behaviour_04_seasonality_and_trend.png"
                title="Seasonality & Half-Series Regime Shifts"
                caption="Captures summer AC tampering and structural shifts between first and second half of consumption history."
                onZoom={setLightbox}
              />
            </div>

            {/* Mann-Whitney Statistical Separation Table */}
            <div className="pt-2">
              <h3 className="text-sm font-semibold mb-2">
                Non-Parametric Behavioral Separation (33,897 Non-Test Meters)
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                    <tr>
                      <th className="py-2 pr-3 font-medium">Behavioral Indicator</th>
                      <th className="py-2 pr-3 font-medium">Honest Median [IQR]</th>
                      <th className="py-2 pr-3 font-medium">Thief Median [IQR]</th>
                      <th className="py-2 font-medium text-right">Mann-Whitney p</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                    {audit.behavioral_stats.map((row) => (
                      <tr key={row.indicator} className="table-row-hover">
                        <td className="py-2 pr-3 font-medium">{row.indicator}</td>
                        <td className="py-2 pr-3 font-mono-code">{row.honest}</td>
                        <td className="py-2 pr-3 font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                          {row.thief}
                        </td>
                        <td className="py-2 text-right font-mono-code">{row.p_value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>
        </div>
      ) : null}

      {/* TAB 2: SEMI-SUPERVISED SETUP */}
      {tab === "ssl" ? (
        <div className="space-y-6">
          <section className="panel p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold">4-Way Stratified Semi-Supervised Split Architecture</h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Mirrors real utility operations where only 10% of subscribers have verified field inspection labels and
                  90% stream consumption unlabelled (<code className="font-mono-code">FLAG = -1</code>).
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  setLightbox({
                    filename: "data_split_architecture.png",
                    title: "Stratified Semi-Supervised Split Architecture (seed=42)",
                    caption:
                      "Partitions 42,372 meters preserving ~8.53% theft prevalence, then excludes 2,759 all-zero meters via is_active().",
                  })
                }
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary shrink-0"
              >
                <ZoomIn className="w-3.5 h-3.5" aria-hidden="true" /> Zoom diagram
              </button>
            </div>

            <button
              type="button"
              onClick={() =>
                setLightbox({
                  filename: "data_split_architecture.png",
                  title: "Stratified Semi-Supervised Split Architecture (seed=42)",
                  caption:
                    "Partitions 42,372 meters preserving ~8.53% theft prevalence, then excludes 2,759 all-zero meters via is_active().",
                })
              }
              className="w-full rounded-xl border bg-white p-3 cursor-pointer hover:opacity-95 transition-opacity"
              style={{ borderColor: "var(--border-subtle)" }}
            >
              <img
                src={api.reportFigureUrl("data_split_architecture.png")}
                alt="Stratified Semi-Supervised Data Splitting Architecture"
                className="w-full max-h-[420px] object-contain mx-auto"
              />
            </button>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                  <tr>
                    <th className="py-2 pr-3 font-medium">Split Partition</th>
                    <th className="py-2 pr-3 font-medium">Share</th>
                    <th className="py-2 pr-3 font-medium">Total</th>
                    <th className="py-2 pr-3 font-medium">All-Zero</th>
                    <th className="py-2 pr-3 font-medium">Active Scorable</th>
                    <th className="py-2 pr-3 font-medium">Active Thieves</th>
                    <th className="py-2 font-medium">Operational Role</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {data.split_partitions.map((sp) => (
                    <tr key={sp.split} className="table-row-hover">
                      <td className="py-2.5 pr-3 font-mono-code font-semibold">{sp.split}</td>
                      <td className="py-2.5 pr-3">{sp.train_share_label}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{sp.total.toLocaleString()}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{sp.inactive.toLocaleString()}</td>
                      <td className="py-2.5 pr-3 font-semibold tabular-nums" style={{ color: "var(--accent)" }}>
                        {sp.active.toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-3 font-mono-code">
                        {sp.labels_visible
                          ? `${sp.active_thieves.toLocaleString()} (${sp.active_theft_pct}%)`
                          : `Hidden -1 (${sp.active_thieves.toLocaleString()} true)`}
                      </td>
                      <td className="py-2.5" style={{ color: "var(--text-secondary)" }}>
                        {sp.role}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Five SSL Mechanisms */}
          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Four Semi-Supervised &amp; Unlabelled-Pool Mechanisms Evaluated</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                How our pipeline tests and utilizes the 24,988 unlabelled meters across classical SSL, conformal
                pseudo-label filtering, unlabelled peer geometry, and zero-label anomaly detection.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {data.ssl_mechanisms.map((m) => (
                <div key={m.name} className="panel-subtle p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-sm font-semibold leading-snug">{m.name}</div>
                    <span
                      className="px-2 py-0.5 rounded-full text-[10px] font-semibold shrink-0"
                      style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                    >
                      {m.status}
                    </span>
                  </div>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    {m.summary}
                  </p>
                  <div className="pt-2 border-t text-xs font-medium" style={{ borderColor: "var(--border-subtle)" }}>
                    Key finding: <span style={{ color: "var(--text-secondary)", fontWeight: 400 }}>{m.finding}</span>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Empirical SSL Diagnostic Plots */}
          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Empirical Semi-Supervised &amp; Feature-Representation Diagnostics</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Direct diagnostics showing why naive bidirectional pseudo-labelling fails under 13D class overlap while
                honest-only self-training, conformal SSL filtering, and 9D unlabelled representations succeed.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <FigureCard
                filename="st_01_pseudo_labels_per_round.png"
                title="Self-Training Confirmation Bias Audit"
                caption="Auditing hidden unlabelled ground truth showed 67-75% false pseudo-thieves; by Round 9, 89% of added pseudo-thieves were honest."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="ls_01_grid_heatmap.png"
                title="Label Spreading Graph Sweep (k x alpha)"
                caption="Affinity diffusion across 27,704 graph nodes peaked at k=100, alpha=0.5 (0.2338 PR-AUC)."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="ls_02_transduction_analysis.png"
                title="Laplacian Prior Dilution in Sparse 13D Graph"
                caption="Only 0.90% of graph nodes start with label 1, pulling transduced probabilities toward the 91% honest prior."
                onZoom={setLightbox}
              />
              <FigureCard
                filename="diag_02_shap_global.png"
                title="Global SHAP Attribution Across 63 SSL Features"
                caption="TreeSHAP importance balances per-customer consumption ratios, seasonal collapses, and unlabelled peer-geometry features."
                onZoom={setLightbox}
              />
            </div>
          </section>
        </div>
      ) : null}

      {/* TAB 3: 54 + 9 ENGINEERED FEATURES */}
      {tab === "features" ? (
        <div className="space-y-6">
          <section className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
            {[
              ["1. Phase-Unaligned Tampering", "Tampering starts on arbitrary dates; per-customer summary descriptors detect drops regardless of calendar index."],
              ["2. 250-Thief Label Budget", "Compressing 1,035 correlated columns into 54 descriptors prevents memorizing specific dates under 10% labels."],
              ["3. Variable History Parity", "Late-installed meters (Jan 2016) or 6-month uploads produce identical feature definitions for single rows and batches."],
              ["4. Actionable Field Explanations", "Technicians verify a 64-day drop with 0.24 recovery index and 18% missing telemetry — never a single raw day weight."],
            ].map(([title, desc]) => (
              <div key={title} className="panel p-4 space-y-1.5">
                <div className="text-xs font-semibold" style={{ color: "var(--accent)" }}>
                  {title}
                </div>
                <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                  {desc}
                </p>
              </div>
            ))}
          </section>

          <section className="panel p-5 space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold">Complete 63-Feature SSL Catalog (54 Behavioral + 9 Unlabelled)</h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  5 per-customer behavioral families plus 9 live unlabelled-pool peer-geometry features.
                </p>
              </div>

              <div className="relative w-full lg:w-72">
                <Search
                  className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2"
                  style={{ color: "var(--text-muted)" }}
                  aria-hidden="true"
                />
                <input
                  type="text"
                  value={featureQuery}
                  onChange={(e) => setFeatureQuery(e.target.value)}
                  placeholder="Filter feature name or meaning..."
                  className="w-full pl-8 pr-3 py-1.5 rounded-lg border text-xs"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-strong)",
                    color: "var(--text-primary)",
                  }}
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => setFeaturePrefix("all")}
                className="px-3 py-1 rounded-full text-xs font-semibold border cursor-pointer"
                style={{
                  backgroundColor: featurePrefix === "all" ? "var(--accent)" : "var(--bg-surface)",
                  borderColor: featurePrefix === "all" ? "var(--accent)" : "var(--border-strong)",
                  color: featurePrefix === "all" ? "#ffffff" : "var(--text-secondary)",
                }}
              >
                All Families (63)
              </button>
              {data.feature_taxonomy.map((cat) => (
                <button
                  key={cat.prefix}
                  type="button"
                  onClick={() => setFeaturePrefix(cat.prefix)}
                  className="px-3 py-1 rounded-full text-xs font-semibold border cursor-pointer font-mono-code"
                  style={{
                    backgroundColor: featurePrefix === cat.prefix ? "var(--accent)" : "var(--bg-surface)",
                    borderColor: featurePrefix === cat.prefix ? "var(--accent)" : "var(--border-strong)",
                    color: featurePrefix === cat.prefix ? "#ffffff" : "var(--text-secondary)",
                  }}
                >
                  {cat.prefix}* ({cat.count})
                </button>
              ))}
            </div>

            <div className="space-y-4">
              {filteredCategories.map((cat) => (
                <div key={cat.prefix} className="panel-subtle p-4 space-y-3">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <div className="text-sm font-semibold">
                        {cat.category} ({cat.count} features)
                      </div>
                      <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                        {cat.question}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 text-[11px] font-mono-code shrink-0">
                      <span
                        className="px-2 py-0.5 rounded font-semibold"
                        style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                      >
                        {cat.version}
                      </span>
                      <span style={{ color: "var(--text-muted)" }}>{cat.module}</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                    {cat.features.map((f) => (
                      <div
                        key={f.name}
                        className="p-2.5 rounded-lg border text-xs"
                        style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
                      >
                        <div className="font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                          {f.name}
                        </div>
                        <div className="mt-0.5" style={{ color: "var(--text-secondary)" }}>
                          {f.label}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : null}

      {/* TAB 4: ALGORITHM THEORY & SELECTION CRITERIA */}
      {tab === "theory" ? (
        <div className="space-y-6">
          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Winner Selection Criteria &amp; Anti-Leakage Protocol</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Pre-registered rules governing how `v3_stacking_63feat` was selected and why v4 challengers were held at
                the promotion gate.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {data.selection_criteria.map((item) => (
                <div key={item.criterion} className="panel-subtle p-4 space-y-1">
                  <div className="text-sm font-semibold">{item.criterion}</div>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    {item.detail}
                  </p>
                </div>
              ))}
            </div>
          </section>

          <section className="panel p-5 space-y-4">
            <div>
              <h2 className="text-base font-semibold">Theory Behind Algorithms &amp; Safeguards</h2>
              <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Core mathematical formulations across Semi-Supervised Learning, Unsupervised Cold-Start, Ensembles,
                MiniROCKET, Conformal Guarantees, Explainability, and Monitoring.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {data.algorithm_theory.map((alg) => (
                <div key={alg.name} className="panel-subtle p-4 space-y-2">
                  <div className="text-sm font-semibold">{alg.name}</div>
                  <div
                    className="px-2.5 py-1.5 rounded border font-mono-code text-[11px] overflow-x-auto"
                    style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
                  >
                    {alg.equation}
                  </div>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--text-secondary)" }}>
                    {alg.role}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </div>
      ) : null}

      {/* Zoom Lightbox Modal */}
      {lightbox ? (
        <div
          className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-xs flex items-center justify-center p-4"
          onClick={() => setLightbox(null)}
          role="dialog"
          aria-modal="true"
          aria-label={lightbox.title}
        >
          <div
            className="panel max-w-5xl w-full p-5 space-y-3"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-base font-semibold">{lightbox.title}</h3>
                <p className="text-xs mt-0.5" style={{ color: "var(--text-secondary)" }}>
                  {lightbox.caption}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setLightbox(null)}
                className="p-1.5 rounded-lg border cursor-pointer btn-secondary shrink-0"
                aria-label="Close figure zoom"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="rounded-lg border bg-white p-3" style={{ borderColor: "var(--border-subtle)" }}>
              <img
                src={api.reportFigureUrl(lightbox.filename)}
                alt={lightbox.title}
                className="w-full max-h-[75vh] object-contain mx-auto"
              />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
