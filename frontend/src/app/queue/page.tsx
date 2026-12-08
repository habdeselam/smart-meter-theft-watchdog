"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Box,
  ChevronLeft,
  ChevronRight,
  Download,
  FileSpreadsheet,
  RefreshCw,
  Search,
  Upload,
  X,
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
import { api, type BatchResponse, type CaseStatus } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { RoiChart } from "@/components/RoiChart";
import { useToast } from "@/components/ToastProvider";
import {
  CHART_AXIS_TICK,
  CHART_COLORS,
  CHART_GRID_STROKE,
  CHART_TOOLTIP_CONTENT_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
} from "@/lib/chartTheme";

type SortKey =
  | "rank"
  | "probability"
  | "lvl_mean"
  | "lvl_std"
  | "drop_longest_low_run"
  | "drop_recovery_index"
  | "case_status";

export default function BatchQueuePage() {
  const toast = useToast();
  const [scope, setScope] = useState<"val" | "sample_500" | "sample_2000">("val");
  const [topK, setTopK] = useState(100);
  const [recoveredKwh, setRecoveredKwh] = useState(1800);
  const [tariff, setTariff] = useState(5.35);
  const [visitCost, setVisitCost] = useState(2500);
  const [maxBudget, setMaxBudget] = useState(500);

  const [debouncedParams, setDebouncedParams] = useState({
    top_k: 100,
    recovered_kwh: 1800,
    tariff: 5.35,
    visit_cost: 2500,
    max_budget: 500,
  });

  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [data, setData] = useState<BatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [tierFilter, setTierFilter] = useState<string[]>(["High", "Watchlist", "Low"]);
  const [statusFilter, setStatusFilter] = useState<"all" | CaseStatus>("all");
  const [searchId, setSearchId] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("rank");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);

  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [savingId, setSavingId] = useState<string | null>(null);
  const [bulkSaving, setBulkSaving] = useState(false);

  const reqIdRef = useRef(0);

  // Debounce ROI/budget slider changes to prevent API request storms
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedParams({
        top_k: topK,
        recovered_kwh: recoveredKwh,
        tariff,
        visit_cost: visitCost,
        max_budget: maxBudget,
      });
    }, 260);
    return () => window.clearTimeout(timer);
  }, [topK, recoveredKwh, tariff, visitCost, maxBudget]);

  const runBatch = useCallback(async () => {
    const reqId = ++reqIdRef.current;
    setLoading(true);
    setError(null);
    try {
      const res = uploadedFile
        ? await api.uploadBatch(uploadedFile, debouncedParams)
        : await api.scoreBatch({
            scope,
            ...debouncedParams,
          });
      if (reqId === reqIdRef.current) {
        setData(res);
      }
    } catch (err) {
      if (reqId === reqIdRef.current) {
        setError(err instanceof Error ? err.message : String(err));
      }
    } finally {
      if (reqId === reqIdRef.current) {
        setLoading(false);
      }
    }
  }, [uploadedFile, scope, debouncedParams]);

  useEffect(() => {
    runBatch();
  }, [runBatch]);

  // Reset pagination & selection when filters/sort/scope change
  useEffect(() => {
    setPage(1);
  }, [tierFilter, statusFilter, searchId, sortKey, sortDir, pageSize, scope, uploadedFile]);

  const updateRowCaseStatus = async (consNo: string, nextStatus: CaseStatus, existingNotes: string) => {
    setSavingId(consNo);
    try {
      await api.upsertCase(consNo, nextStatus, existingNotes);
      setData((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          queue: prev.queue.map((row) =>
            row.cons_no === consNo ? { ...row, case_status: nextStatus } : row
          ),
        };
      });
      toast.success(`Updated ${consNo.slice(0, 10)}... to ${nextStatus.replace("_", " ")}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
      toast.error(`Failed to update case: ${msg}`);
    } finally {
      setSavingId(null);
    }
  };

  const handleBulkStatus = async (nextStatus: CaseStatus) => {
    if (!data || selectedIds.size === 0) return;
    setBulkSaving(true);
    const ids = Array.from(selectedIds);
    const notesLookup = new Map(data.queue.map((r) => [r.cons_no, r.case_notes || ""]));
    try {
      await Promise.all(ids.map((cid) => api.upsertCase(cid, nextStatus, notesLookup.get(cid) || "")));
      setData((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          queue: prev.queue.map((row) =>
            selectedIds.has(row.cons_no) ? { ...row, case_status: nextStatus } : row
          ),
        };
      });
      toast.success(`Updated ${ids.length} cases to ${nextStatus.replace("_", " ")}`);
      setSelectedIds(new Set());
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      toast.error(`Bulk update failed: ${msg}`);
    } finally {
      setBulkSaving(false);
    }
  };

  const tierCountMap = useMemo(() => {
    const map: Record<string, number> = { High: 0, Watchlist: 0, Low: 0 };
    if (!data) return map;
    for (const tc of data.tier_counts) {
      if (tc.tier in map) map[tc.tier] = tc.count;
    }
    return map;
  }, [data]);

  const filteredQueue = useMemo(() => {
    if (!data) return [];
    const q = searchId.trim().toUpperCase();
    const filtered = data.queue.filter((row) => {
      if (tierFilter.length > 0 && !tierFilter.includes(row.risk_tier)) return false;
      if (statusFilter !== "all" && (row.case_status || "queued") !== statusFilter) return false;
      if (q && !row.cons_no.toUpperCase().includes(q)) return false;
      return true;
    });
    const sorted = [...filtered].sort((a, b) => {
      let cmp = 0;
      if (sortKey === "case_status") {
        cmp = (a.case_status || "queued").localeCompare(b.case_status || "queued");
      } else {
        cmp = (a[sortKey] as number) - (b[sortKey] as number);
      }
      return sortDir === "asc" ? cmp : -cmp;
    });
    return sorted;
  }, [data, tierFilter, statusFilter, searchId, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filteredQueue.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const pageStart = (safePage - 1) * pageSize;
  const pageRows = useMemo(
    () => filteredQueue.slice(pageStart, pageStart + pageSize),
    [filteredQueue, pageStart, pageSize]
  );

  const allPageSelected = pageRows.length > 0 && pageRows.every((r) => selectedIds.has(r.cons_no));

  const toggleSelectPage = () => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (allPageSelected) {
        pageRows.forEach((r) => next.delete(r.cons_no));
      } else {
        pageRows.forEach((r) => next.add(r.cons_no));
      }
      return next;
    });
  };

  const toggleRowSelection = (consNo: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(consNo)) next.delete(consNo);
      else next.add(consNo);
      return next;
    });
  };

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir(key === "rank" ? "asc" : "desc");
    }
  };

  const toggleTier = (tier: string) => {
    setTierFilter((prev) => (prev.includes(tier) ? prev.filter((t) => t !== tier) : [...prev, tier]));
  };

  const resetFilters = () => {
    setTierFilter(["High", "Watchlist", "Low"]);
    setStatusFilter("all");
    setSearchId("");
    setSortKey("rank");
    setSortDir("asc");
  };

  const downloadCsv = () => {
    if (!filteredQueue.length) return;
    const headers = [
      "rank",
      "cons_no",
      "probability",
      "risk_tier",
      "case_status",
      "flag",
      "lvl_mean",
      "lvl_std",
      "drop_longest_low_run",
      "drop_recovery_index",
    ];
    const lines = [
      headers.join(","),
      ...filteredQueue.map((r) => headers.map((h) => r[h as keyof typeof r] ?? "").join(",")),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `audit_queue_${uploadedFile ? "upload" : scope}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success(`Exported ${filteredQueue.length} ranked meters to CSV`);
  };

  const handleFileDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.toLowerCase().endsWith(".csv")) {
      setUploadedFile(file);
    } else if (file) {
      toast.error("Please drop a .csv smart-meter file");
    }
  };

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <ArrowUpDown className="w-3 h-3 opacity-45" aria-hidden="true" />;
    return sortDir === "asc" ? (
      <ArrowUp className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    ) : (
      <ArrowDown className="w-3 h-3" style={{ color: "var(--accent)" }} aria-hidden="true" />
    );
  };

  const scorableTotal = Math.max(1, tierCountMap.High + tierCountMap.Watchlist + tierCountMap.Low);

  return (
    <div
      className="space-y-6"
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleFileDrop}
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Audit Queue &amp; Utility ROI Optimizer</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Prioritize field crews by calibrated probability, monitor batch drift, and maximize recovered DZD.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/grid-3d"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium btn-secondary"
            style={{ color: "var(--accent)" }}
          >
            <Box className="w-4 h-4" aria-hidden="true" />
            <span>View in 3D Grid</span>
          </Link>
          <select
            aria-label="Batch scoring scope"
            value={uploadedFile ? "upload" : scope}
            onChange={(e) => {
              const v = e.target.value;
              if (v !== "upload") {
                setUploadedFile(null);
                setScope(v as "val" | "sample_500" | "sample_2000");
              }
            }}
            className="px-3 py-2 rounded-lg border text-sm font-medium"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--text-primary)",
            }}
          >
            <option value="val">Validation holdout (val · 4,238)</option>
            <option value="sample_500">Quick sample (500 meters)</option>
            <option value="sample_2000">Quick sample (2,000 meters)</option>
            {uploadedFile ? <option value="upload">Uploaded: {uploadedFile.name}</option> : null}
          </select>

          <label
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium cursor-pointer btn-secondary"
            style={{
              borderColor: isDragging ? "var(--accent)" : undefined,
              backgroundColor: isDragging ? "var(--accent-soft)" : undefined,
            }}
          >
            <Upload className="w-4 h-4" aria-hidden="true" />
            <span>{isDragging ? "Drop CSV here" : "Upload CSV"}</span>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) setUploadedFile(file);
              }}
            />
          </label>
          <a
            href={api.sampleCsvUrl("batch")}
            download="sample_batch_25_meters.csv"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium btn-secondary"
          >
            <Download className="w-4 h-4" aria-hidden="true" />
            <span>Sample batch CSV</span>
          </a>
        </div>
      </div>

      {uploadedFile ? (
        <div
          className="panel-subtle px-3.5 py-2 flex items-center justify-between gap-2 text-xs"
          style={{ borderColor: "var(--accent)" }}
        >
          <span>
            Active uploaded batch: <strong className="font-mono-code">{uploadedFile.name}</strong> (
            {(uploadedFile.size / 1024).toFixed(1)} KB)
          </span>
          <button
            type="button"
            onClick={() => setUploadedFile(null)}
            className="inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-semibold cursor-pointer btn-secondary"
          >
            <X className="w-3 h-3" /> Clear upload
          </button>
        </div>
      ) : null}

      {error ? (
        <div className="panel p-4 flex items-center justify-between gap-3 text-sm" style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}>
          <span>{error}</span>
          <button
            type="button"
            onClick={runBatch}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      ) : null}

      {data ? (
        <>
          {/* Batch summary + Drift badge */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="panel p-4">
              <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Active scorable meters
              </div>
              <div className="text-2xl font-bold font-display tabular-nums mt-1">
                {data.active_count.toLocaleString()}
              </div>
              <div className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                {data.inactive_count} all-zero excluded
              </div>
            </div>

            <div className="panel p-4">
              <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Top-{data.metrics?.top_k ?? debouncedParams.top_k} hit rate
              </div>
              <div className="text-2xl font-bold font-display tabular-nums mt-1">
                {data.metrics ? `${(data.metrics.top_k_rate * 100).toFixed(1)}%` : "Unlabelled"}
              </div>
              <div className="text-xs mt-1 font-medium" style={{ color: "var(--signal-low)" }}>
                {data.metrics
                  ? `${data.metrics.top_k_hits}/${data.metrics.top_k} thieves (${data.metrics.lift_top_k}x lift)`
                  : "No FLAG column in upload"}
              </div>
            </div>

            <div className="panel p-4">
              <div className="text-xs" style={{ color: "var(--text-secondary)" }}>
                Optimal profit budget (K*)
              </div>
              <div className="text-2xl font-bold font-display tabular-nums mt-1">
                {data.roi.optimal_k} inspections
              </div>
              <div className="text-xs mt-1 font-medium" style={{ color: "var(--signal-low)" }}>
                +{data.roi.expected_net_profit_dzd.toLocaleString()} DZD net ({data.roi.roi_pct}% ROI)
              </div>
            </div>

            <div className="panel p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Batch data-drift check
                </span>
                <RiskBadge tier={data.drift.overall_status} />
              </div>
              <div className="text-2xl font-bold font-display tabular-nums mt-1">
                max PSI {data.drift.max_psi.toFixed(3)}
              </div>
              <div className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                mean PSI {data.drift.mean_psi.toFixed(4)} · {data.drift.n_severe} severe
              </div>
            </div>
          </div>

          {/* Utility ROI Optimizer */}
          <section className="panel p-5 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold">Utility audit ROI optimizer</h2>
                  {loading ? (
                    <span
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium"
                      style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                    >
                      <RefreshCw className="w-3 h-3 animate-spin" /> Recalculating...
                    </span>
                  ) : null}
                </div>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Breakeven theft probability:{" "}
                  <span className="font-mono-code font-semibold">
                    {(data.roi.breakeven_probability * 100).toFixed(1)}%
                  </span>{" "}
                  (Revenue/thief {data.roi.revenue_per_thief_dzd.toLocaleString()} DZD vs Visit cost{" "}
                  {visitCost.toLocaleString()} DZD)
                </p>
              </div>
              <div className="text-sm font-medium tabular-nums">
                Cutoff at K*:{" "}
                <span className="font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                  p &gt;= {(data.roi.optimal_threshold * 100).toFixed(1)}%
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-center">
              <div className="space-y-3.5 text-xs">
                <div>
                  <div className="flex justify-between mb-1.5">
                    <span>Avg stolen energy recovered / thief</span>
                    <span className="font-mono-code font-semibold">{recoveredKwh} kWh</span>
                  </div>
                  <input
                    type="range"
                    aria-label="Average stolen energy recovered per thief"
                    min={500}
                    max={5000}
                    step={100}
                    value={recoveredKwh}
                    onChange={(e) => setRecoveredKwh(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1.5">
                    <span>Electricity tariff</span>
                    <span className="font-mono-code font-semibold">{tariff.toFixed(2)} DZD/kWh</span>
                  </div>
                  <input
                    type="range"
                    aria-label="Electricity tariff in DZD per kWh"
                    min={2.0}
                    max={12.0}
                    step={0.15}
                    value={tariff}
                    onChange={(e) => setTariff(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1.5">
                    <span>Field inspection crew cost / visit</span>
                    <span className="font-mono-code font-semibold">{visitCost.toLocaleString()} DZD</span>
                  </div>
                  <input
                    type="range"
                    aria-label="Field inspection crew cost per visit"
                    min={500}
                    max={8000}
                    step={250}
                    value={visitCost}
                    onChange={(e) => setVisitCost(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1.5">
                    <span>Inspection budget slider (K)</span>
                    <span className="font-mono-code font-semibold">{topK} meters</span>
                  </div>
                  <input
                    type="range"
                    aria-label="Inspection budget K"
                    min={20}
                    max={500}
                    step={10}
                    value={topK}
                    onChange={(e) => setTopK(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1.5">
                    <span>ROI curve max horizon</span>
                    <span className="font-mono-code font-semibold">{maxBudget} visits</span>
                  </div>
                  <input
                    type="range"
                    aria-label="ROI curve max horizon"
                    min={100}
                    max={1000}
                    step={50}
                    value={maxBudget}
                    onChange={(e) => setMaxBudget(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
              </div>

              <div className="lg:col-span-2">
                <RoiChart roi={data.roi} />
              </div>
            </div>
          </section>

          {/* Lift & Histogram */}
          <section className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="panel p-5">
              <h2 className="text-base font-semibold mb-1">Probability distribution</h2>
              <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
                Active meters grouped by predicted theft probability
              </p>
              <div className="w-full h-[230px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.histogram} margin={{ top: 6, right: 12, left: 0, bottom: 4 }}>
                    <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="bin_label" tick={CHART_AXIS_TICK} minTickGap={24} tickLine={false} />
                    <YAxis tick={CHART_AXIS_TICK} tickLine={false} />
                    <Tooltip
                      contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                      labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                      itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                    />
                    <Bar dataKey="count" name="Meters" fill={CHART_COLORS.primary} radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel p-5">
              <h2 className="text-base font-semibold mb-1">Audit efficiency lift curve</h2>
              <p className="text-xs mb-3" style={{ color: "var(--text-secondary)" }}>
                Thieves uncovered per inspection budget K vs. random checks
              </p>
              {data.lift_curve.length > 0 ? (
                <div className="w-full h-[230px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.lift_curve} margin={{ top: 6, right: 12, left: 0, bottom: 4 }}>
                      <CartesianGrid stroke={CHART_GRID_STROKE} strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="budget" tick={CHART_AXIS_TICK} tickLine={false} />
                      <YAxis tick={CHART_AXIS_TICK} tickLine={false} />
                      <Tooltip
                        contentStyle={CHART_TOOLTIP_CONTENT_STYLE}
                        labelStyle={CHART_TOOLTIP_LABEL_STYLE}
                        itemStyle={CHART_TOOLTIP_ITEM_STYLE}
                        labelFormatter={(v) => `Top-${v} inspections`}
                      />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Line
                        type="monotone"
                        dataKey="thieves_found"
                        name="Model thieves found"
                        stroke={CHART_COLORS.primary}
                        strokeWidth={2.3}
                      />
                      <Line
                        type="monotone"
                        dataKey="random_thieves"
                        name="Random baseline"
                        stroke={CHART_COLORS.muted}
                        strokeWidth={1.7}
                        strokeDasharray="4 3"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-[230px] flex items-center justify-center text-sm" style={{ color: "var(--text-secondary)" }}>
                  Upload includes no FLAG column for lift validation.
                </div>
              )}
            </div>
          </section>

          {/* Priority queue table */}
          <section className="panel p-5 space-y-4">
            {/* Risk tier proportion bar */}
            <div className="space-y-1.5">
              <div className="h-2 w-full rounded-full overflow-hidden flex" style={{ backgroundColor: "var(--bg-subtle)" }}>
                <div
                  style={{ width: `${(tierCountMap.High / scorableTotal) * 100}%`, backgroundColor: CHART_COLORS.red }}
                  title={`High: ${tierCountMap.High.toLocaleString()}`}
                />
                <div
                  style={{ width: `${(tierCountMap.Watchlist / scorableTotal) * 100}%`, backgroundColor: CHART_COLORS.amber }}
                  title={`Watchlist: ${tierCountMap.Watchlist.toLocaleString()}`}
                />
                <div
                  style={{ width: `${(tierCountMap.Low / scorableTotal) * 100}%`, backgroundColor: CHART_COLORS.emerald }}
                  title={`Low: ${tierCountMap.Low.toLocaleString()}`}
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]" style={{ color: "var(--text-muted)" }}>
                <span>
                  Batch risk split: {tierCountMap.High.toLocaleString()} High · {tierCountMap.Watchlist.toLocaleString()} Watchlist ·{" "}
                  {tierCountMap.Low.toLocaleString()} Low
                </span>
                <span>Top {data.queue.length} ranked meters queued</span>
              </div>
            </div>

            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold">Prioritized field inspection queue</h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  {filteredQueue.length === 0
                    ? "0 matching meters"
                    : `Showing ${pageStart + 1}–${Math.min(pageStart + pageSize, filteredQueue.length)} of ${filteredQueue.length} matching meters`}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {(["High", "Watchlist", "Low"] as const).map((tier) => {
                  const active = tierFilter.includes(tier);
                  return (
                    <button
                      key={tier}
                      type="button"
                      onClick={() => toggleTier(tier)}
                      className="px-2.5 py-1 rounded-full text-xs font-medium border cursor-pointer"
                      style={{
                        backgroundColor: active ? "var(--accent-soft)" : "transparent",
                        borderColor: active ? "var(--accent)" : "var(--border-strong)",
                        color: active ? "var(--accent)" : "var(--text-secondary)",
                      }}
                    >
                      {tier} ({tierCountMap[tier]?.toLocaleString() ?? 0})
                    </button>
                  );
                })}
                <select
                  aria-label="Filter by case status"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as "all" | CaseStatus)}
                  className="px-2.5 py-1.5 text-xs rounded-lg border font-medium"
                  style={{
                    backgroundColor: "var(--bg-canvas)",
                    borderColor: "var(--border-strong)",
                    color: "var(--text-primary)",
                  }}
                >
                  <option value="all">All case statuses</option>
                  <option value="queued">Queued</option>
                  <option value="dispatched">Dispatched</option>
                  <option value="confirmed_theft">Confirmed Theft</option>
                  <option value="false_alarm">False Alarm</option>
                </select>
                <div className="relative">
                  <Search
                    className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2"
                    style={{ color: "var(--text-muted)" }}
                    aria-hidden="true"
                  />
                  <input
                    type="text"
                    value={searchId}
                    onChange={(e) => setSearchId(e.target.value)}
                    placeholder="Filter CONS_NO..."
                    className="pl-8 pr-3 py-1.5 text-xs rounded-lg border font-mono-code"
                    style={{
                      backgroundColor: "var(--bg-canvas)",
                      borderColor: "var(--border-strong)",
                      color: "var(--text-primary)",
                    }}
                  />
                </div>
                <button
                  type="button"
                  onClick={downloadCsv}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
                >
                  <Download className="w-3.5 h-3.5" aria-hidden="true" /> CSV
                </button>
                {!uploadedFile ? (
                  <a
                    href={api.batchExportUrl(scope, topK, "xlsx")}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold btn-primary"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" aria-hidden="true" /> Excel (.xlsx)
                  </a>
                ) : null}
              </div>
            </div>

            {/* Bulk Action Bar */}
            {selectedIds.size > 0 ? (
              <div
                className="panel-subtle px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs"
                style={{ borderColor: "var(--accent)", backgroundColor: "var(--accent-soft)" }}
              >
                <span className="font-semibold" style={{ color: "var(--accent)" }}>
                  {selectedIds.size} meter{selectedIds.size > 1 ? "s" : ""} selected
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={bulkSaving}
                    onClick={() => handleBulkStatus("dispatched")}
                    className="px-2.5 py-1 rounded-md font-semibold cursor-pointer btn-primary"
                  >
                    Mark Dispatched
                  </button>
                  <button
                    type="button"
                    disabled={bulkSaving}
                    onClick={() => handleBulkStatus("confirmed_theft")}
                    className="px-2.5 py-1 rounded-md font-semibold border cursor-pointer btn-secondary"
                    style={{ color: "var(--signal-high)" }}
                  >
                    Confirm Theft
                  </button>
                  <button
                    type="button"
                    disabled={bulkSaving}
                    onClick={() => handleBulkStatus("false_alarm")}
                    className="px-2.5 py-1 rounded-md font-semibold border cursor-pointer btn-secondary"
                    style={{ color: "var(--signal-low)" }}
                  >
                    Mark False Alarm
                  </button>
                  <button
                    type="button"
                    disabled={bulkSaving}
                    onClick={() => setSelectedIds(new Set())}
                    className="px-2 py-1 rounded-md font-medium cursor-pointer"
                    style={{ color: "var(--text-secondary)" }}
                  >
                    Clear
                  </button>
                </div>
              </div>
            ) : null}

            <div className="overflow-x-auto max-h-[520px]">
              <table className="w-full text-left text-xs">
                <thead
                  className="sticky top-0 border-b z-[1]"
                  style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
                >
                  <tr style={{ color: "var(--text-secondary)" }}>
                    <th className="py-2.5 pr-2.5 w-8">
                      <input
                        type="checkbox"
                        aria-label="Select all meters on current page"
                        checked={allPageSelected}
                        onChange={toggleSelectPage}
                        className="cursor-pointer accent-blue-600"
                      />
                    </th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("rank")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Rank <SortIcon col="rank" />
                      </button>
                    </th>
                    <th className="py-2.5 pr-3 font-medium">Meter ID</th>
                    <th className="py-2.5 pr-3 font-medium">Tier</th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("probability")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Probability <SortIcon col="probability" />
                      </button>
                    </th>
                    {data.has_labels ? <th className="py-2.5 pr-3 font-medium">Flag</th> : null}
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("lvl_mean")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Mean kWh <SortIcon col="lvl_mean" />
                      </button>
                    </th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("lvl_std")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Std kWh <SortIcon col="lvl_std" />
                      </button>
                    </th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("drop_longest_low_run")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Low run <SortIcon col="drop_longest_low_run" />
                      </button>
                    </th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("drop_recovery_index")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Recovery <SortIcon col="drop_recovery_index" />
                      </button>
                    </th>
                    <th className="py-2.5 pr-3 font-medium">
                      <button type="button" onClick={() => handleSort("case_status")} className="inline-flex items-center gap-1 cursor-pointer hover:underline">
                        Case status <SortIcon col="case_status" />
                      </button>
                    </th>
                    <th className="py-2.5 font-medium text-right">Audit</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {pageRows.length === 0 ? (
                    <tr>
                      <td colSpan={data.has_labels ? 12 : 11} className="py-10 text-center text-xs" style={{ color: "var(--text-secondary)" }}>
                        <div className="space-y-2">
                          <div>No meters match the current tier, status, or ID filters.</div>
                          <button
                            type="button"
                            onClick={resetFilters}
                            className="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
                          >
                            Reset filters
                          </button>
                        </div>
                      </td>
                    </tr>
                  ) : (
                    pageRows.map((row) => {
                      const barColor =
                        row.risk_tier === "High"
                          ? "var(--signal-high)"
                          : row.risk_tier === "Watchlist"
                            ? "var(--signal-watch)"
                            : "var(--signal-low)";
                      return (
                        <tr key={row.cons_no} className="table-row-hover">
                          <td className="py-2 pr-2.5">
                            <input
                              type="checkbox"
                              aria-label={`Select meter ${row.cons_no}`}
                              checked={selectedIds.has(row.cons_no)}
                              onChange={() => toggleRowSelection(row.cons_no)}
                              className="cursor-pointer accent-blue-600"
                            />
                          </td>
                          <td className="py-2 pr-3 font-mono-code">{row.rank}</td>
                          <td className="py-2 pr-3 font-mono-code font-medium">{row.cons_no}</td>
                          <td className="py-2 pr-3">
                            <RiskBadge tier={row.risk_tier} />
                          </td>
                          <td className="py-2 pr-3">
                            <div className="flex items-center gap-2">
                              <span className="font-mono-code font-semibold tabular-nums w-13">
                                {(row.probability * 100).toFixed(2)}%
                              </span>
                              <div className="w-14 h-1.5 rounded-full overflow-hidden hidden sm:block" style={{ backgroundColor: "var(--bg-subtle)" }}>
                                <div
                                  className="h-full rounded-full"
                                  style={{ width: `${Math.min(100, row.probability * 100)}%`, backgroundColor: barColor }}
                                />
                              </div>
                            </div>
                          </td>
                          {data.has_labels ? (
                            <td className="py-2 pr-3">
                              {row.flag === 1 ? (
                                <span
                                  className="px-2 py-0.5 rounded-full text-[10px] font-semibold"
                                  style={{ backgroundColor: "rgba(220,38,38,0.12)", color: "var(--signal-high)" }}
                                >
                                  Theft
                                </span>
                              ) : row.flag === 0 ? (
                                <span
                                  className="px-2 py-0.5 rounded-full text-[10px] font-semibold"
                                  style={{ backgroundColor: "rgba(5,150,105,0.12)", color: "var(--signal-low)" }}
                                >
                                  Honest
                                </span>
                              ) : (
                                "-"
                              )}
                            </td>
                          ) : null}
                          <td className="py-2 pr-3 tabular-nums">{row.lvl_mean.toFixed(2)}</td>
                          <td className="py-2 pr-3 tabular-nums">{row.lvl_std.toFixed(2)}</td>
                          <td className="py-2 pr-3 tabular-nums">{row.drop_longest_low_run}d</td>
                          <td className="py-2 pr-3 tabular-nums">{row.drop_recovery_index.toFixed(2)}</td>
                          <td className="py-2 pr-3">
                            <select
                              aria-label={`Case status for ${row.cons_no}`}
                              value={row.case_status || "queued"}
                              disabled={savingId === row.cons_no}
                              onChange={(e) =>
                                updateRowCaseStatus(row.cons_no, e.target.value as CaseStatus, row.case_notes || "")
                              }
                              className="px-2 py-1 rounded border text-[11px] font-medium"
                              style={{
                                backgroundColor: "var(--bg-canvas)",
                                borderColor: "var(--border-strong)",
                                color: "var(--text-primary)",
                              }}
                            >
                              <option value="queued">Queued</option>
                              <option value="dispatched">Dispatched</option>
                              <option value="confirmed_theft">Confirmed Theft</option>
                              <option value="false_alarm">False Alarm</option>
                            </select>
                          </td>
                          <td className="py-2 text-right">
                            <Link
                              href={`/inspector?id=${encodeURIComponent(row.cons_no)}`}
                              className="font-semibold hover:underline"
                              style={{ color: "var(--accent)" }}
                            >
                              Inspect
                            </Link>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination Footer */}
            {filteredQueue.length > 0 ? (
              <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t text-xs" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex items-center gap-2" style={{ color: "var(--text-secondary)" }}>
                  <span>Rows per page:</span>
                  <select
                    aria-label="Rows per page"
                    value={pageSize}
                    onChange={(e) => setPageSize(Number(e.target.value))}
                    className="px-2 py-1 rounded border font-mono-code"
                    style={{ backgroundColor: "var(--bg-canvas)", borderColor: "var(--border-strong)" }}
                  >
                    <option value={25}>25</option>
                    <option value={50}>50</option>
                    <option value={100}>100</option>
                  </select>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono-code tabular-nums" style={{ color: "var(--text-secondary)" }}>
                    Page {safePage} / {totalPages}
                  </span>
                  <button
                    type="button"
                    disabled={safePage <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border font-medium cursor-pointer btn-secondary"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" /> Prev
                  </button>
                  <button
                    type="button"
                    disabled={safePage >= totalPages}
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border font-medium cursor-pointer btn-secondary"
                  >
                    Next <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ) : null}
          </section>
        </>
      ) : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[0, 1, 2, 3].map((i) => (
              <div key={i} className="panel p-4 animate-pulse h-24" />
            ))}
          </div>
          <div className="panel p-5 animate-pulse h-80" />
          <div className="panel p-5 animate-pulse h-64" />
        </div>
      )}
    </div>
  );
}
