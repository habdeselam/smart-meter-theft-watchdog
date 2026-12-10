"use client";

import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowDownToLine,
  ArrowRight,
  Banknote,
  CalendarClock,
  Check,
  CheckCircle2,
  ClipboardCheck,
  Copy,
  Download,
  FileDown,
  GripVertical,
  Layers,
  RefreshCw,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { api, type CaseStatus, type MeterForensicsPayload, type SearchMeterItem, type ShowcaseMeter } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { ConsumptionChart } from "@/components/ConsumptionChart";
import { ShapChart } from "@/components/ShapChart";
import { MonthlyYoYChart } from "@/components/MonthlyYoYChart";
import { useToast } from "@/components/ToastProvider";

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
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const toast = useToast();
  const initialId = searchParams.get("id") || "";

  const [mode, setMode] = useState<"dataset" | "simulate" | "upload">("dataset");
  const [query, setQuery] = useState(initialId);
  const [suggestions, setSuggestions] = useState<SearchMeterItem[]>([]);
  const [selectedId, setSelectedId] = useState(initialId);
  const [showcaseMeters, setShowcaseMeters] = useState<ShowcaseMeter[]>([]);

  const [tariff, setTariff] = useState(5.35);
  const [alpha, setAlpha] = useState(0.10);

  // Simulator controls + 220ms debounced mirror
  const [simCfg, setSimCfg] = useState(SIM_PRESETS["Sustained bypass"]);
  const [debouncedSimCfg, setDebouncedSimCfg] = useState(SIM_PRESETS["Sustained bypass"]);

  // Upload & meter drag-and-drop controls
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [isDraggingUpload, setIsDraggingUpload] = useState(false);
  const [isDragOverMeter, setIsDragOverMeter] = useState(false);
  const [draggingMeterId, setDraggingMeterId] = useState<string | null>(null);

  const [data, setData] = useState<MeterForensicsPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [caseStatus, setCaseStatus] = useState<CaseStatus>("queued");
  const [caseNotes, setCaseNotes] = useState("");
  const [savedSnapshot, setSavedSnapshot] = useState<{ status: CaseStatus; notes: string }>({
    status: "queued",
    notes: "",
  });
  const [savingCase, setSavingCase] = useState(false);
  const [caseSavedMsg, setCaseSavedMsg] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState(false);

  const [twinTab, setTwinTab] = useState<"thieves" | "honest">("thieves");
  const [twinOverlay, setTwinOverlay] = useState<{
    cons_no: string;
    kind: "thief" | "honest";
    daily: Array<{ date: string; rolling_30d: number }>;
  } | null>(null);
  const [loadingTwinId, setLoadingTwinId] = useState<string | null>(null);

  const reqIdRef = useRef(0);
  const prevUrlIdRef = useRef(initialId);

  // Sync URL query param (?id=...) changes (e.g., Ctrl+K quick jump or browser back/forward)
  useEffect(() => {
    if (initialId && initialId !== prevUrlIdRef.current) {
      prevUrlIdRef.current = initialId;
      setMode("dataset");
      setSelectedId(initialId);
      setQuery(initialId);
    }
  }, [initialId]);

  // Load showcase demo list once on mount & auto-open default demo meter if no ?id= in URL
  useEffect(() => {
    let active = true;
    api
      .overview()
      .then((ov) => {
        if (!active) return;
        setShowcaseMeters(ov.showcase_meters);
        if (!prevUrlIdRef.current && ov.showcase_meters.length > 0) {
          const firstId = ov.showcase_meters[0].cons_no;
          setSelectedId((prev) => prev || firstId);
          setQuery((prev) => prev || firstId);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  // Debounce live simulator slider updates
  useEffect(() => {
    const t = window.setTimeout(() => {
      setDebouncedSimCfg(simCfg);
    }, 220);
    return () => window.clearTimeout(t);
  }, [simCfg]);

  // Autocomplete meter search
  useEffect(() => {
    const timer = window.setTimeout(() => {
      api
        .searchMeters(query, 10, "all")
        .then((res) => setSuggestions(res.items))
        .catch(() => {});
    }, 180);
    return () => window.clearTimeout(timer);
  }, [query]);

  const loadDatasetForensics = useCallback(
    async (id: string) => {
      if (!id.trim()) return;
      const reqId = ++reqIdRef.current;
      setLoading(true);
      setError(null);
      setTwinOverlay(null);
      try {
        const res = await api.forensics(id.trim(), tariff, alpha);
        if (reqId !== reqIdRef.current) return;
        setData(res);
        const st = res.case_record?.status || "queued";
        const nt = res.case_record?.notes || "";
        setCaseStatus(st);
        setCaseNotes(nt);
        setSavedSnapshot({ status: st, notes: nt });
        setCaseSavedMsg(null);
      } catch (err) {
        if (reqId !== reqIdRef.current) return;
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        if (reqId === reqIdRef.current) setLoading(false);
      }
    },
    [tariff, alpha]
  );

  const loadSimulated = useCallback(async () => {
    const reqId = ++reqIdRef.current;
    setLoading(true);
    setError(null);
    setTwinOverlay(null);
    try {
      const res = await api.simulate({
        ...debouncedSimCfg,
        tariff_dzd: tariff,
        alpha,
      });
      if (reqId !== reqIdRef.current) return;
      setData(res);
    } catch (err) {
      if (reqId !== reqIdRef.current) return;
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      if (reqId === reqIdRef.current) setLoading(false);
    }
  }, [debouncedSimCfg, tariff, alpha]);

  const loadUploaded = useCallback(
    async (file: File) => {
      const reqId = ++reqIdRef.current;
      setLoading(true);
      setError(null);
      setTwinOverlay(null);
      try {
        const res = await api.uploadMeterForensics(file, undefined, tariff, alpha);
        if (reqId !== reqIdRef.current) return;
        setData(res);
      } catch (err) {
        if (reqId !== reqIdRef.current) return;
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        if (reqId === reqIdRef.current) setLoading(false);
      }
    },
    [tariff, alpha]
  );

  useEffect(() => {
    if (mode === "dataset" && selectedId) {
      loadDatasetForensics(selectedId);
    } else if (mode === "simulate") {
      loadSimulated();
    } else if (mode === "upload" && uploadFile) {
      loadUploaded(uploadFile);
    }
  }, [mode, selectedId, loadDatasetForensics, loadSimulated, uploadFile, loadUploaded]);

  const selectMeter = useCallback(
    (id: string) => {
      const cleaned = id.trim();
      if (!cleaned) return;
      prevUrlIdRef.current = cleaned;
      setMode("dataset");
      setSelectedId(cleaned);
      setQuery(cleaned);
      const basePath = pathname === "/inspector" ? "/inspector" : "/";
      router.replace(`${basePath}?id=${encodeURIComponent(cleaned)}`, { scroll: false });
    },
    [pathname, router]
  );

  const startMeterDrag = (e: React.DragEvent, consNo: string) => {
    e.dataTransfer.setData("application/x-meter-id", consNo);
    e.dataTransfer.setData("text/plain", consNo);
    e.dataTransfer.effectAllowed = "copyMove";
    setDraggingMeterId(consNo);
  };

  const endMeterDrag = () => {
    setDraggingMeterId(null);
    setIsDragOverMeter(false);
  };

  const extractMeterIdFromText = (raw: string): string | null => {
    const trimmed = raw.trim();
    if (!trimmed) return null;
    if (trimmed.includes("id=")) {
      try {
        const match = trimmed.match(/[?&]id=([^&\s]+)/i);
        if (match?.[1]) {
          const decoded = decodeURIComponent(match[1]).trim();
          if (decoded.length >= 6) return decoded;
        }
      } catch {
        // Fallback to direct pattern
      }
    }
    const tokenMatch = trimmed.match(/[A-Za-z0-9_-]{8,64}/);
    return tokenMatch ? tokenMatch[0] : null;
  };

  const handleUniversalDrop = (e: React.DragEvent) => {
    e.preventDefault();
    const activeDragId = draggingMeterId;
    setIsDragOverMeter(false);
    setDraggingMeterId(null);

    const droppedFile = e.dataTransfer.files?.[0];
    if (droppedFile) {
      if (droppedFile.name.toLowerCase().endsWith(".csv")) {
        setMode("upload");
        setUploadFile(droppedFile);
        toast.success(`Loaded CSV: ${droppedFile.name}`);
      } else {
        toast.error("Drop a meter card, valid meter CONS_NO, or .csv file");
      }
      return;
    }

    const rawId =
      e.dataTransfer.getData("application/x-meter-id") ||
      e.dataTransfer.getData("text/plain") ||
      activeDragId ||
      "";
    const parsedId = extractMeterIdFromText(rawId);
    if (parsedId) {
      selectMeter(parsedId);
      toast.success(`Inspecting meter ${parsedId.slice(0, 12)}...`);
    } else {
      toast.error("Drop a meter card, valid meter CONS_NO, or .csv file");
    }
  };

  const handleUniversalDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    if (!isDragOverMeter) setIsDragOverMeter(true);
  };

  const handleUniversalDragLeave = (e: React.DragEvent) => {
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragOverMeter(false);
    }
  };

  const saveCaseRecord = async () => {
    if (!data || mode !== "dataset") return;
    setSavingCase(true);
    setCaseSavedMsg(null);
    try {
      const saved = await api.upsertCase(data.cons_no, caseStatus, caseNotes);
      setCaseStatus(saved.status);
      setCaseNotes(saved.notes);
      setSavedSnapshot({ status: saved.status, notes: saved.notes });
      setCaseSavedMsg(`Saved (${saved.status.replace("_", " ")})`);
      toast.success(`Saved audit case for ${data.cons_no.slice(0, 10)}...`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
      toast.error(`Failed to save case: ${msg}`);
    } finally {
      setSavingCase(false);
    }
  };

  const toggleTwinOverlay = async (twinConsNo: string, kind: "thief" | "honest") => {
    if (twinOverlay?.cons_no === twinConsNo) {
      setTwinOverlay(null);
      return;
    }
    setLoadingTwinId(twinConsNo);
    try {
      const series = await api.meterSeries(twinConsNo);
      setTwinOverlay({ cons_no: twinConsNo, kind, daily: series.daily });
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
      toast.error(`Could not load twin curve: ${msg}`);
    } finally {
      setLoadingTwinId(null);
    }
  };

  const copyConsNo = async () => {
    if (!data?.cons_no) return;
    try {
      await navigator.clipboard.writeText(data.cons_no);
      setCopiedId(true);
      toast.success("Meter ID copied");
      window.setTimeout(() => setCopiedId(false), 1800);
    } catch {
      toast.error("Clipboard unavailable");
    }
  };

  const activePresetName = useMemo(() => {
    for (const [name, cfg] of Object.entries(SIM_PRESETS)) {
      if (
        cfg.baseline_kwh === simCfg.baseline_kwh &&
        cfg.summer_boost === simCfg.summer_boost &&
        cfg.drop_days === simCfg.drop_days &&
        cfg.recovery_ratio === simCfg.recovery_ratio &&
        cfg.noise_pct === simCfg.noise_pct
      ) {
        return name;
      }
    }
    return "Custom";
  }, [simCfg]);

  const isCaseDirty = caseStatus !== savedSnapshot.status || caseNotes !== savedSnapshot.notes;

  const handleUploadDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDraggingUpload(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.toLowerCase().endsWith(".csv")) {
      setUploadFile(file);
    } else if (file) {
      toast.error("Please drop a .csv meter telemetry file");
    }
  };

  const twinList =
    twinTab === "thieves"
      ? data?.nearest_twins?.nearest_thieves ?? []
      : data?.nearest_twins?.nearest_honest ?? [];

  return (
    <div className="space-y-6">
      {/* Header & Mode Switcher */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Meter Forensic Inspector</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Full SSL &amp; unsupervised diagnosis: tamper date, DZD loss, TreeSHAP, counterfactuals, conformal certainty &amp; twins.
          </p>
        </div>

        <div
          className="inline-flex items-center gap-1 p-1 rounded-lg border self-start md:self-auto"
          style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
        >
          {(
            [
              ["dataset", "Dataset search"],
              ["simulate", "Live simulator"],
              ["upload", "Upload CSV"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setMode(key)}
              aria-pressed={mode === key}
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
      <section className="panel p-4 space-y-4">
        {mode === "dataset" ? (
          <>
            {/* Universal Drag-and-Drop Meter Switcher */}
            <div
              data-testid="meter-drop-zone"
              onDragEnter={handleUniversalDragOver}
              onDragOver={handleUniversalDragOver}
              onDragLeave={handleUniversalDragLeave}
              onDrop={handleUniversalDrop}
              className="rounded-xl border-2 border-dashed px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all"
              style={{
                borderColor: isDragOverMeter ? "var(--accent)" : "var(--border-strong)",
                backgroundColor: isDragOverMeter ? "var(--accent-soft)" : "var(--bg-canvas)",
              }}
            >
              <div className="flex items-center gap-3 min-w-0">
                <div
                  className="w-9 h-9 rounded-lg flex items-center justify-center shrink-0 transition-transform"
                  style={{
                    backgroundColor: isDragOverMeter ? "var(--accent)" : "var(--accent-soft)",
                    color: isDragOverMeter ? "#ffffff" : "var(--accent)",
                  }}
                >
                  <ArrowDownToLine className="w-4 h-4" aria-hidden="true" />
                </div>
                <div className="text-xs min-w-0">
                  <div className="font-semibold" style={{ color: isDragOverMeter ? "var(--accent)" : "var(--text-primary)" }}>
                    {isDragOverMeter
                      ? `Release to inspect ${draggingMeterId ? `${draggingMeterId.slice(0, 14)}...` : "dropped meter"}`
                      : "Drop any meter card, meter ID, or .csv file here to switch meter"}
                  </div>
                  <div className="truncate" style={{ color: "var(--text-secondary)" }}>
                    Drag a curated example or search chip below into this zone (or click any card directly)
                  </div>
                </div>
              </div>

              {selectedId ? (
                <div
                  className="px-2.5 py-1 rounded-md border text-[11px] font-mono-code shrink-0 self-start sm:self-center"
                  style={{
                    backgroundColor: "var(--bg-surface)",
                    borderColor: "var(--border-subtle)",
                    color: "var(--text-secondary)",
                  }}
                >
                  Active: <strong style={{ color: "var(--text-primary)" }}>{selectedId.slice(0, 12)}...</strong>
                </div>
              ) : null}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 items-end">
              <div className="lg:col-span-2 space-y-2">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    selectMeter(query);
                  }}
                  className="flex gap-2"
                >
                  <div className="relative flex-1">
                    <Search
                      className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2"
                      style={{ color: "var(--text-muted)" }}
                      aria-hidden="true"
                    />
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
                  <button type="submit" className="px-4 py-2 rounded-lg text-sm font-semibold cursor-pointer btn-primary">
                    Audit
                  </button>
                </form>
                {suggestions.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {suggestions.slice(0, 6).map((s) => (
                      <button
                        key={s.cons_no}
                        type="button"
                        draggable={true}
                        onDragStart={(e) => startMeterDrag(e, s.cons_no)}
                        onDragEnd={endMeterDrag}
                        onClick={() => selectMeter(s.cons_no)}
                        title={`Click or drag ${s.cons_no} into the drop zone`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border text-[11px] font-mono-code cursor-grab active:cursor-grabbing btn-secondary"
                        style={{
                          backgroundColor: s.cons_no === selectedId ? "var(--accent-soft)" : "var(--bg-canvas)",
                          borderColor: s.cons_no === selectedId ? "var(--accent)" : "var(--border-subtle)",
                          color: s.cons_no === selectedId ? "var(--accent)" : "var(--text-secondary)",
                        }}
                      >
                        <GripVertical className="w-3 h-3 opacity-60 shrink-0" aria-hidden="true" />
                        <span>
                          {s.cons_no.slice(0, 10)}.. ({s.probability !== null ? `${(s.probability * 100).toFixed(0)}%` : "0 kWh"})
                        </span>
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <label htmlFor="inspector-tariff" className="block mb-1" style={{ color: "var(--text-secondary)" }}>
                    Tariff (DZD / kWh)
                  </label>
                  <input
                    id="inspector-tariff"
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
                  <label htmlFor="inspector-alpha" className="block mb-1" style={{ color: "var(--text-secondary)" }}>
                    Conformal confidence
                  </label>
                  <select
                    id="inspector-alpha"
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

            {/* Draggable Curated Demonstration Meters Tray */}
            {showcaseMeters.length > 0 ? (
              <div className="pt-3 border-t space-y-2.5" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold flex items-center gap-1.5" style={{ color: "var(--text-secondary)" }}>
                    <Sparkles className="w-3.5 h-3.5" style={{ color: "var(--accent)" }} aria-hidden="true" />
                    Curated demonstration meters — drag any card into the drop zone or click to inspect
                  </span>
                  <span className="text-[11px] font-mono-code" style={{ color: "var(--text-muted)" }}>
                    {showcaseMeters.length} validation examples
                  </span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-2.5">
                  {showcaseMeters.map((m) => {
                    const isSelected = m.cons_no === selectedId;
                    const isBeingDragged = draggingMeterId === m.cons_no;
                    return (
                      <div
                        key={m.key}
                        role="button"
                        tabIndex={0}
                        draggable={true}
                        data-testid={`demo-meter-${m.key}`}
                        onDragStart={(e) => startMeterDrag(e, m.cons_no)}
                        onDragEnd={endMeterDrag}
                        onClick={() => selectMeter(m.cons_no)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" || e.key === " ") {
                            e.preventDefault();
                            selectMeter(m.cons_no);
                          }
                        }}
                        className={`p-3 rounded-lg border text-left cursor-grab active:cursor-grabbing card-interactive flex flex-col justify-between gap-1.5 transition-opacity ${
                          isBeingDragged ? "opacity-60" : "opacity-100"
                        }`}
                        style={{
                          backgroundColor: isSelected ? "var(--accent-soft)" : "var(--bg-subtle)",
                          borderColor: isSelected ? "var(--accent)" : "var(--border-subtle)",
                        }}
                      >
                        <div className="flex items-center justify-between gap-1.5">
                          <span className="inline-flex items-center gap-1 text-xs font-semibold min-w-0 truncate">
                            <GripVertical className="w-3.5 h-3.5 shrink-0 opacity-60" aria-hidden="true" />
                            <span className="truncate">{m.label}</span>
                          </span>
                          <RiskBadge tier={m.risk_tier} />
                        </div>
                        <p className="text-[11px] leading-snug line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                          {m.description}
                        </p>
                        <div
                          className="flex items-center justify-between pt-1 border-t text-[11px] font-mono-code"
                          style={{ borderColor: "var(--border-subtle)" }}
                        >
                          <span style={{ color: "var(--text-muted)" }}>{m.cons_no.slice(0, 10)}..</span>
                          <span className="flex items-center gap-1.5">
                            <span className="font-semibold tabular-nums" style={{ color: "var(--accent)" }}>
                              {(m.probability * 100).toFixed(1)}%
                            </span>
                            {isSelected ? (
                              <span
                                className="px-1.5 py-0.2 rounded text-[10px] font-semibold"
                                style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
                              >
                                Active
                              </span>
                            ) : null}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </>
        ) : mode === "simulate" ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium flex items-center gap-1" style={{ color: "var(--text-secondary)" }}>
                <SlidersHorizontal className="w-3.5 h-3.5" aria-hidden="true" /> Presets:
              </span>
              {Object.entries(SIM_PRESETS).map(([name, cfg]) => {
                const active = activePresetName === name;
                return (
                  <button
                    key={name}
                    type="button"
                    onClick={() => setSimCfg(cfg)}
                    aria-pressed={active}
                    className="px-3 py-1 rounded-full text-xs font-medium border cursor-pointer"
                    style={{
                      backgroundColor: active ? "var(--accent)" : "var(--bg-canvas)",
                      borderColor: active ? "var(--accent)" : "var(--border-strong)",
                      color: active ? "#ffffff" : "var(--text-secondary)",
                    }}
                  >
                    {name}
                  </button>
                );
              })}
              {activePresetName === "Custom" ? (
                <span
                  className="px-3 py-1 rounded-full text-xs font-semibold border"
                  style={{
                    backgroundColor: "var(--accent-soft)",
                    borderColor: "var(--accent)",
                    color: "var(--accent)",
                  }}
                >
                  Custom
                </span>
              ) : null}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 text-xs">
              <div>
                <div className="flex justify-between mb-1.5">
                  <span>Baseline kWh/day</span>
                  <span className="font-mono-code font-semibold">{simCfg.baseline_kwh}</span>
                </div>
                <input
                  type="range"
                  aria-label="Baseline kWh per day"
                  min={0}
                  max={35}
                  step={0.5}
                  value={simCfg.baseline_kwh}
                  onChange={(e) => setSimCfg({ ...simCfg, baseline_kwh: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span>Summer factor</span>
                  <span className="font-mono-code font-semibold">{simCfg.summer_boost.toFixed(2)}x</span>
                </div>
                <input
                  type="range"
                  aria-label="Summer boost factor"
                  min={0.8}
                  max={2.2}
                  step={0.05}
                  value={simCfg.summer_boost}
                  onChange={(e) => setSimCfg({ ...simCfg, summer_boost: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span>Drop duration</span>
                  <span className="font-mono-code font-semibold">{simCfg.drop_days}d</span>
                </div>
                <input
                  type="range"
                  aria-label="Drop duration days"
                  min={0}
                  max={360}
                  step={5}
                  value={simCfg.drop_days}
                  onChange={(e) => setSimCfg({ ...simCfg, drop_days: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span>Post-drop recovery</span>
                  <span className="font-mono-code font-semibold">{Math.round(simCfg.recovery_ratio * 100)}%</span>
                </div>
                <input
                  type="range"
                  aria-label="Post-drop recovery ratio"
                  min={0}
                  max={2.0}
                  step={0.05}
                  value={simCfg.recovery_ratio}
                  onChange={(e) => setSimCfg({ ...simCfg, recovery_ratio: Number(e.target.value) })}
                  className="w-full"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1.5">
                  <span>Volatility</span>
                  <span className="font-mono-code font-semibold">{Math.round(simCfg.noise_pct * 100)}%</span>
                </div>
                <input
                  type="range"
                  aria-label="Daily volatility"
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
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDraggingUpload(true);
            }}
            onDragLeave={() => setIsDraggingUpload(false)}
            onDrop={handleUploadDrop}
            className="rounded-xl border-2 border-dashed p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition-colors"
            style={{
              borderColor: isDraggingUpload ? "var(--accent)" : "var(--border-strong)",
              backgroundColor: isDraggingUpload ? "var(--accent-soft)" : "var(--bg-canvas)",
            }}
          >
            <div className="flex items-center gap-3">
              <div
                className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0"
                style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
              >
                <Upload className="w-5 h-5" aria-hidden="true" />
              </div>
              <div className="text-xs space-y-0.5">
                {uploadFile ? (
                  <>
                    <div className="font-mono-code font-semibold text-sm" style={{ color: "var(--text-primary)" }}>
                      {uploadFile.name} ({(uploadFile.size / 1024).toFixed(1)} KB)
                    </div>
                    <div style={{ color: "var(--text-secondary)" }}>
                      Scored end-to-end in memory without storing data on disk.
                    </div>
                  </>
                ) : (
                  <>
                    <div className="font-semibold text-sm" style={{ color: "var(--text-primary)" }}>
                      Drop a wide-format smart-meter CSV here
                    </div>
                    <div style={{ color: "var(--text-secondary)" }}>
                      Expected columns: CONS_NO followed by daily date columns (e.g., 2014/1/1, 2014/1/2, ...).
                    </div>
                  </>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <a
                href={api.sampleCsvUrl("single")}
                download="sample_meter_upload.csv"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold btn-secondary"
              >
                <Download className="w-3.5 h-3.5" aria-hidden="true" /> Sample CSV
              </a>
              {uploadFile ? (
                <button
                  type="button"
                  onClick={() => setUploadFile(null)}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
                >
                  <X className="w-3.5 h-3.5" /> Remove
                </button>
              ) : null}
              <label className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-primary">
                <Upload className="w-3.5 h-3.5" aria-hidden="true" />
                <span>{uploadFile ? "Replace CSV" : "Browse CSV"}</span>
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
            </div>
          </div>
        )}
      </section>

      {error ? (
        <div
          className="panel p-4 flex items-center justify-between gap-3 text-sm"
          style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
        >
          <span>{error}</span>
          {mode === "dataset" && selectedId ? (
            <button
              type="button"
              onClick={() => loadDatasetForensics(selectedId)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry
            </button>
          ) : null}
        </div>
      ) : null}

      {loading && !data ? (
        <div className="space-y-5">
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-7 panel p-6 animate-pulse h-64" />
            <div className="xl:col-span-5 panel p-6 animate-pulse h-64" />
          </div>
          <div className="panel p-6 animate-pulse h-80" />
        </div>
      ) : null}

      {data ? (
        <div className={`space-y-5 transition-opacity duration-150 ${loading ? "opacity-75" : "opacity-100"}`}>
          {/* Quick-jump Anchor Bar & Non-blocking Refresh Indicator */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <nav aria-label="Forensic report sections" className="flex flex-wrap items-center gap-1.5 text-xs">
              {[
                ["#section-summary", "Summary"],
                ["#section-timeline", "Consumption"],
                ...(data.active && data.consensus ? [["#section-consensus", "Consensus & Conformal"]] : []),
                ...(data.active && data.explanation ? [["#section-explainability", "TreeSHAP & What-If"]] : []),
                ...(data.active && data.nearest_twins ? [["#section-twins", "Twins & YoY"]] : []),
                ["#section-quality", "Quality"],
              ].map(([href, label]) => (
                <a
                  key={href}
                  href={href}
                  className="px-2.5 py-1 rounded-full border font-medium btn-secondary"
                  style={{ color: "var(--text-secondary)" }}
                >
                  {label}
                </a>
              ))}
            </nav>

            {loading ? (
              <span
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
                style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
              >
                <RefreshCw className="w-3 h-3 animate-spin" /> Updating forensics...
              </span>
            ) : null}
          </div>

          {/* Hero Risk Strip + Forensic Snapshot + SQLite Workflow + 3D IEC Meter Hardware Twin */}
          <div id="section-summary" className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start scroll-mt-16">
            <div className="xl:col-span-7 space-y-5">
              <section
                onDragEnter={handleUniversalDragOver}
                onDragOver={handleUniversalDragOver}
                onDragLeave={handleUniversalDragLeave}
                onDrop={handleUniversalDrop}
                className="panel p-5 space-y-4 transition-all"
                style={{
                  borderColor: isDragOverMeter ? "var(--accent)" : undefined,
                  backgroundColor: isDragOverMeter ? "var(--accent-soft)" : undefined,
                }}
              >
                <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono-code text-base font-semibold break-all">{data.cons_no}</span>
                      <button
                        type="button"
                        onClick={copyConsNo}
                        className="p-1 rounded border cursor-pointer btn-secondary"
                        aria-label="Copy meter CONS_NO"
                        title="Copy meter ID"
                      >
                        {copiedId ? (
                          <Check className="w-3.5 h-3.5" style={{ color: "var(--signal-low)" }} />
                        ) : (
                          <Copy className="w-3.5 h-3.5" />
                        )}
                      </button>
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

                  {mode === "dataset" ? (
                    <a
                      href={api.ticketUrl(data.cons_no, tariff)}
                      className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold shrink-0 btn-primary"
                    >
                      <FileDown className="w-4 h-4" aria-hidden="true" /> A4 PDF Ticket
                    </a>
                  ) : null}
                </div>

                {/* 4-Metric Forensic Snapshot Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                  <div className="panel-subtle p-2.5 space-y-1">
                    <div style={{ color: "var(--text-secondary)" }}>Theft risk</div>
                    <div className="text-lg font-bold font-display tabular-nums">
                      {data.predicted_probability !== null ? `${(data.predicted_probability * 100).toFixed(1)}%` : "N/A"}
                    </div>
                    <div className="h-1.5 w-full rounded-full overflow-hidden" style={{ backgroundColor: "var(--border-subtle)" }}>
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${Math.min(100, (data.predicted_probability ?? 0) * 100)}%`,
                          backgroundColor:
                            data.risk_tier === "High"
                              ? "var(--signal-high)"
                              : data.risk_tier === "Watchlist"
                                ? "var(--signal-watch)"
                                : "var(--signal-low)",
                        }}
                      />
                    </div>
                  </div>
                  <div className="panel-subtle p-2.5">
                    <div style={{ color: "var(--text-secondary)" }}>Est. stolen energy</div>
                    <div className="text-lg font-bold font-display tabular-nums mt-0.5">
                      {data.tamper_impact.detected
                        ? `${data.tamper_impact.estimated_stolen_kwh.toLocaleString()} kWh`
                        : "0 kWh"}
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      {data.tamper_impact.detected ? `-${data.tamper_impact.drop_pct.toFixed(0)}% drop` : "No step-down drop"}
                    </div>
                  </div>
                  <div className="panel-subtle p-2.5">
                    <div style={{ color: "var(--text-secondary)" }}>Est. loss</div>
                    <div className="text-lg font-bold font-display tabular-nums mt-0.5">
                      {data.tamper_impact.detected
                        ? `${data.tamper_impact.estimated_loss_dzd.toLocaleString()} DZD`
                        : "0 DZD"}
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      At {tariff.toFixed(2)} DZD/kWh
                    </div>
                  </div>
                  <div className="panel-subtle p-2.5">
                    <div style={{ color: "var(--text-secondary)" }}>Annual projected</div>
                    <div className="text-lg font-bold font-display tabular-nums mt-0.5">
                      {data.tamper_impact.detected
                        ? `${data.tamper_impact.annual_projected_loss_dzd.toLocaleString()} DZD`
                        : "0 DZD"}
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      Run-rate impact
                    </div>
                  </div>
                </div>
              </section>

              {mode === "dataset" ? (
                <section className="panel p-4 space-y-3">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <ClipboardCheck className="w-4 h-4" style={{ color: "var(--accent)" }} aria-hidden="true" />
                      <h2 className="text-sm font-semibold">Field audit workflow (SQLite)</h2>
                      {isCaseDirty ? (
                        <span
                          className="px-2 py-0.5 rounded-full text-[11px] font-semibold"
                          style={{ backgroundColor: "rgba(217,119,6,0.14)", color: "var(--signal-watch)" }}
                        >
                          Unsaved changes
                        </span>
                      ) : caseSavedMsg ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium" style={{ color: "var(--signal-low)" }}>
                          <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" /> {caseSavedMsg}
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
                          type="button"
                          onClick={() => setCaseStatus(val)}
                          aria-pressed={caseStatus === val}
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
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          saveCaseRecord();
                        }
                      }}
                      placeholder="Inspector notes (seal status, bypass wire check, meter reading verification)..."
                      className="flex-1 px-3 py-2 text-xs rounded-lg border"
                      style={{
                        backgroundColor: "var(--bg-canvas)",
                        borderColor: "var(--border-strong)",
                        color: "var(--text-primary)",
                      }}
                    />
                    <button
                      type="button"
                      onClick={saveCaseRecord}
                      disabled={savingCase}
                      className="px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer shrink-0 btn-primary"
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
          <section id="section-timeline" className="panel p-5 space-y-4 scroll-mt-16">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold">Daily consumption &amp; tamper changepoint</h2>
                  {twinOverlay ? (
                    <button
                      type="button"
                      onClick={() => setTwinOverlay(null)}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium border cursor-pointer"
                      style={{
                        borderColor: twinOverlay.kind === "honest" ? "rgba(16, 185, 129, 0.45)" : "rgba(139, 92, 246, 0.45)",
                        color: twinOverlay.kind === "honest" ? "var(--signal-low)" : "#8b5cf6",
                        backgroundColor:
                          twinOverlay.kind === "honest" ? "rgba(16, 185, 129, 0.1)" : "rgba(139, 92, 246, 0.1)",
                      }}
                    >
                      {twinOverlay.kind === "honest" ? "Honest peer" : "Thief twin"}: {twinOverlay.cons_no.slice(0, 10)}{" "}
                      <X className="w-3 h-3" />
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
                    <CalendarClock className="w-3.5 h-3.5" style={{ color: "var(--signal-high)" }} aria-hidden="true" />
                    <span>
                      Onset: <strong className="font-mono-code">{data.tamper_impact.tamper_date}</strong> (-
                      {data.tamper_impact.drop_pct.toFixed(1)}%)
                    </span>
                  </div>
                  <div className="panel-subtle px-3 py-1.5 flex items-center gap-2">
                    <Banknote className="w-3.5 h-3.5" style={{ color: "var(--signal-watch)" }} aria-hidden="true" />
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
              twinKind={twinOverlay?.kind ?? "thief"}
              twinLabel={
                twinOverlay
                  ? `${twinOverlay.kind === "honest" ? "Honest peer" : "Thief twin"} ${twinOverlay.cons_no.slice(0, 10)} (30d)`
                  : null
              }
            />
          </section>

          {/* 3-Model Consensus + Archetype & Conformal */}
          {data.active && data.consensus ? (
            <section id="section-consensus" className="grid grid-cols-1 lg:grid-cols-3 gap-5 scroll-mt-16">
              <div className="panel p-5 lg:col-span-2 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold">Live 3-Approach Consensus Check</h2>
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
                    <AlertTriangle className="w-4 h-4 shrink-0" aria-hidden="true" />
                    <span>
                      Zero-Day / Unusual Curve Alert: Our chosen Stacking model scored Low, but unsupervised Isolation
                      Forest ranked this curve in the top {(100 - data.consensus.unsupervised_iforest.percentile * 100).toFixed(1)}%
                      weirdest meters ({(data.consensus.unsupervised_iforest.percentile * 100).toFixed(1)}th pct).
                    </span>
                  </div>
                ) : null}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                      Approach 3 · Chosen Stacking
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      63 clues (54 behavior + 9 grid)
                    </div>
                    <div className="text-xl font-bold font-display tabular-nums">
                      {(data.consensus.primary_ssl.probability * 100).toFixed(1)}%
                    </div>
                    <RiskBadge tier={data.consensus.primary_ssl.tier} />
                  </div>
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                      Approach 2 · Graph SSL
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      Label Spreading neighbor map
                    </div>
                    <div className="text-xl font-bold font-display tabular-nums">
                      {(data.consensus.graph_ssl.probability * 100).toFixed(1)}%
                    </div>
                    <RiskBadge tier={data.consensus.graph_ssl.tier} />
                  </div>
                  <div className="panel-subtle p-3.5 space-y-1">
                    <div className="text-xs font-medium" style={{ color: "var(--text-secondary)" }}>
                      Approach 1 · Isolation Forest
                    </div>
                    <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
                      Zero-label weirdness rank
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
                  <ShieldCheck className="w-4 h-4" style={{ color: "var(--accent)" }} aria-hidden="true" />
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
            <section id="section-explainability" className="grid grid-cols-1 lg:grid-cols-2 gap-5 scroll-mt-16">
              <div className="panel p-5">
                <h2 className="text-base font-semibold mb-1">TreeSHAP risk drivers</h2>
                <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
                  Feature attributions explaining this meter&apos;s predicted theft probability.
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
                              <ArrowRight className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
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

          {/* Nearest Thief & Honest Twins + Monthly YoY */}
          {data.active && data.nearest_twins ? (
            <section id="section-twins" className="grid grid-cols-1 lg:grid-cols-2 gap-5 scroll-mt-16">
              <div className="panel p-5 space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">Nearest behavioral peers</h2>
                    <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                      Local thief density among 30 closest labelled neighbors:{" "}
                      <strong className="font-mono-code">
                        {(data.nearest_twins.local_thief_density * 100).toFixed(1)}%
                      </strong>
                    </p>
                  </div>
                  <div
                    className="inline-flex rounded-lg border p-0.5 self-start sm:self-auto"
                    style={{ borderColor: "var(--border-subtle)", backgroundColor: "var(--bg-canvas)" }}
                  >
                    <button
                      type="button"
                      onClick={() => setTwinTab("thieves")}
                      aria-pressed={twinTab === "thieves"}
                      className="px-2.5 py-1 rounded-md text-[11px] font-semibold cursor-pointer"
                      style={{
                        backgroundColor: twinTab === "thieves" ? "var(--accent)" : "transparent",
                        color: twinTab === "thieves" ? "#ffffff" : "var(--text-secondary)",
                      }}
                    >
                      Thief Twins ({data.nearest_twins.nearest_thieves.length})
                    </button>
                    <button
                      type="button"
                      onClick={() => setTwinTab("honest")}
                      aria-pressed={twinTab === "honest"}
                      className="px-2.5 py-1 rounded-md text-[11px] font-semibold cursor-pointer"
                      style={{
                        backgroundColor: twinTab === "honest" ? "var(--accent)" : "transparent",
                        color: twinTab === "honest" ? "#ffffff" : "var(--text-secondary)",
                      }}
                    >
                      Honest Peers ({data.nearest_twins.nearest_honest.length})
                    </button>
                  </div>
                </div>
                <div className="space-y-2">
                  {twinList.map((tw) => {
                    const kind = twinTab === "thieves" ? "thief" : "honest";
                    const activeOverlay = twinOverlay?.cons_no === tw.cons_no;
                    return (
                      <div
                        key={tw.cons_no}
                        draggable={true}
                        onDragStart={(e) => startMeterDrag(e, tw.cons_no)}
                        onDragEnd={endMeterDrag}
                        className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg border text-xs table-row-hover cursor-grab active:cursor-grabbing"
                        style={{ borderColor: "var(--border-subtle)" }}
                      >
                        <div>
                          <div className="flex items-center gap-1.5 font-mono-code font-semibold">
                            <GripVertical className="w-3.5 h-3.5 opacity-55 shrink-0" aria-hidden="true" />
                            <span>{tw.cons_no}</span>
                          </div>
                          <div style={{ color: "var(--text-secondary)" }}>
                            Mean {tw.lvl_mean} kWh · Low run {tw.drop_longest_low_run}d · Recovery {tw.drop_recovery_index}
                          </div>
                        </div>
                        <div className="flex items-center gap-2.5">
                          <span
                            className="font-mono-code font-semibold"
                            style={{ color: kind === "thief" ? "var(--signal-high)" : "var(--signal-low)" }}
                          >
                            {(tw.similarity * 100).toFixed(1)}% sim
                          </span>
                          <button
                            type="button"
                            onClick={() => toggleTwinOverlay(tw.cons_no, kind)}
                            disabled={loadingTwinId === tw.cons_no}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-medium cursor-pointer"
                            style={{
                              borderColor: activeOverlay
                                ? kind === "honest"
                                  ? "var(--signal-low)"
                                  : "#8b5cf6"
                                : "var(--border-strong)",
                              color: activeOverlay
                                ? kind === "honest"
                                  ? "var(--signal-low)"
                                  : "#8b5cf6"
                                : "var(--text-secondary)",
                              backgroundColor: activeOverlay
                                ? kind === "honest"
                                  ? "rgba(16, 185, 129, 0.1)"
                                  : "rgba(139, 92, 246, 0.1)"
                                : "transparent",
                            }}
                          >
                            <Layers className="w-3 h-3" aria-hidden="true" />
                            {loadingTwinId === tw.cons_no
                              ? "Loading..."
                              : activeOverlay
                                ? "Hide overlay"
                                : "Overlay curve"}
                          </button>
                          <button
                            type="button"
                            onClick={() => selectMeter(tw.cons_no)}
                            className="font-semibold cursor-pointer hover:underline"
                            style={{ color: "var(--accent)" }}
                          >
                            Open
                          </button>
                        </div>
                      </div>
                    );
                  })}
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
          <section id="section-quality" className="panel p-5 space-y-4 scroll-mt-16">
            <h2 className="text-base font-semibold">Data quality &amp; automated signal notes</h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Missing readings</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{data.quality.missing}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Longest gap</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{data.quality.longest_gap_days}d</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Capped spikes</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{data.quality.capped}</div>
              </div>
              <div className="panel-subtle p-3">
                <div style={{ color: "var(--text-secondary)" }}>Zero days</div>
                <div className="text-lg font-bold font-display mt-0.5 tabular-nums">{data.quality.zero_days}</div>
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

export function MeterInspectorView() {
  return (
    <Suspense fallback={<div className="panel p-8 animate-pulse h-64" />}>
      <InspectorContent />
    </Suspense>
  );
}
