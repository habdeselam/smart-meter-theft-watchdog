"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  Banknote,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  FileDown,
  Layers,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Upload,
  X,
} from "lucide-react";
import { api, type CaseStatus, type MeterForensicsPayload, type SearchMeterItem } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { ConsumptionChart } from "@/components/ConsumptionChart";
import { ShapChart } from "@/components/ShapChart";
import { MonthlyYoYChart } from "@/components/MonthlyYoYChart";

const SmartMeterHardware3D = dynamic(
  () => import("@/components/SmartMeterHardware3D").then((mod) => mod.SmartMeterHardware3D),
  {
    ssr: false,
    loading: () => <div className="panel h-[420px] animate-pulse p-5" />,
  }
);

const SIM_PRESETS = {
  "Sustained bypass": { baseline_kwh: 24, summer_boost: 1.4, drop_days: 220, recovery_ratio: 0.15, noise_pct: 0.48 },
  "Vacationing household": { baseline_kwh: 7.5, summer_boost: 1.15, drop_days: 14, recovery_ratio: 1.0, noise_pct: 0.18 },
  "Erratic tamperer": { baseline_kwh: 22, summer_boost: 1.7, drop_days: 90, recovery_ratio: 1.7, noise_pct: 0.55 },
  "Steady honest": { baseline_kwh: 6.5, summer_boost: 1.15, drop_days: 0, recovery_ratio: 1.0, noise_pct: 0.15 },
};

