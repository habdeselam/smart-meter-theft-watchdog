"use client";

import React, { useEffect, useState } from "react";
import { Upload } from "lucide-react";
import { api, type DriftResponse, type OverviewPayload } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";

const DRIFT_SCENARIOS = [
  { key: "normal", label: "Healthy validation sample" },
  { key: "heatwave_drop", label: "Heatwave / consumption drop (-65%)" },
  { key: "sensor_outage", label: "Smart-meter telemetry outage (+45% gaps)" },
  { key: "commercial_surge", label: "Commercial load expansion (2.8x peak)" },
];

export default function ModelAndDriftLabPage() {
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [scenario, setScenario] = useState("normal");
  const [drift, setDrift] = useState<DriftResponse | null>(null);
  const [driftLoading, setDriftLoading] = useState(false);

  useEffect(() => {
    api.overview().then(setOverview).catch(() => {});
  }, []);

  useEffect(() => {
    setDriftLoading(true);
    api
      .analyzeDrift(scenario)
      .then(setDrift)
      .finally(() => setDriftLoading(false));
  }, [scenario]);

  const handleUploadDrift = async (file: File) => {
    setDriftLoading(true);
    try {
      const res = await api.analyzeDrift("upload", file);
      setDrift(res);
    } finally {
      setDriftLoading(false);
    }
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
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold">Production data-drift monitor (PSI + two-sample KS)</h2>
            <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
              {drift?.source || "Comparing incoming batch against 2,000-meter training reference"}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="px-3 py-2 rounded-lg border text-xs font-medium"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-strong)",
                color: "var(--text-primary)",
              }}
            >
              {DRIFT_SCENARIOS.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.label}
                </option>
              ))}
            </select>

            <label
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-medium cursor-pointer"
              style={{ borderColor: "var(--border-strong)" }}
            >
              <Upload className="w-3.5 h-3.5" /> Test custom CSV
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

        {drift ? (
          <>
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
                  {driftLoading ? "..." : drift.max_psi.toFixed(4)}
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
                    <th className="py-2 font-medium">Batch mean</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                  {drift.drifted_features.map((f) => (
                    <tr key={f.feature}>
                      <td className="py-2 pr-3 font-medium">{f.label}</td>
                      <td className="py-2 pr-3">
                        <RiskBadge tier={f.status} />
                      </td>
                      <td className="py-2 pr-3 font-mono-code font-semibold">{f.psi.toFixed(4)}</td>
                      <td className="py-2 pr-3 font-mono-code">{f.ks_stat.toFixed(4)}</td>
                      <td className="py-2 pr-3 font-mono-code">{f.ks_pvalue}</td>
                      <td className="py-2 pr-3 tabular-nums">{f.ref_mean}</td>
                      <td className="py-2 tabular-nums">{f.batch_mean}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </section>

      {/* 12-Model Leaderboard */}
      <section className="panel p-5 space-y-3">
        <div>
          <h2 className="text-base font-semibold">v3 Classical ML leaderboard (5-fold CV &amp; validation)</h2>
          <p className="text-xs" style={{ color: "var(--text-secondary)" }}>
            Winner selected strictly by 5-fold OOF CV average precision on 2,716 active labelled meters.
          </p>
        </div>
        {overview ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
                <tr>
                  <th className="py-2 pr-3 font-medium">Model</th>
                  <th className="py-2 pr-3 font-medium">Feats</th>
                  <th className="py-2 pr-3 font-medium">CV OOF AP</th>
                  <th className="py-2 pr-3 font-medium">CV Mean</th>
                  <th className="py-2 pr-3 font-medium">Val AP</th>
                  <th className="py-2 pr-3 font-medium">Val Top-100</th>
                  <th className="py-2 pr-3 font-medium">Val ROC</th>
                  <th className="py-2 pr-3 font-medium">ECE</th>
                  <th className="py-2 font-medium">Vac FA@High</th>
                </tr>
              </thead>
              <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
                {overview.leaderboard_v3.map((row) => (
                  <tr key={String(row.model)}>
                    <td className="py-2 pr-3 font-mono-code font-semibold">{String(row.model)}</td>
                    <td className="py-2 pr-3 font-mono-code">{String(row.n_features)}</td>
                    <td className="py-2 pr-3 font-mono-code">{Number(row.cv_ap_oof).toFixed(4)}</td>
                    <td className="py-2 pr-3 font-mono-code">{Number(row.cv_ap_mean).toFixed(4)}</td>
                    <td className="py-2 pr-3 font-mono-code font-semibold" style={{ color: "var(--accent)" }}>
                      {Number(row.val_ap).toFixed(4)}
                    </td>
                    <td className="py-2 pr-3 font-mono-code">
                      {(Number(row.val_top100_hits) * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-3 font-mono-code">{Number(row.val_roc_auc).toFixed(4)}</td>
                    <td className="py-2 pr-3 font-mono-code">{Number(row.val_ece).toFixed(4)}</td>
                    <td className="py-2 font-mono-code">{Number(row.vac_fa_high_pct).toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </section>
    </div>
  );
}
