"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Check, ClipboardList, Eye, Info, RefreshCw, Sparkles, Trash2, X } from "lucide-react";
import { api, type ActiveLearningQuery } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { useToast } from "@/components/ToastProvider";

const STRATEGY_EXPLAINERS: Record<"uncertainty" | "high_risk" | "disagreement", string> = {
  uncertainty:
    "Queries unlabelled meters closest to the decision boundary (p near 0.50) where a single field verdict maximally sharpens calibration.",
  high_risk:
    "Prioritizes the highest-probability unlabelled suspects to maximize immediate theft recovery while feeding confirmed labels back into training.",
  disagreement:
    "Surfaces meters where the supervised stack, k-NN peer track, and Isolation Forest disagree most strongly.",
};

function DeltaMetricCard({
  label,
  before,
  after,
  isPct = false,
}: {
  label: string;
  before: number;
  after: number;
  isPct?: boolean;
}) {
  const delta = after - before;
  const fmt = (v: number) => (isPct ? `${(v * 100).toFixed(1)}%` : v.toFixed(4));
  const deltaFmt = isPct
    ? `${delta > 0 ? "+" : ""}${(delta * 100).toFixed(1)} pts`
    : `${delta > 0 ? "+" : ""}${delta.toFixed(4)}`;
  const color =
    Math.abs(delta) < 1e-6
      ? "var(--text-muted)"
      : delta > 0
        ? "var(--signal-low)"
        : "var(--signal-high)";

  return (
    <div className="panel-subtle p-3">
      <div style={{ color: "var(--text-secondary)" }}>{label}</div>
      <div className="text-lg font-bold font-display mt-0.5 tabular-nums flex flex-wrap items-baseline gap-2">
        <span>
          {fmt(before)} → <span style={{ color }}>{fmt(after)}</span>
        </span>
        <span className="text-xs font-mono-code font-semibold" style={{ color }}>
          ({deltaFmt})
        </span>
      </div>
    </div>
  );
}