function InspectorContent() {
  const searchParams = useSearchParams();
  const initialId = searchParams.get("id") || "";

  const [mode, setMode] = useState<"dataset" | "simulate" | "upload">("dataset");
  const [query, setQuery] = useState(initialId);
  const [suggestions, setSuggestions] = useState<SearchMeterItem[]>([]);
  const [selectedId, setSelectedId] = useState(initialId);

  const [tariff, setTariff] = useState(5.35);
  const [alpha, setAlpha] = useState(0.10);

  // Simulator controls
  const [simCfg, setSimCfg] = useState(SIM_PRESETS["Sustained bypass"]);

  // Upload control
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  const [data, setData] = useState<MeterForensicsPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [caseStatus, setCaseStatus] = useState<CaseStatus>("queued");
  const [caseNotes, setCaseNotes] = useState("");
  const [savingCase, setSavingCase] = useState(false);
  const [caseSavedMsg, setCaseSavedMsg] = useState<string | null>(null);

  const [twinOverlay, setTwinOverlay] = useState<{
    cons_no: string;
    daily: Array<{ date: string; rolling_30d: number }>;
  } | null>(null);
  const [loadingTwinId, setLoadingTwinId] = useState<string | null>(null);

  // Load showcase default if no ID in URL
  useEffect(() => {
    if (!initialId) {
      api
        .overview()
        .then((ov) => {
          if (ov.showcase_meters.length > 0 && !selectedId) {
            const firstId = ov.showcase_meters[0].cons_no;
            setSelectedId(firstId);
            setQuery(firstId);
          }
        })
        .catch(() => {});
    }
  }, [initialId, selectedId]);

  // Autocomplete meter search
  useEffect(() => {
    const timer = setTimeout(() => {
      api
        .searchMeters(query, 10, "all")
        .then((res) => setSuggestions(res.items))
        .catch(() => {});
    }, 180);
    return () => clearTimeout(timer);
  }, [query]);

  const loadDatasetForensics = useCallback(
    async (id: string) => {
      if (!id.trim()) return;
      setLoading(true);
      setError(null);
      setTwinOverlay(null);
      try {
        const res = await api.forensics(id.trim(), tariff, alpha);
        setData(res);
        setCaseStatus(res.case_record?.status || "queued");
        setCaseNotes(res.case_record?.notes || "");
        setCaseSavedMsg(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setLoading(false);
      }
    },
    [tariff, alpha]
  );

  const loadSimulated = useCallback(async () => {
    setLoading(true);
    setError(null);
    setTwinOverlay(null);
    try {
      const res = await api.simulate({
        ...simCfg,
        tariff_dzd: tariff,
        alpha,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, [simCfg, tariff, alpha]);

  const loadUploaded = useCallback(
    async (file: File) => {
      setLoading(true);
      setError(null);
      setTwinOverlay(null);
      try {
        const res = await api.uploadMeterForensics(file, undefined, tariff, alpha);
        setData(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setLoading(false);
      }
    },
    [tariff, alpha]
  );

  const saveCaseRecord = async () => {
    if (!data || mode !== "dataset") return;
    setSavingCase(true);
    setCaseSavedMsg(null);
    try {
      const saved = await api.upsertCase(data.cons_no, caseStatus, caseNotes);
      setCaseStatus(saved.status);
      setCaseNotes(saved.notes);
      setCaseSavedMsg(`Saved (${saved.status.replace("_", " ")})`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSavingCase(false);
    }
  };

  const toggleTwinOverlay = async (twinConsNo: string) => {
    if (twinOverlay?.cons_no === twinConsNo) {
      setTwinOverlay(null);
      return;
    }
    setLoadingTwinId(twinConsNo);
    try {
      const series = await api.meterSeries(twinConsNo);
      setTwinOverlay({ cons_no: twinConsNo, daily: series.daily });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoadingTwinId(null);
    }
  };

  useEffect(() => {
    if (mode === "dataset" && selectedId) {
      loadDatasetForensics(selectedId);
    } else if (mode === "simulate") {
      loadSimulated();
    } else if (mode === "upload" && uploadFile) {
      loadUploaded(uploadFile);
    }
  }, [mode, selectedId, loadDatasetForensics, loadSimulated, uploadFile, loadUploaded]);

  const selectMeter = (id: string) => {
    setMode("dataset");
    setSelectedId(id);
    setQuery(id);
  };

  return (
    <div className="space-y-6">
      {/* Header & Mode Switcher */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Meter Forensic Inspector</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Full classical-ML diagnosis: tamper date, DZD loss, TreeSHAP, counterfactuals, conformal certainty &amp; twins.
          </p>
        </div>

        <div className="flex items-center gap-1.5 p-1 rounded-lg border" style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}>
          {(
            [
              ["dataset", "Dataset search"],
              ["simulate", "Live simulator"],
              ["upload", "Upload CSV"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setMode(key)}
              className="px-3 py-1.5 rounded-md text-xs font-semibold cursor-pointer transition-colors"
              style={{
                backgroundColor: mode === key ? "var(--accent)" : "transparent",
                color: mode === key ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Mode Controls */}
      <section className="panel p-4 space-y-3">
        {mode === "dataset" ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 items-end">
            <div className="lg:col-span-2 space-y-2">
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2" style={{ color: "var(--text-muted)" }} />
                  <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search 32-char CONS_NO..."
                    className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border font-mono-code"
                    style={{
                      backgroundColor: "var(--bg-canvas)",
                      borderColor: "var(--border-strong)",
                      color: "var(--text-primary)",
                    }}
                  />
                </div>
                <button
                  onClick={() => selectMeter(query)}
                  className="px-4 py-2 rounded-lg text-sm font-semibold text-white cursor-pointer"
                  style={{ backgroundColor: "var(--accent)" }}
                >
                  Audit
                </button>
              </div>
              {suggestions.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {suggestions.slice(0, 6).map((s) => (
                    <button
                      key={s.cons_no}
                      onClick={() => selectMeter(s.cons_no)}
                      className="px-2.5 py-1 rounded-md border text-[11px] font-mono-code cursor-pointer hover:border-blue-500"
                      style={{
                        backgroundColor: s.cons_no === selectedId ? "var(--accent-soft)" : "var(--bg-canvas)",
                        borderColor: s.cons_no === selectedId ? "var(--accent)" : "var(--border-subtle)",
                      }}
                    >
                      {s.cons_no.slice(0, 10)}.. ({s.probability !== null ? `${(s.probability * 100).toFixed(0)}%` : "0 kWh"})
                    </button>
                  ))}
                </div>
              ) : null}
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="block mb-1" style={{ color: "var(--text-secondary)" }}>
                  Tariff (DZD / kWh)
                </label>
                <input
                  type="number"
                  step={0.1}
                  min={1}
                  max={50}
                  value={tariff}
                  onChange={(e) => setTariff(Number(e.target.value) || 5.35)}
                  className="w-full px-2.5 py-1.5 rounded-md border font-mono-code"
                  style={{ backgroundColor: "var(--bg-canvas)", borderColor: "var(--border-strong)" }}
                />
              </div>
              <div>
                <label className="block mb-1" style={{ color: "var(--text-secondary)" }}>
                  Conformal confidence
                </label>
                <select
                  value={alpha}
                  onChange={(e) => setAlpha(Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded-md border font-mono-code"
                  style={{ backgroundColor: "var(--bg-canvas)", borderColor: "var(--border-strong)" }}
                >
                  <option value={0.10}>90% (alpha=0.10)</option>
                  <option value={0.05}>95% (alpha=0.05)</option>
                  <option value={0.15}>85% (alpha=0.15)</option>
                </select>
              </div>
            </div>
          </div>
        ) : mode === "simulate" ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium flex items-center gap-1" style={{ color: "var(--text-secondary)" }}>
                <SlidersHorizontal className="w-3.5 h-3.5" /> Presets:
              </span>
              {Object.entries(SIM_PRESETS).map(([name, cfg]) => (
                <button
                  key={name}
                  onClick={() => setSimCfg(cfg)}
                  className="px-3 py-1 rounded-full text-xs font-medium border cursor-pointer"
                  style={{ borderColor: "var(--border-strong)", backgroundColor: "var(--bg-canvas)" }}
                >
                  {name}
                </button>
              ))}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 text-xs">
              <div>
                <div className="flex justify-between mb-1">
                  <span>Baseline kWh/day</span>
                  <span className="font-mono-code font-semibold">{simCfg.baseline_kwh}</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={35}
                  step={0.5}
                  value={simCfg.baseline_kwh}
                  onChange={(e) => setSimCfg({ ...simCfg, baseline_kwh: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span>Summer factor</span>
                  <span className="font-mono-code font-semibold">{simCfg.summer_boost.toFixed(2)}x</span>
                </div>
                <input
                  type="range"
                  min={0.8}
                  max={2.2}
                  step={0.05}
                  value={simCfg.summer_boost}
                  onChange={(e) => setSimCfg({ ...simCfg, summer_boost: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span>Drop duration</span>
                  <span className="font-mono-code font-semibold">{simCfg.drop_days}d</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={360}
                  step={5}
                  value={simCfg.drop_days}
                  onChange={(e) => setSimCfg({ ...simCfg, drop_days: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span>Post-drop recovery</span>
                  <span className="font-mono-code font-semibold">{Math.round(simCfg.recovery_ratio * 100)}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={2.0}
                  step={0.05}
                  value={simCfg.recovery_ratio}
                  onChange={(e) => setSimCfg({ ...simCfg, recovery_ratio: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span>Volatility</span>
                  <span className="font-mono-code font-semibold">{Math.round(simCfg.noise_pct * 100)}%</span>
                </div>
                <input
                  type="range"
                  min={0.05}
                  max={0.7}
                  step={0.05}
                  value={simCfg.noise_pct}
                  onChange={(e) => setSimCfg({ ...simCfg, noise_pct: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
            </div>
          </div>
        ) : (
          <div className="flex items-center justify-between gap-4">
            <label
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border text-sm font-medium cursor-pointer"
              style={{ borderColor: "var(--border-strong)", backgroundColor: "var(--bg-canvas)" }}
            >
              <Upload className="w-4 h-4" />
              <span>{uploadFile ? uploadFile.name : "Choose wide-format CSV (`CONS_NO`, `2014/1/1`, ...)"}</span>
              <input
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) setUploadFile(file);
                }}
              />
            </label>
            <span className="text-xs" style={{ color: "var(--text-secondary)" }}>
              Scores the first meter row end-to-end without storing data.
            </span>
          </div>
        )}
      </section>

      {error ? (
        <div className="panel p-4 text-sm" style={{ color: "var(--signal-high)" }}>
          {error}
        </div>
      ) : null}

      {loading && !data ? <div className="panel p-8 animate-pulse h-64" /> : null}

      {data ? (
        <div className="space-y-5">
          {/* Hero Risk Strip + SQLite Workflow + 3D IEC Meter Hardware Twin */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
            <div className="xl:col-span-7 space-y-5">
              <section className="panel p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="font-mono-code text-base font-semibold">{data.cons_no}</span>
                    <RiskBadge tier={data.risk_tier} />
                    {data.conformal ? <RiskBadge tier={data.conformal.verdict} /> : null}
                    {data.dataset_flag !== null ? (
                      <span
                        className="px-2 py-0.5 rounded text-xs font-mono-code border"
                        style={{ borderColor: "var(--border-strong)", color: "var(--text-secondary)" }}
                      >
                        Ref FLAG={data.dataset_flag} ({data.split})
                      </span>
                    ) : null}
                  </div>
                  <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                    {data.period} · {data.quality.days} days · Measured coverage{" "}
                    {(data.quality.coverage * 100).toFixed(1)}%
                    {data.archetype ? ` · Archetype: ${data.archetype.archetype_name}` : ""}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-4">
                  <div className="text-right">
                    <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      Theft probability
                    </div>
                    <div className="text-2xl font-bold font-display tabular-nums">
                      {data.predicted_probability !== null ? `${(data.predicted_probability * 100).toFixed(1)}%` : "N/A"}
                    </div>
                  </div>
                  {mode === "dataset" ? (
                    <a
                      href={api.ticketUrl(data.cons_no, tariff)}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold text-white"
                      style={{ backgroundColor: "var(--accent)" }}
                    >
                      <FileDown className="w-4 h-4" /> A4 PDF Ticket
                    </a>
                  ) : null}
                </div>
              </section>

              {mode === "dataset" ? (
                <section className="panel p-4 space-y-3">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <ClipboardCheck className="w-4 h-4" style={{ color: "var(--accent)" }} />
                      <h2 className="text-sm font-semibold">Field audit workflow (SQLite)</h2>
                      {caseSavedMsg ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium" style={{ color: "var(--signal-low)" }}>
                          <CheckCircle2 className="w-3.5 h-3.5" /> {caseSavedMsg}
                        </span>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {(
                        [
                          ["queued", "Queued"],
                          ["dispatched", "Dispatched"],
                          ["confirmed_theft", "Confirmed Theft"],
                          ["false_alarm", "False Alarm"],
                        ] as const
                      ).map(([val, label]) => (
                        <button
                          key={val}
                          onClick={() => setCaseStatus(val)}
                          className="px-2.5 py-1 rounded-md text-xs font-semibold border cursor-pointer"
                          style={{
                            backgroundColor: caseStatus === val ? "var(--accent)" : "var(--bg-canvas)",
                            borderColor: caseStatus === val ? "var(--accent)" : "var(--border-strong)",
                            color: caseStatus === val ? "#ffffff" : "var(--text-secondary)",
                          }}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col sm:flex-row gap-2">
                    <input
                      type="text"
                      value={caseNotes}
                      onChange={(e) => setCaseNotes(e.target.value)}
                      placeholder="Inspector notes (seal status, bypass wire check, meter reading verification)..."
                      className="flex-1 px-3 py-2 text-xs rounded-lg border"
                      style={{
                        backgroundColor: "var(--bg-canvas)",
                        borderColor: "var(--border-strong)",
                        color: "var(--text-primary)",
                      }}
                    />
                    <button
                      onClick={saveCaseRecord}
                      disabled={savingCase}
                      className="px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer disabled:opacity-50 shrink-0"
                      style={{ backgroundColor: "var(--accent)" }}
                    >
                      {savingCase ? "Saving..." : "Save case status"}
                    </button>
                  </div>
                </section>
              ) : (
                <section className="panel p-4 text-xs" style={{ color: "var(--text-secondary)" }}>
                  Live hardware twin updates directly from the synthetic/uploaded trace—drag the simulator sliders or upload a CSV to see physical bypass state change.
                </section>
              )}
            </div>

            <div className="xl:col-span-5">
              <SmartMeterHardware3D
                consNo={data.cons_no}
                meanKwh={
                  data.daily.length > 0
                    ? data.daily.reduce((sum, pt) => sum + pt.cleaned_kwh, 0) / data.daily.length
                    : null
                }
                probPct={data.predicted_probability !== null ? data.predicted_probability * 100 : null}
                riskTier={data.risk_tier}
                tamperDetected={Boolean(data.tamper_impact?.detected)}
                tamperDate={data.tamper_impact?.tamper_date ?? null}
              />
            </div>
          </div>

          {/* Tamper Impact Banner + Daily Consumption Chart */}
          <section className="panel p-5 space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold">Daily consumption &amp; tamper changepoint</h2>
                  {twinOverlay ? (
                    <button
                      onClick={() => setTwinOverlay(null)}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border cursor-pointer"
                      style={{
                        borderColor: "rgba(124, 58, 237, 0.45)",
                        color: "#7c3aed",
                        backgroundColor: "rgba(124, 58, 237, 0.08)",
                      }}
                    >
                      Twin overlay: {twinOverlay.cons_no.slice(0, 10)} <X className="w-3 h-3" />
                    </button>
                  ) : null}
                </div>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Cleaned daily kWh, 30-day rolling trend, and CUSUM step-down counterfactual impact
                </p>
              </div>
              {data.tamper_impact.detected ? (
                <div className="flex flex-wrap gap-3 text-xs">
                  <div className="panel-subtle px-3 py-1.5 flex items-center gap-2">
                    <CalendarClock className="w-3.5 h-3.5" style={{ color: "var(--signal-high)" }} />
                    <span>
                      Onset: <strong className="font-mono-code">{data.tamper_impact.tamper_date}</strong> (-
                      {data.tamper_impact.drop_pct.toFixed(1)}%)
                    </span>
                  </div>
                  <div className="panel-subtle px-3 py-1.5 flex items-center gap-2">
                    <Banknote className="w-3.5 h-3.5" style={{ color: "var(--signal-watch)" }} />
                    <span>
                      Est. stolen:{" "}
                      <strong className="font-mono-code">
                        {data.tamper_impact.estimated_stolen_kwh.toLocaleString()} kWh
                      </strong>{" "}
                      (~<strong className="font-mono-code">{data.tamper_impact.estimated_loss_dzd.toLocaleString()} DZD</strong>)
                    </span>
                  </div>
                </div>
              ) : (
                <span className="text-xs" style={{ color: "var(--signal-low)" }}>
                  No sustained step-down changepoint detected
                </span>
              )}
            </div>
            <ConsumptionChart
              daily={data.daily}
              tamperDate={data.tamper_impact.tamper_date}
              twinSeries={twinOverlay?.daily ?? null}
              twinLabel={twinOverlay ? `Twin ${twinOverlay.cons_no.slice(0, 10)} (30d mean)` : null}
            />
          </section>

          {/* 3-Model Consensus + Archetype & Conformal */}
          {data.active && data.consensus ? (
            <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <div className="panel p-5 lg:col-span-2 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold">3-Model paradigm consensus</h2>
                  <span className="text-xs font-semibold" style={{ color: "var(--accent)" }}>
                    {data.consensus.agreement}
                  </span>
                </div>
                {data.consensus.novel_anomaly_alert ? (
                  <div
                    className="p-3 rounded-lg text-xs flex items-center gap-2 border"
                    style={{
                      backgroundColor: "rgba(217, 119, 6, 0.10)",
                      borderColor: "rgba(217, 119, 6, 0.35)",
                      color: "var(--signal-watch)",
                    }}
                  >
                    <AlertTriangle className="w-4 h-4 shrink-0" />
                    <span>
                      Zero-Day / Novel Anomaly: Supervised stack scored Low, but unsupervised Isolation Forest placed
                      this meter at the {(data.consensus.unsupervised_iforest.percentile * 100).toFixed(1)}th percentile.
                    </span>
                  </div>
                ) : null}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      1. Supervised Stack
                    </div>
                    <div className="text-xl font-bold font-display tabular-nums">
                      {(data.consensus.supervised_v2.probability * 100).toFixed(1)}%
                    </div>
                    <RiskBadge tier={data.consensus.supervised_v2.tier} />
                  </div>
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      2. k-NN Peer Track
                    </div>
                    <div className="text-xl font-bold font-display tabular-nums">
                      {(data.consensus.knn_neighbor.probability * 100).toFixed(1)}%
                    </div>
                    <RiskBadge tier={data.consensus.knn_neighbor.tier} />
                  </div>
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      3. Unsupervised IForest
                    </div>
                    <div className="text-xl font-bold font-display tabular-nums">
                      {(data.consensus.unsupervised_iforest.percentile * 100).toFixed(1)}th pct
                    </div>
                    <RiskBadge tier={data.consensus.unsupervised_iforest.tier} />
                  </div>
                </div>
              </div>

              <div className="panel p-5 space-y-3">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4" style={{ color: "var(--accent)" }} />
                  <h2 className="text-base font-semibold">Archetype &amp; conformal</h2>
                </div>
                {data.archetype ? (
                  <div className="panel-subtle p-3 space-y-1">
                    <div className="text-xs font-semibold">{data.archetype.archetype_name}</div>
                    <p className="text-xs leading-snug" style={{ color: "var(--text-secondary)" }}>
                      {data.archetype.description}
                    </p>
                  </div>
                ) : null}
                {data.conformal ? (
                  <div className="text-xs space-y-1.5">
                    <div className="flex justify-between">
                      <span style={{ color: "var(--text-secondary)" }}>
                        Conformal ({(data.conformal.confidence_level * 100).toFixed(0)}%)
                      </span>
                      <span className="font-semibold">{data.conformal.verdict}</span>
                    </div>
                    <div className="flex justify-between font-mono-code">
                      <span style={{ color: "var(--text-secondary)" }}>p(Honest) / p(Theft)</span>
                      <span>
                        {data.conformal.p_value_honest.toFixed(3)} / {data.conformal.p_value_theft.toFixed(3)}
                      </span>
                    </div>
                  </div>
                ) : null}
              </div>
            </section>
          ) : null}

          {/* TreeSHAP + Counterfactual What-If */}
          {data.active && data.explanation ? (
            <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="panel p-5">
                <h2 className="text-base font-semibold mb-1">TreeSHAP risk drivers</h2>
                <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
                  Red pushes predicted risk higher; green pulls toward honest behavior.
                </p>
                <ShapChart drivers={data.explanation.drivers} />
              </div>

              <div className="panel p-5 space-y-4">
                <div>
                  <h2 className="text-base font-semibold">Counterfactual &ldquo;What-If&rdquo; diagnosis</h2>
                  <p className="text-xs mt-0.5" style={{ color: "var(--text-secondary)" }}>
                    Minimal 1- or 2-feature behavioral shift needed to clear Watchlist (&lt;{" "}
                    {(data.risk_cutoffs.Watchlist * 100).toFixed(1)}%).
                  </p>
                </div>

                {data.counterfactual ? (
                  <div className="space-y-3">
                    <div className="panel-subtle p-3.5 text-sm leading-relaxed">
                      {data.counterfactual.summary}
                    </div>
                    {data.counterfactual.changes.length > 0 ? (
                      <div className="space-y-2">
                        {data.counterfactual.changes.map((c) => (
                          <div
                            key={c.feature}
                            className="flex items-center justify-between text-xs p-2.5 rounded-lg border"
                            style={{ borderColor: "var(--border-subtle)" }}
                          >
                            <span className="font-medium">{c.label}</span>
                            <span className="font-mono-code flex items-center gap-1.5">
                              <span>{c.current_value}</span>
                              <ArrowRight className="w-3 h-3" style={{ color: "var(--accent)" }} />
                              <span className="font-semibold" style={{ color: "var(--signal-low)" }}>
                                {c.suggested_value}
                              </span>
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </div>
            </section>
          ) : null}

          {/* Nearest Thief Twins + Monthly YoY */}
          {data.active && data.nearest_twins ? (
            <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="panel p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-semibold">Nearest confirmed thief twins</h2>
                    <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      Local thief density among 30 closest labelled neighbors:{" "}
                      <strong className="font-mono-code">
                        {(data.nearest_twins.local_thief_density * 100).toFixed(1)}%
                      </strong>
                    </p>
                  </div>
                </div>
                <div className="space-y-2">
                  {data.nearest_twins.nearest_thieves.map((tw) => (
                    <div
                      key={tw.cons_no}
                      className="flex items-center justify-between p-3 rounded-lg border text-xs"
                      style={{ borderColor: "var(--border-subtle)" }}
                    >
                      <div>
                        <div className="font-mono-code font-semibold">{tw.cons_no}</div>
                        <div style={{ color: "var(--text-secondary)" }}>
                          Mean {tw.lvl_mean} kWh · Low run {tw.drop_longest_low_run}d · Recovery{" "}
                          {tw.drop_recovery_index}
                        </div>
                      </div>
                      <div className="flex items-center gap-2.5">
                        <span className="font-mono-code font-semibold" style={{ color: "var(--signal-high)" }}>
                          {(tw.similarity * 100).toFixed(1)}% sim
                        </span>
                        <button
                          onClick={() => toggleTwinOverlay(tw.cons_no)}
                          disabled={loadingTwinId === tw.cons_no}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-medium cursor-pointer"
                          style={{
                            borderColor: twinOverlay?.cons_no === tw.cons_no ? "#7c3aed" : "var(--border-strong)",
                            color: twinOverlay?.cons_no === tw.cons_no ? "#7c3aed" : "var(--text-secondary)",
                            backgroundColor:
                              twinOverlay?.cons_no === tw.cons_no ? "rgba(124, 58, 237, 0.08)" : "transparent",
                          }}
                        >
                          <Layers className="w-3 h-3" />
                          {loadingTwinId === tw.cons_no
                            ? "Loading..."
                            : twinOverlay?.cons_no === tw.cons_no
                              ? "Hide overlay"
                              : "Overlay curve"}
                        </button>
                        <button
                          onClick={() => selectMeter(tw.cons_no)}
                          className="font-semibold cursor-pointer hover:underline"
                          style={{ color: "var(--accent)" }}
                        >
                          Open
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="panel p-5">
                <h2 className="text-base font-semibold mb-1">Year-over-year monthly profile</h2>
                <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
                  Same-month comparison cancels natural summer air-conditioning peaks.
                </p>
                <MonthlyYoYChart monthly={data.monthly} />
              </div>
            </section>
          ) : null}

          {/* Data Quality & Signal Notes */}
          <section className="panel p-5 space-y-4">
            <h2 className="text-base font-semibold">Data quality &amp; automated signal notes</h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Missing readings</div>
                <div className="text-lg font-bold font-display mt-0.5">{data.quality.missing}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Longest gap</div>
                <div className="text-lg font-bold font-display mt-0.5">{data.quality.longest_gap_days}d</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Capped spikes</div>
                <div className="text-lg font-bold font-display mt-0.5">{data.quality.capped}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Zero days</div>
                <div className="text-lg font-bold font-display mt-0.5">{data.quality.zero_days}</div>
              </div>
            </div>
            {data.rule_notes.length > 0 ? (
              <ul className="list-disc pl-5 text-xs space-y-1" style={{ color: "var(--text-secondary)" }}>
                {data.rule_notes.map((n, idx) => (
                  <li key={idx}>{n.replace(/\*\*/g, "")}</li>
                ))}
              </ul>
            ) : null}
          </section>
        </div>
      ) : null}
    </div>
  );
}

export default function MeterInspectorPage() {
  return (
    <Suspense fallback={<div className="panel p-8 animate-pulse h-64" />}>
      <InspectorContent />
    </Suspense>
  );
}
