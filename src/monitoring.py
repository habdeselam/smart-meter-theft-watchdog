"""Production data-drift monitoring (PSI + KS test) and utility Audit ROI optimizer."""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parent.parent
V3_BUNDLE_PATH = ROOT / "models" / "model_v3_bundle.joblib"


def fit_drift_reference(
    X_ref_df: pd.DataFrame,
    max_sample: int = 2000,
    seed: int = 42,
) -> dict[str, object]:
    """Build compact PSI quantile edges and KS reference sample strictly from training data."""
    cols = list(X_ref_df.columns)
    mat = np.nan_to_num(X_ref_df.to_numpy(dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    rng = np.random.default_rng(seed)
    n = len(mat)
    if n > max_sample:
        idx = rng.choice(n, size=max_sample, replace=False)
        sample_mat = mat[idx].astype(np.float32)
    else:
        sample_mat = mat.astype(np.float32)

    edges_map: dict[str, np.ndarray] = {}
    ref_pct_map: dict[str, np.ndarray] = {}
    means_map: dict[str, float] = {}

    q_grid = np.linspace(0.0, 1.0, 11)
    for j, col in enumerate(cols):
        col_vals = mat[:, j]
        means_map[col] = float(col_vals.mean())
        edges = np.unique(np.quantile(col_vals, q_grid))
        if len(edges) < 3:
            lo, hi = float(col_vals.min()), float(col_vals.max())
            edges = np.array([lo - 1e-6, (lo + hi) * 0.5, hi + 1e-6], dtype=np.float64)
        else:
            edges[0] = -np.inf
            edges[-1] = np.inf
        counts, _ = np.histogram(col_vals, bins=edges)
        pcts = np.maximum(counts / max(len(col_vals), 1), 1e-4)
        pcts /= pcts.sum()
        edges_map[col] = edges
        ref_pct_map[col] = pcts

    return {
        "columns": cols,
        "edges": edges_map,
        "ref_pcts": ref_pct_map,
        "means": means_map,
        "sample_matrix": sample_mat,
        "n_ref": int(n),
    }


def detect_batch_drift(
    batch_features_df: pd.DataFrame,
    drift_ref: dict[str, object] | None = None,
    feature_labels: dict[str, str] | None = None,
) -> dict[str, object]:
    """Compute per-feature PSI and two-sample KS statistics against the training reference."""
    if drift_ref is None:
        if not V3_BUNDLE_PATH.exists():
            raise FileNotFoundError(f"drift_ref not provided and {V3_BUNDLE_PATH} missing.")
        bundle = joblib.load(V3_BUNDLE_PATH)
        drift_ref = bundle["drift_reference"]

    ref_cols: list[str] = list(drift_ref["columns"])
    cols = [c for c in ref_cols if c in batch_features_df.columns]
    if not cols or len(batch_features_df) == 0:
        return {
            "overall_status": "Insufficient Data",
            "n_batch": int(len(batch_features_df)),
            "mean_psi": 0.0,
            "max_psi": 0.0,
            "n_moderate": 0,
            "n_severe": 0,
            "drifted_features": [],
        }

    labels = feature_labels or {}
    sample_mat: np.ndarray = drift_ref["sample_matrix"]
    ref_col_pos = {c: i for i, c in enumerate(ref_cols)}

    records = []
    n_mod = 0
    n_sev = 0
    for col in cols:
        batch_vals = np.nan_to_num(
            batch_features_df[col].to_numpy(dtype=np.float64),
            nan=0.0,
            posinf=0.0,
            neginf=0.0,
        )
        edges = drift_ref["edges"][col]
        ref_pct = drift_ref["ref_pcts"][col]

        counts, _ = np.histogram(batch_vals, bins=edges)
        act_pct = np.maximum(counts / max(len(batch_vals), 1), 1e-4)
        act_pct /= act_pct.sum()
        psi = float(np.sum((act_pct - ref_pct) * np.log(act_pct / ref_pct)))

        ref_sample = np.round(sample_mat[:, ref_col_pos[col]].astype(np.float64), 6)
        ks_res = ks_2samp(ref_sample, np.round(batch_vals, 6))

        if psi >= 0.25:
            status = "Severe Drift"
            n_sev += 1
        elif psi >= 0.10:
            status = "Moderate Drift"
            n_mod += 1
        else:
            status = "Healthy"

        records.append({
            "feature": col,
            "label": labels.get(col, col),
            "psi": round(psi, 4),
            "ks_stat": round(float(ks_res.statistic), 4),
            "ks_pvalue": float(f"{float(ks_res.pvalue):.3e}"),
            "status": status,
            "ref_mean": round(float(drift_ref["means"][col]), 3),
            "batch_mean": round(float(batch_vals.mean()), 3),
        })

    records.sort(key=lambda r: r["psi"], reverse=True)
    psi_vals = [r["psi"] for r in records]
    mean_psi = float(np.mean(psi_vals))
    max_psi = float(np.max(psi_vals))

    if n_sev >= 3 or max_psi >= 0.25:
        overall = "Severe Drift"
    elif n_mod >= 3 or mean_psi >= 0.10:
        overall = "Moderate Drift"
    else:
        overall = "Healthy"

    return {
        "overall_status": overall,
        "n_batch": int(len(batch_features_df)),
        "mean_psi": round(mean_psi, 4),
        "max_psi": round(max_psi, 4),
        "n_moderate": int(n_mod),
        "n_severe": int(n_sev),
        "drifted_features": records[:12],
    }


def optimize_audit_roi(
    probabilities: list[float] | np.ndarray | pd.Series,
    recovered_kwh_per_thief: float = 1800.0,
    tariff_dzd_per_kwh: float = 5.35,
    visit_cost_dzd: float = 2500.0,
    max_budget: int = 500,
) -> dict[str, object]:
    """Compute profit-maximizing inspection budget K and threshold under configurable utility unit economics."""
    p = np.sort(np.clip(np.asarray(probabilities, dtype=np.float64).ravel(), 0.0, 1.0))[::-1]
    rev_per_thief = float(recovered_kwh_per_thief) * float(tariff_dzd_per_kwh)
    cost_per_visit = float(visit_cost_dzd)
    breakeven_p = cost_per_visit / max(rev_per_thief, 1e-6)

    n = len(p)
    k_max = min(int(max_budget), n)
    if k_max <= 0:
        return {
            "breakeven_probability": round(breakeven_p, 4),
            "optimal_k": 0,
            "optimal_threshold": 1.0,
            "expected_thieves_found": 0.0,
            "expected_gross_recovery_dzd": 0.0,
            "total_cost_dzd": 0.0,
            "expected_net_profit_dzd": 0.0,
            "roi_pct": 0.0,
            "revenue_per_thief_dzd": round(rev_per_thief, 0),
            "curve": [],
        }

    p_top = p[:k_max]
    ks = np.arange(1, k_max + 1, dtype=int)
    cum_thieves = np.cumsum(p_top)
    gross = cum_thieves * rev_per_thief
    costs = ks.astype(np.float64) * cost_per_visit
    net = gross - costs

    best_idx = int(np.argmax(net))
    if net[best_idx] <= 0.0:
        opt_k = 0
        opt_thr = float(min(1.0, p_top[0] + 1e-4))
        exp_thieves = 0.0
        exp_gross = 0.0
        tot_cost = 0.0
        exp_net = 0.0
        roi_pct = 0.0
    else:
        opt_k = int(ks[best_idx])
        opt_thr = float(p_top[best_idx])
        exp_thieves = float(cum_thieves[best_idx])
        exp_gross = float(gross[best_idx])
        tot_cost = float(costs[best_idx])
        exp_net = float(net[best_idx])
        roi_pct = float((exp_net / tot_cost) * 100.0) if tot_cost > 0 else 0.0

    # Sample up to ~35 evenly spaced points plus optimal_k for frontend charts
    sample_idx = sorted(set(np.linspace(0, k_max - 1, min(35, k_max), dtype=int).tolist() + [best_idx]))
    curve = [
        {
            "k": int(ks[i]),
            "cutoff_probability": round(float(p_top[i]), 4),
            "expected_thieves": round(float(cum_thieves[i]), 2),
            "gross_recovery_dzd": round(float(gross[i]), 0),
            "cost_dzd": round(float(costs[i]), 0),
            "net_profit_dzd": round(float(net[i]), 0),
        }
        for i in sample_idx
    ]

    return {
        "breakeven_probability": round(breakeven_p, 4),
        "optimal_k": opt_k,
        "optimal_threshold": round(opt_thr, 4),
        "expected_thieves_found": round(exp_thieves, 2),
        "expected_gross_recovery_dzd": round(exp_gross, 0),
        "total_cost_dzd": round(tot_cost, 0),
        "expected_net_profit_dzd": round(exp_net, 0),
        "roi_pct": round(roi_pct, 1),
        "revenue_per_thief_dzd": round(rev_per_thief, 0),
        "curve": curve,
    }
