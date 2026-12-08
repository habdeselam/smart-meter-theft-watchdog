"use client";

import React, { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { ListOrdered, RefreshCw } from "lucide-react";
import { api, type BatchResponse, type CaseStatus } from "@/lib/api";

const GridDigitalTwin3D = dynamic(
  () => import("@/components/GridDigitalTwin3D").then((mod) => mod.GridDigitalTwin3D),
  {
    ssr: false,
    loading: () => (
      <div className="panel h-[680px] animate-pulse p-6 flex items-center justify-center text-sm" style={{ color: "var(--text-secondary)" }}>
        Loading WebGL2 3D Feeder Digital Twin...
      </div>
    ),
  }
);

export default function Grid3DPage() {
  const [scope, setScope] = useState<"val" | "sample_500" | "sample_2000">("val");
  const [batch, setBatch] = useState<BatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadBatch = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .scoreBatch({
        scope,
        top_k: 100,
        recovered_kwh: 1800,
        tariff: 5.35,
        visit_cost: 2500,
        max_budget: 500,
      })
      .then(setBatch)
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
      .finally(() => setLoading(false));
  }, [scope]);

  useEffect(() => {
    loadBatch();
  }, [loadBatch]);

  const handleCaseUpdated = (consNo: string, status: CaseStatus, notes: string) => {
    setBatch((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        queue: prev.queue.map((row) =>
          row.cons_no === consNo ? { ...row, case_status: status, case_notes: notes } : row
        ),
      };
    });
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">3D Distribution Feeder Digital Twin</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Physically-based urban LV sector showing 48 live ranked meters, pole transformer substation, service drops &amp; crew dispatch path.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <select
            aria-label="3D feeder batch scope"
            value={scope}
            disabled={loading}
            onChange={(e) => setScope(e.target.value as "val" | "sample_500" | "sample_2000")}
            className="px-3 py-2 rounded-lg border text-xs font-medium"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--text-primary)",
            }}
          >
            <option value="val">Validation holdout (val · 4,238)</option>
            <option value="sample_500">Quick sample (500 meters)</option>
            <option value="sample_2000">Quick sample (2,000 meters)</option>
          </select>

          <Link
            href="/queue"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold btn-secondary"
          >
            <ListOrdered className="w-3.5 h-3.5" aria-hidden="true" /> Open Table Queue
          </Link>
        </div>
      </div>

      {error ? (
        <div
          className="panel p-5 flex items-center justify-between gap-3 text-sm"
          style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
        >
          <span>Failed to load grid telemetry: {error}</span>
          <button
            type="button"
            onClick={loadBatch}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      ) : batch ? (
        <div className={`transition-opacity duration-150 ${loading ? "opacity-75" : "opacity-100"}`}>
          <GridDigitalTwin3D queue={batch.queue} onCaseUpdated={handleCaseUpdated} />
        </div>
      ) : (
        <div className="panel h-[680px] animate-pulse p-6" />
      )}
    </div>
  );
}
