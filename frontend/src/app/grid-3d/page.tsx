"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { ListOrdered } from "lucide-react";
import { api, type BatchResponse, type CaseStatus } from "@/lib/api";

const GridDigitalTwin3D = dynamic(
  () => import("@/components/GridDigitalTwin3D").then((mod) => mod.GridDigitalTwin3D),
  {
    ssr: false,
    loading: () => <div className="panel h-[680px] animate-pulse p-6 flex items-center justify-center text-sm">Loading WebGL2 3D Feeder Digital Twin...</div>,
  }
);

export default function Grid3DPage() {
  const [batch, setBatch] = useState<BatchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .scoreBatch({
        scope: "val",
        top_k: 100,
        recovered_kwh: 1800,
        tariff: 5.35,
        visit_cost: 2500,
        max_budget: 500,
      })
      .then(setBatch)
      .catch((err) => setError(err instanceof Error ? err.message : String(err)));
  }, []);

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
            Physically-based urban LV sector showing 48 live validation-ranked meters, pole transformer substation, service drops &amp; crew dispatch path.
          </p>
        </div>

        <Link
          href="/queue"
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-semibold shrink-0"
          style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-strong)" }}
        >
          <ListOrdered className="w-3.5 h-3.5" /> Open Table Queue
        </Link>
      </div>

      {error ? (
        <div className="panel p-5 text-sm" style={{ color: "var(--signal-high)" }}>
          Failed to load grid telemetry: {error}
        </div>
      ) : batch ? (
        <GridDigitalTwin3D queue={batch.queue} onCaseUpdated={handleCaseUpdated} />
      ) : (
        <div className="panel h-[680px] animate-pulse p-6" />
      )}
    </div>
  );
}
