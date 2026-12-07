"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Box, Download, FileSpreadsheet, Search, Upload } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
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

export default function BatchQueuePage() {
  const [scope, setScope] = useState<"val" | "sample_500" | "sample_2000">("val");
  const [topK, setTopK] = useState(100);
  const [recoveredKwh, setRecoveredKwh] = useState(1800);
  const [tariff, setTariff] = useState(5.35);
  const [visitCost, setVisitCost] = useState(2500);
  const [maxBudget, setMaxBudget] = useState(500);

  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [data, setData] = useState<BatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [tierFilter, setTierFilter] = useState<string[]>(["High", "Watchlist", "Low"]);
  const [searchId, setSearchId] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);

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
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSavingId(null);
    }
  };

  const runBatch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = uploadedFile
        ? await api.uploadBatch(uploadedFile, {
            top_k: topK,
            recovered_kwh: recoveredKwh,
            tariff,
            visit_cost: visitCost,
            max_budget: maxBudget,
          })
        : await api.scoreBatch({
            scope,
            top_k: topK,
            recovered_kwh: recoveredKwh,
            tariff,
            visit_cost: visitCost,
            max_budget: maxBudget,
          });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, [uploadedFile, scope, topK, recoveredKwh, tariff, visitCost, maxBudget]);

  useEffect(() => {
    runBatch();
  }, [runBatch]);

  const filteredQueue = useMemo(() => {
    if (!data) return [];
    const q = searchId.trim().toUpperCase();
    return data.queue.filter((row) => {
      if (tierFilter.length > 0 && !tierFilter.includes(row.risk_tier)) return false;
      if (q && !row.cons_no.toUpperCase().includes(q)) return false;
      return true;
    });
  }, [data, tierFilter, searchId]);

  const toggleTier = (tier: string) => {
    setTierFilter((prev) => (prev.includes(tier) ? prev.filter((t) => t !== tier) : [...prev, tier]));
  };

  const downloadCsv = () => {
    if (!filteredQueue.length) return;
    const headers = ["rank", "cons_no", "probability", "risk_tier", "flag", "lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"];
    const lines = [
      headers.join(","),
      ...filteredQueue.map((r) => headers.map((h) => r[h as keyof typeof r] ?? "").join(",")),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `audit_queue_${scope}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Audit Queue &amp; Sonelgaz ROI Optimizer</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Prioritize field crews by calibrated probability, monitor batch drift, and maximize recovered DZD.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/grid-3d"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-sm font-medium"
            style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-strong)", color: "var(--accent)" }}
          >
            <Box className="w-4 h-4" />
            <span>View in 3D Grid</span>
          </Link>
          <select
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
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border text-sm font-medium cursor-pointer"
            style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-strong)" }}
          >
            <Upload className="w-4 h-4" />
            <span>Upload CSV</span>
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
        </div>
      </div>

      {error ? (
        <div className="panel p-4 border-red-500 text-sm" style={{ color: "var(--signal-high)" }}>
          {error}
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
                Top-{data.metrics?.top_k ?? topK} hit rate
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

          {/* Sonelgaz ROI Optimizer */}
          <section className="panel p-5 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold">Sonelgaz audit ROI optimizer</h2>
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
              <div className="space-y-3 text-xs">
                <div>
                  <div className="flex justify-between mb-1">
                    <span>Avg stolen energy recovered / thief</span>
                    <span className="font-mono-code font-semibold">{recoveredKwh} kWh</span>
                  </div>
                  <input
                    type="range"
                    min={500}
                    max={5000}
                    step={100}
                    value={recoveredKwh}
                    onChange={(e) => setRecoveredKwh(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span>Electricity tariff</span>
                    <span className="font-mono-code font-semibold">{tariff.toFixed(2)} DZD/kWh</span>
                  </div>
                  <input
                    type="range"
                    min={2.0}
                    max={12.0}
                    step={0.15}
                    value={tariff}
                    onChange={(e) => setTariff(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span>Field inspection crew cost / visit</span>
                    <span className="font-mono-code font-semibold">{visitCost.toLocaleString()} DZD</span>
                  </div>
                  <input
                    type="range"
                    min={500}
                    max={8000}
                    step={250}
                    value={visitCost}
                    onChange={(e) => setVisitCost(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span>Inspection budget slider (K)</span>
                    <span className="font-mono-code font-semibold">{topK} meters</span>
                  </div>
                  <input
                    type="range"
                    min={20}
                    max={500}
                    step={10}
                    value={topK}
                    onChange={(e) => setTopK(Number(e.target.value))}
                    className="w-full"
                  />
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span>ROI curve max horizon</span>
                    <span className="font-mono-code font-semibold">{maxBudget} visits</span>
                  </div>
                  <input
                    type="range"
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
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
                    <XAxis
                      dataKey="bin_label"
                      tick={{ fontSize: 10, fill: "var(--text-secondary)" }}
                      minTickGap={24}
                      tickLine={false}
                    />
                    <YAxis tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "var(--bg-surface)",
                        border: "1px solid var(--border-strong)",
                        borderRadius: 8,
                        fontSize: 12,
                      }}
                    />
                    <Bar dataKey="count" name="Meters" fill="#1d4ed8" radius={[3, 3, 0, 0]} />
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
                      <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="budget" tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                      <YAxis tick={{ fontSize: 11, fill: "var(--text-secondary)" }} tickLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "var(--bg-surface)",
                          border: "1px solid var(--border-strong)",
                          borderRadius: 8,
                          fontSize: 12,
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="thieves_found"
                        name="Model thieves found"
                        stroke="#1d4ed8"
                        strokeWidth={2.3}
                      />
                      <Line
                        type="monotone"
                        dataKey="random_thieves"
                        name="Random baseline"
                        stroke="#64748b"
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
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold">Prioritized field inspection queue</h2>
                <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
                  Showing {filteredQueue.length} of top {data.queue.length} ranked meters {loading ? "· Refreshing..." : ""}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {(["High", "Watchlist", "Low"] as const).map((tier) => {
                  const active = tierFilter.includes(tier);
                  return (
                    <button
                      key={tier}
                      onClick={() => toggleTier(tier)}
                      className="px-2.5 py-1 rounded-full text-xs font-medium border cursor-pointer"
                      style={{
                        backgroundColor: active ? "var(--accent-soft)" : "transparent",
                        borderColor: active ? "var(--accent)" : "var(--border-strong)",
                        color: active ? "var(--accent)" : "var(--text-secondary)",
                      }}
                    >
                      {tier}
                    </button>
                  );
                })}
                <div className="relative">
                  <Search
                    className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2"
                    style={{ color: "var(--text-muted)" }}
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
                  onClick={downloadCsv}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
                  style={{ borderColor: "var(--border-strong)" }}
                >
                  <Download className="w-3.5 h-3.5" /> CSV
                </button>
                {!uploadedFile ? (
                  <a
                    href={api.batchExportUrl(scope, topK, "xlsx")}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-white"
                    style={{ backgroundColor: "var(--accent)" }}
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" /> Excel (.xlsx)
                  </a>
                ) : null}
              </div>
            </div>

            <div className="overflow-x-auto max-h-[460px]">
              <table className="w-full text-left text-xs">
                <thead
                  className="sticky top-0 border-b"
                  style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
                >
                  <tr style={{ color: "var(--text-secondary)" }}>
                    <th className="py-2.5 pr-3 font-medium">Rank</th>
                    <th className="py-2.5 pr-3 font-medium">Meter ID</th>
                    <th className="py-2.5 pr-3 font-medium">Tier</th>
                    <th className="py-2.5 pr-3 font-medium">Probability</th>
                    {data.has_labels ? <th className="py-2.5 pr-3 font-medium">Flag</th> : null}
                    <th className="py-2.5 pr-3 font-medium">Mean kWh</th>
                    <th className="py-2.5 pr-3 font-medium">Std kWh</th>
                    <th className="py-2.5 pr-3 font-medium">Low run</th>
                    <th className="py-2.5 pr-3 font-medium">Recovery</th>
                    <th className="py-2.5 pr-3 font-medium">Case status</th>
                    <th className="py-2.5 font-medium text-right">Audit</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {filteredQueue.slice(0, 150).map((row) => (
                    <tr key={row.cons_no} className="hover:opacity-90">
                      <td className="py-2 pr-3 font-mono-code">{row.rank}</td>
                      <td className="py-2 pr-3 font-mono-code">{row.cons_no}</td>
                      <td className="py-2 pr-3">
                        <RiskBadge tier={row.risk_tier} />
                      </td>
                      <td className="py-2 pr-3 font-mono-code font-semibold">
                        {(row.probability * 100).toFixed(2)}%
                      </td>
                      {data.has_labels ? (
                        <td className="py-2 pr-3 font-mono-code">{row.flag ?? "-"}</td>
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
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : (
        <div className="panel p-8 animate-pulse h-64" />
      )}
    </div>
  );
}