export default function ActiveLearningPage() {
  const toast = useToast();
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
  const [error, setError] = useState<string | null>(null);
  const [savedAuditFeedback, setSavedAuditFeedback] = useState<Array<{ cons_no: string; label: number }>>([]);

  const loadQueries = useCallback(
    async (excludeIds: string[] = []) => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.activeLearningQueries(strategy, 10, excludeIds);
        setQueries(res.queries);
        setPoolSize(res.pool_size);
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        setError(msg);
      } finally {
        setLoading(false);
      }
    },
    [strategy]
  );

  useEffect(() => {
    loadQueries([]);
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
    toast.success(`Synced ${savedAuditFeedback.length} confirmed field audit labels`);
  };

  const toggleVote = (consNo: string, label: number) => {
    setFeedback((prev) => {
      const next = { ...prev };
      if (next[consNo] === label) {
        delete next[consNo];
      } else {
        next[consNo] = label;
      }
      return next;
    });
  };

  const clearStaged = () => {
    setFeedback({});
    setRevealed({});
    toast.info("Cleared staged field labels");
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
    toast.info(`Populated ${queries.length} simulated field audit outcomes`);
  };

  const runRetrain = async () => {
    const items = Object.entries(feedback).map(([cons_no, label]) => ({ cons_no, label }));
    if (items.length === 0) return;
    setRetraining(true);
    setError(null);
    try {
      const res = await api.activeLearningRetrain(items);
      setRetrainRes(res);
      toast.success(`Refitted live on ${res.total_labelled.toLocaleString()} meters in ${res.elapsed_ms} ms`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
      toast.error(`Retraining failed: ${msg}`);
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
            Select high-value meters from the Semi-Supervised 90% unlabelled pool ({poolSize.toLocaleString()} meters),
            label field outcomes, and refit live.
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
              type="button"
              onClick={() => setStrategy(key)}
              aria-pressed={strategy === key}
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

      {/* Strategy Explainer */}
      <div
        className="panel-subtle px-4 py-2.5 flex items-center gap-2.5 text-xs"
        style={{ color: "var(--text-secondary)" }}
      >
        <Info className="w-4 h-4 shrink-0" style={{ color: "var(--accent)" }} aria-hidden="true" />
        <span>{STRATEGY_EXPLAINERS[strategy]}</span>
      </div>

      {error ? (
        <div
          className="panel p-4 flex items-center justify-between gap-3 text-sm"
          style={{ borderColor: "var(--signal-high)", color: "var(--signal-high)" }}
        >
          <span>{error}</span>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => loadQueries(Object.keys(feedback))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Retry
            </button>
            <button
              type="button"
              onClick={() => setError(null)}
              className="p-1.5 rounded-lg border cursor-pointer btn-secondary"
              aria-label="Dismiss error"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      ) : null}

      {/* Action bar & Retrain Result */}
      <section className="panel p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="text-sm flex flex-wrap items-center gap-2">
          <span>
            <span className="font-semibold tabular-nums">{fbCount}</span> verified field labels staged{" "}
            <span style={{ color: "var(--text-secondary)" }}>(added to 2,716 labelled training meters)</span>
          </span>
          {fbCount > 0 ? (
            <button
              type="button"
              onClick={clearStaged}
              className="inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-medium cursor-pointer btn-secondary"
            >
              <Trash2 className="w-3 h-3" /> Clear staged
            </button>
          ) : null}
        </div>
        <div className="flex flex-wrap gap-2">
          {savedAuditFeedback.length > 0 ? (
            <button
              type="button"
              onClick={syncConfirmedCases}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
              style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
            >
              <ClipboardList className="w-3.5 h-3.5" aria-hidden="true" /> Sync confirmed field audits ({savedAuditFeedback.length})
            </button>
          ) : null}
          <button
            type="button"
            onClick={() => loadQueries(Object.keys(feedback))}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" /> Load next batch
          </button>
          <button
            type="button"
            onClick={revealAllFromOracle}
            disabled={queries.length === 0}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-secondary"
          >
            <Eye className="w-3.5 h-3.5" aria-hidden="true" /> Simulate field audit outcomes
          </button>
          <button
            type="button"
            onClick={runRetrain}
            disabled={fbCount === 0 || retraining}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer btn-primary"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${retraining ? "animate-spin" : ""}`} aria-hidden="true" />
            {retraining ? "Refitting..." : "Retrain model live (<1s)"}
          </button>
        </div>
      </section>

      {retrainRes ? (
        <section className="panel p-5 space-y-3" style={{ borderColor: "var(--signal-low)" }}>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Sparkles className="w-4 h-4" style={{ color: "var(--signal-low)" }} aria-hidden="true" />
              <span>
                Refitted on {retrainRes.total_labelled.toLocaleString()} labelled meters (+{retrainRes.n_added} audits) in{" "}
                <strong className="font-mono-code">{retrainRes.elapsed_ms} ms</strong>
              </span>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <DeltaMetricCard
              label="Validation AP"
              before={retrainRes.before_metrics.ap}
              after={retrainRes.after_metrics.ap}
            />
            <DeltaMetricCard
              label="Validation Top-100 hits"
              before={retrainRes.before_metrics.top100_hits}
              after={retrainRes.after_metrics.top100_hits}
              isPct
            />
            <DeltaMetricCard
              label="Validation ROC-AUC"
              before={retrainRes.before_metrics.roc_auc}
              after={retrainRes.after_metrics.roc_auc}
            />
          </div>
        </section>
      ) : null}

      {/* Query queue */}
      <section className="panel p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold">
            Top 10 suggested unlabelled meters ({strategy.replace("_", " ")})
          </h2>
          {loading ? (
            <span className="text-xs font-medium" style={{ color: "var(--accent)" }}>
              Refreshing batch...
            </span>
          ) : null}
        </div>
        <div className={`overflow-x-auto transition-opacity duration-150 ${loading ? "opacity-65" : "opacity-100"}`}>
          <table className="w-full text-left text-xs">
            <thead className="border-b" style={{ borderColor: "var(--border-subtle)", color: "var(--text-secondary)" }}>
              <tr>
                <th className="py-2 pr-3 font-medium">#</th>
                <th className="py-2 pr-3 font-medium">Meter ID</th>
                <th className="py-2 pr-3 font-medium">Prob</th>
                <th className="py-2 pr-3 font-medium">IForest pct</th>
                <th className="py-2 pr-3 font-medium">Mean kWh</th>
                <th className="py-2 pr-3 font-medium">Low run</th>
                <th className="py-2 pr-3 font-medium">Audit verdict (click again to unstage)</th>
                <th className="py-2 text-right font-medium">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y" style={{ borderColor: "var(--border-subtle)" }}>
              {queries.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-xs" style={{ color: "var(--text-secondary)" }}>
                    {loading ? "Loading candidate meters..." : "No unlabelled queries remaining in this batch."}
                  </td>
                </tr>
              ) : (
                queries.map((q) => {
                  const vote = feedback[q.cons_no];
                  const barColor =
                    q.probability >= 0.5
                      ? "var(--signal-high)"
                      : q.probability >= 0.25
                        ? "var(--signal-watch)"
                        : "var(--signal-low)";
                  return (
                    <tr key={q.cons_no} className="table-row-hover">
                      <td className="py-2.5 pr-3 font-mono-code">{q.rank}</td>
                      <td className="py-2.5 pr-3 font-mono-code font-medium">{q.cons_no}</td>
                      <td className="py-2.5 pr-3">
                        <div className="flex items-center gap-2">
                          <span className="font-mono-code font-semibold tabular-nums w-11">
                            {(q.probability * 100).toFixed(1)}%
                          </span>
                          <div className="w-12 h-1.5 rounded-full overflow-hidden hidden sm:block" style={{ backgroundColor: "var(--bg-subtle)" }}>
                            <div
                              className="h-full rounded-full"
                              style={{ width: `${Math.min(100, q.probability * 100)}%`, backgroundColor: barColor }}
                            />
                          </div>
                        </div>
                      </td>
                      <td className="py-2.5 pr-3 font-mono-code">
                        {q.iforest_percentile !== null ? `${(q.iforest_percentile * 100).toFixed(1)}%` : "-"}
                      </td>
                      <td className="py-2.5 pr-3 tabular-nums">{q.lvl_mean.toFixed(2)}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{q.drop_longest_low_run}d</td>
                      <td className="py-2.5 pr-3">
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => toggleVote(q.cons_no, 1)}
                            aria-pressed={vote === 1}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-semibold cursor-pointer"
                            style={{
                              backgroundColor: vote === 1 ? "rgba(220,38,38,0.14)" : "transparent",
                              borderColor: vote === 1 ? "var(--signal-high)" : "var(--border-strong)",
                              color: vote === 1 ? "var(--signal-high)" : "var(--text-secondary)",
                            }}
                          >
                            <X className="w-3 h-3" aria-hidden="true" /> Theft
                          </button>
                          <button
                            type="button"
                            onClick={() => toggleVote(q.cons_no, 0)}
                            aria-pressed={vote === 0}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded border text-[11px] font-semibold cursor-pointer"
                            style={{
                              backgroundColor: vote === 0 ? "rgba(5,150,105,0.14)" : "transparent",
                              borderColor: vote === 0 ? "var(--signal-low)" : "var(--border-strong)",
                              color: vote === 0 ? "var(--signal-low)" : "var(--text-secondary)",
                            }}
                          >
                            <Check className="w-3 h-3" aria-hidden="true" /> Honest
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
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
