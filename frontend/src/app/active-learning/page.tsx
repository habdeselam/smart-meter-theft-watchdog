"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Check, ClipboardList, Eye, RefreshCw, Sparkles, X } from "lucide-react";
import { api, type ActiveLearningQuery } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";

export default function ActiveLearningPage() {
  const [strategy, setStrategy] = useState<"uncertainty" | "high_risk" | "disagreement">("uncertainty");
  const [queries, setQueries] = useState<ActiveLearningQuery[]>([]);
  const [poolSize, setPoolSize] = useState(24988);
  const [feedback, setFeedback] = useState<Record<string, number>>({});
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});
  const [retrainRes, setRetrainRes] = useState<{
    n_added: number;
    total_labelled: number;
    before_metrics: Record<string, number>;
    after_metrics: Record<string, number>;
    elapsed_ms: number;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [retraining, setRetraining] = useState(false);
  const [savedAuditFeedback, setSavedAuditFeedback] = useState<Array<{ cons_no: string; label: number }>>([]);

  const loadQueries = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.activeLearningQueries(strategy, 10);
      setQueries(res.queries);
      setPoolSize(res.pool_size);
    } finally {
      setLoading(false);
    }
  }, [strategy]);

  useEffect(() => {
    loadQueries();
  }, [loadQueries]);

  useEffect(() => {
    api
      .cases()
      .then((res) =>
        setSavedAuditFeedback(res.confirmed_feedback.map((item) => ({ cons_no: item.cons_no, label: item.label })))
      )
      .catch(() => {});
  }, []);

  const syncConfirmedCases = () => {
    if (savedAuditFeedback.length === 0) return;
    setFeedback((prev) => {
      const next = { ...prev };
      for (const item of savedAuditFeedback) {
        next[item.cons_no] = item.label;
      }
      return next;
    });
  };

  const setVote = (consNo: string, label: number) => {
    setFeedback((prev) => ({ ...prev, [consNo]: label }));
  };

  const revealAllFromOracle = () => {
    const nextFb: Record<string, number> = { ...feedback };
    const nextRev: Record<string, boolean> = { ...revealed };
    for (const q of queries) {
      nextFb[q.cons_no] = q.demo_oracle_label;
      nextRev[q.cons_no] = true;
    }
    setFeedback(nextFb);
    setRevealed(nextRev);
  };

  const runRetrain = async () => {
    const items = Object.entries(feedback).map(([cons_no, label]) => ({ cons_no, label }));
    if (items.length === 0) return;
    setRetraining(true);
    try {
      const res = await api.activeLearningRetrain(items);
      setRetrainRes(res);
    } finally {
      setRetraining(false);
    }
  };

  const fbCount = Object.keys(feedback).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Human-in-the-Loop Active Learning Lab</h1>
          <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
            Select high-value unlabelled meters ({poolSize.toLocaleString()} pool), label field outcomes, and refit live.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              ["uncertainty", "Uncertainty sampling"],
              ["high_risk", "High-risk first"],
              ["disagreement", "Model disagreement"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setStrategy(key)}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
              style={{
                backgroundColor: strategy === key ? "var(--accent)" : "var(--bg-surface)",
                borderColor: strategy === key ? "var(--accent)" : "var(--border-strong)",
                color: strategy === key ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Action bar & Retrain Result */}
      <section className="panel p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="text-sm">
          <span className="font-semibold">{fbCount}</span> verified field labels staged{" "}
          <span style={{ color: "var(--text-secondary)" }}>(added to 2,716 labelled training meters)</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {savedAuditFeedback.length > 0 ? (
            <button
              onClick={syncConfirmedCases}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold border cursor-pointer"
              style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
            >
              <ClipboardList className="w-3.5 h-3.5" /> Sync confirmed field audits ({savedAuditFeedback.length})
            </button>
          ) : null}
          <button
            onClick={revealAllFromOracle}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold border cursor-pointer"
            style={{ borderColor: "var(--border-strong)" }}
          >
            <Eye className="w-3.5 h-3.5" /> Simulate field audit outcomes
          </button>
          <button
            onClick={runRetrain}
            disabled={fbCount === 0 || retraining}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold text-white cursor-pointer disabled:opacity-50"
            style={{ backgroundColor: "var(--accent)" }}
          >
            <RefreshCw className={`w-3.5 h-3.5 ${retraining ? "animate-spin" : ""}`} />
            {retraining ? "Refitting..." : "Retrain model live (<1s)"}
          </button>
        </div>
      </section>

      {retrainRes ? (
        <section className="panel p-5 space-y-3 border-emerald-500">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Sparkles className="w-4 h-4" style={{ color: "var(--signal-low)" }} />
              <span>
                Refitted on {retrainRes.total_labelled.toLocaleString()} labelled meters (+{retrainRes.n_added} audits) in{" "}
                <strong className="font-mono-code">{retrainRes.elapsed_ms} ms</strong>
              </span>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div className="panel-subtle p-3">
              <div style={{ color: "var(--text-secondary)" }}>Validation AP</div>
              <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                {retrainRes.before_metrics.ap.toFixed(4)} →{" "}
                <span style={{ color: "var(--signal-low)" }}>{retrainRes.after_metrics.ap.toFixed(4)}</span>
              </div>
            </div>
            <div className="panel-subtle p-3">
              <div style={{ color: "var(--text-secondary)" }}>Validation Top-100 hits</div>
              <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                {(retrainRes.before_metrics.top100_hits * 100).toFixed(1)}% →{" "}
                <span style={{ color: "var(--signal-low)" }}>
                  {(retrainRes.after_metrics.top100_hits * 100).toFixed(1)}%
                </span>
              </div>
            </div>
            <div className="panel-subtle p-3">
              <div style={{ color: "var(--text-secondary)" }}>Validation ROC-AUC</div>
              <div className="text-lg font-bold font-display mt-0.5 tabular-nums">
                {retrainRes.before_metrics.roc_auc.toFixed(4)} →{" "}
                <span style={{ color: "var(--signal-low)" }}>{retrainRes.after_metrics.roc_auc.toFixed(4)}</span>
              </div>
            </div>
          </div>
        </section>
      ) : null}

      {/* Query queue */}
      <section className="panel p-5">
        <h2 className="text-base font-semibold mb-3">
          Top 10 suggested unlabelled meters ({loading ? "Loading..." : strategy})
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
              <tr>
                <th className="py-2 pr-3 font-medium">#</th>
                <th className="py-2 pr-3 font-medium">Meter ID</th>
                <th className="py-2 pr-3 font-medium">Prob</th>
                <th className="py-2 pr-3 font-medium">IForest pct</th>
                <th className="py-2 pr-3 font-medium">Mean kWh</th>
                <th className="py-2 pr-3 font-medium">Low run</th>
                <th className="py-2 pr-3 font-medium">Audit verdict</th>
                <th className="py-2 text-right font-medium">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
              {queries.map((q) => {
                const vote = feedback[q.cons_no];
                return (
                  <tr key={q.cons_no}>
                    <td className="py-2.5 pr-3 font-mono-code">{q.rank}</td>
                    <td className="py-2.5 pr-3 font-mono-code">{q.cons_no}</td>
                    <td className="py-2.5 pr-3 font-mono-code font-semibold">{(q.probability * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-3 font-mono-code">
                      {q.iforest_percentile !== null ? `${(q.iforest_percentile * 100).toFixed(1)}%` : "-"}
                    </td>
                    <td className="py-2.5 pr-3 tabular-nums">{q.lvl_mean.toFixed(2)}</td>
                    <td className="py-2.5 pr-3 tabular-nums">{q.drop_longest_low_run}d</td>
                    <td className="py-2.5 pr-3">
                      <div className="flex items-center gap-1.5">
                        <button
                          onClick={() => setVote(q.cons_no, 1)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-semibold cursor-pointer"
                          style={{
                            backgroundColor: vote === 1 ? "rgba(220,38,38,0.14)" : "transparent",
                            borderColor: vote === 1 ? "var(--signal-high)" : "var(--border-strong)",
                            color: vote === 1 ? "var(--signal-high)" : "var(--text-secondary)",
                          }}
                        >
                          <X className="w-3 h-3" /> Theft
                        </button>
                        <button
                          onClick={() => setVote(q.cons_no, 0)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-semibold cursor-pointer"
                          style={{
                            backgroundColor: vote === 0 ? "rgba(5,150,105,0.14)" : "transparent",
                            borderColor: vote === 0 ? "var(--signal-low)" : "var(--border-strong)",
                            color: vote === 0 ? "var(--signal-low)" : "var(--text-secondary)",
                          }}
                        >
                          <Check className="w-3 h-3" /> Honest
                        </button>
                        {revealed[q.cons_no] ? (
                          <RiskBadge tier={q.demo_oracle_label === 1 ? "High" : "Low"} />
                        ) : null}
                      </div>
                    </td>
                    <td className="py-2.5 text-right">
                      <Link
                        href={`/inspector?id=${encodeURIComponent(q.cons_no)}`}
                        className="font-semibold hover:underline"
                        style={{ color: "var(--accent)" }}
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
