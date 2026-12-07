"""Forensic smart-meter analytics: tamper-date, TreeSHAP, twins, consensus, archetypes, conformal & counterfactuals.

All public functions accept standard DataFrames/Series and return clean JSON-serializable
Python dicts ready for FastAPI, React/Next.js, or Streamlit rendering.
"""
from __future__ import annotations

import functools
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap

from src.counterfactuals import generate_counterfactual
from src.features_v2 import FEATURE_V2_COLUMNS, align_and_clean_v2, build_features_v2
from src.features_v3 import FEATURE_V3_COLUMNS, FEATURE_V3_LABELS, build_features_v3
from src.monitoring import detect_batch_drift, optimize_audit_roi
from src.preprocessing import is_active

ROOT = Path(__file__).resolve().parent.parent
V3_BUNDLE_PATH = ROOT / "models" / "model_v3_bundle.joblib"
V2_BUNDLE_PATH = ROOT / "models" / "model_v2_bundle.joblib"
DEFAULT_TARIFF_DZD_PER_KWH = 5.35

__all__ = [
    "DEFAULT_TARIFF_DZD_PER_KWH",
    "estimate_tamper_impact",
    "explain_meter",
    "find_nearest_twins",
    "three_model_consensus",
    "analyze_meter_full",
    "detect_batch_drift",
    "optimize_audit_roi",
]


@functools.lru_cache(maxsize=1)
def _load_bundle() -> dict[str, object]:
    if V3_BUNDLE_PATH.exists():
        return joblib.load(V3_BUNDLE_PATH)
    if V2_BUNDLE_PATH.exists():
        return joblib.load(V2_BUNDLE_PATH)
    raise FileNotFoundError(
        f"Neither {V3_BUNDLE_PATH} nor {V2_BUNDLE_PATH} found. Run `python -m src.train_v3` first."
    )


@functools.lru_cache(maxsize=1)
def _get_tree_explainer() -> shap.TreeExplainer:
    bundle = _load_bundle()
    return shap.TreeExplainer(bundle["tree_explainer_model"])


def _base_feature_columns(bundle: dict[str, object]) -> list[str]:
    if "feature_columns" in bundle:
        return list(bundle["feature_columns"])
    return list(bundle.get("feature_v2_columns", FEATURE_V2_COLUMNS))


def _extract_base_and_full(df_single: pd.DataFrame, bundle: dict[str, object]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    base_cols = _base_feature_columns(bundle)
    if len(base_cols) >= len(FEATURE_V3_COLUMNS):
        f_base = build_features_v3(df_single)
    else:
        f_base = build_features_v2(df_single)
    X_base = np.nan_to_num(f_base[base_cols].to_numpy(dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    X_full = bundle["unsup_featurizer"].transform(X_base)
    n_cols = int(bundle["n_model_features"])
    X_model = X_full[:, :n_cols]
    return X_base, X_full, X_model


def _classify_tier(probability: float, cutoffs: dict[str, float]) -> str:
    if probability >= float(cutoffs.get("High", 0.1724)):
        return "High"
    if probability >= float(cutoffs.get("Watchlist", 0.1448)):
        return "Watchlist"
    return "Low"


def _extract_single_row(df_single: pd.DataFrame) -> pd.DataFrame:
    if df_single is None or len(df_single) == 0:
        raise ValueError("df_single must contain at least one meter row.")
    return df_single.iloc[[0]].copy()


def estimate_tamper_impact(
    raw_series: pd.Series,
    cleaned_series: pd.Series,
    tariff_dzd_per_kwh: float = DEFAULT_TARIFF_DZD_PER_KWH,
) -> dict[str, object]:
    """Detect step-down tamper changepoint and estimate stolen kWh and DZD revenue loss."""
    clean_s = pd.Series(cleaned_series).astype(float).copy()
    if not isinstance(clean_s.index, pd.DatetimeIndex):
        clean_s.index = pd.to_datetime(clean_s.index)
    clean_s = clean_s.sort_index()

    raw_s = pd.Series(raw_series).astype(float).copy()
    if not isinstance(raw_s.index, pd.DatetimeIndex):
        raw_s.index = pd.to_datetime(raw_s.index)
    raw_s = raw_s.reindex(clean_s.index)

    vals = clean_s.to_numpy(dtype=np.float64)
    n = len(vals)
    overall_mean = float(vals.mean()) if n > 0 else 0.0

    no_detection = {
        "detected": False,
        "tamper_date": None,
        "tamper_index": None,
        "pre_drop_daily_kwh": round(overall_mean, 3),
        "post_drop_daily_kwh": round(overall_mean, 3),
        "counterfactual_daily_kwh": round(overall_mean, 3),
        "drop_pct": 0.0,
        "drop_duration_days": 0,
        "recovery_detected": False,
        "post_recovery_ratio": 1.0,
        "estimated_stolen_kwh": 0.0,
        "estimated_loss_dzd": 0.0,
        "annual_projected_loss_dzd": 0.0,
        "tariff_dzd_per_kwh": float(tariff_dzd_per_kwh),
        "measured_share_post": round(float((raw_s.notna() & (raw_s >= 0)).mean()), 3) if n > 0 else 0.0,
        "rolling_30d_pre_kwh": round(overall_mean, 3),
        "rolling_30d_post_kwh": round(overall_mean, 3),
    }
    if n < 75:
        return no_detection

    prefix = np.concatenate(([0.0], np.cumsum(vals)))
    total = float(prefix[-1])
    splits = np.arange(45, n - 29)
    pre_means = prefix[splits] / splits.astype(np.float64)
    post_lens = (n - splits).astype(np.float64)
    post_means = (total - prefix[splits]) / post_lens

    valid = (pre_means >= 1.0) & (post_means <= 0.72 * pre_means)
    if not valid.any():
        return no_detection

    scores = np.where(valid, (pre_means - post_means) * np.sqrt(post_lens), -np.inf)
    best_pos = int(np.argmax(scores))
    best_k = int(splits[best_pos])
    pre_mean = float(pre_means[best_pos])
    post_mean = float(post_means[best_pos])

    dates = clean_s.index
    pre_vals = vals[:best_k]
    post_vals = vals[best_k:]
    pre_months = dates[:best_k].month.to_numpy()
    post_months = dates[best_k:].month.to_numpy()

    month_baseline: dict[int, float] = {}
    for m in range(1, 13):
        m_mask = pre_months == m
        if int(m_mask.sum()) >= 10:
            month_baseline[m] = float(pre_vals[m_mask].mean())
        else:
            month_baseline[m] = pre_mean

    expected_post = np.array([month_baseline[int(m)] for m in post_months], dtype=np.float64)
    daily_shortfall = np.maximum(0.0, expected_post - post_vals)
    stolen_kwh = float(daily_shortfall.sum())
    loss_dzd = float(stolen_kwh * float(tariff_dzd_per_kwh))

    rec_window = min(60, len(post_vals))
    final_mean = float(post_vals[-rec_window:].mean())
    post_recovery_ratio = float(final_mean / max(pre_mean, 1e-6))
    recovery_detected = bool(len(post_vals) > 90 and post_recovery_ratio >= 0.75)

    drop_days = int(len(post_vals))
    annual_loss_dzd = 0.0 if recovery_detected else float(loss_dzd * (365.0 / max(drop_days, 1)))

    rolling_30 = clean_s.rolling(30, min_periods=1).mean().to_numpy()
    roll_pre = float(rolling_30[max(0, best_k - 1)])
    roll_post = float(rolling_30[min(n - 1, best_k + 30)])

    post_raw = raw_s.iloc[best_k:]
    measured_post = float((post_raw.notna() & (post_raw >= 0)).mean()) if len(post_raw) > 0 else 0.0

    return {
        "detected": True,
        "tamper_date": pd.Timestamp(dates[best_k]).strftime("%Y-%m-%d"),
        "tamper_index": best_k,
        "pre_drop_daily_kwh": round(pre_mean, 3),
        "post_drop_daily_kwh": round(post_mean, 3),
        "counterfactual_daily_kwh": round(float(expected_post.mean()), 3),
        "drop_pct": round(float((1.0 - post_mean / max(pre_mean, 1e-6)) * 100.0), 1),
        "drop_duration_days": drop_days,
        "recovery_detected": recovery_detected,
        "post_recovery_ratio": round(post_recovery_ratio, 3),
        "estimated_stolen_kwh": round(stolen_kwh, 1),
        "estimated_loss_dzd": round(loss_dzd, 0),
        "annual_projected_loss_dzd": round(annual_loss_dzd, 0),
        "tariff_dzd_per_kwh": float(tariff_dzd_per_kwh),
        "measured_share_post": round(measured_post, 3),
        "rolling_30d_pre_kwh": round(roll_pre, 3),
        "rolling_30d_post_kwh": round(roll_post, 3),
    }


def _normalize_shap_output(shap_values, expected_value) -> tuple[np.ndarray, float]:
    """Normalize TreeExplainer output across shap versions into 1D vector and scalar base."""
    if isinstance(shap_values, list):
        vec = np.asarray(shap_values[1] if len(shap_values) > 1 else shap_values[0], dtype=np.float64)
    else:
        arr = np.asarray(shap_values, dtype=np.float64)
        if arr.ndim == 3:
            vec = arr[0, :, 1] if arr.shape[2] > 1 else arr[0, :, 0]
        else:
            vec = arr[0] if arr.ndim == 2 else arr
    vec = np.ravel(vec)

    if isinstance(expected_value, (list, tuple, np.ndarray)):
        ev_arr = np.ravel(np.asarray(expected_value, dtype=np.float64))
        base = float(ev_arr[1] if len(ev_arr) > 1 else ev_arr[0])
    else:
        base = float(expected_value)
    return vec, base


def _explain_from_full(X_full: np.ndarray, X_model: np.ndarray, top_n: int = 8) -> dict[str, object]:
    bundle = _load_bundle()
    explainer = _get_tree_explainer()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="LightGBM binary classifier with TreeExplainer*")
        sv_raw = explainer.shap_values(X_full)
    sv_vec, base_val = _normalize_shap_output(sv_raw, explainer.expected_value)

    all_cols: list[str] = list(bundle["all_columns"])
    values_row = np.ravel(X_full[0])
    order = np.argsort(np.abs(sv_vec))[::-1][: max(1, int(top_n))]

    drivers = []
    for idx in order:
        col = all_cols[int(idx)]
        sv = float(sv_vec[int(idx)])
        drivers.append({
            "feature": col,
            "label": FEATURE_V3_LABELS.get(col, col),
            "value": round(float(values_row[int(idx)]), 4),
            "shap_value": round(sv, 5),
            "direction": "increases_risk" if sv > 0 else "decreases_risk",
        })

    pred_prob = float(bundle["model"].predict_proba(X_model)[:, 1][0])
    margin = float(base_val + sv_vec.sum())
    tree_prob = float(1.0 / (1.0 + np.exp(-np.clip(margin, -30.0, 30.0))))

    return {
        "base_value": round(base_val, 5),
        "tree_explainer_probability": round(tree_prob, 5),
        "predicted_probability": round(pred_prob, 5),
        "risk_tier": _classify_tier(pred_prob, bundle["risk_cutoffs"]),
        "drivers": drivers,
    }


def explain_meter(df_single: pd.DataFrame, top_n: int = 8) -> dict[str, object]:
    """Compute per-meter TreeSHAP drivers and calibrated probability for one meter."""
    row = _extract_single_row(df_single)
    bundle = _load_bundle()
    _, X_full, X_model = _extract_base_and_full(row, bundle)
    return _explain_from_full(X_full, X_model, top_n=top_n)


def _twins_from_full(
    X_full: np.ndarray,
    meter_id: str | None = None,
    k_thieves: int = 3,
    k_honest: int = 3,
) -> dict[str, object]:
    bundle = _load_bundle()
    scaled_query = np.clip(
        np.nan_to_num(bundle["twin_scaler"].transform(X_full), nan=0.0, posinf=15.0, neginf=-15.0),
        -15.0,
        15.0,
    )[0]

    twin_X = bundle["twin_X_scaled"]
    twin_ids: list[str] = bundle["twin_ids"]
    twin_y: np.ndarray = bundle["twin_y"]
    summary: pd.DataFrame = bundle["twin_summary"]

    dists = np.linalg.norm(twin_X - scaled_query, axis=1)
    if meter_id is not None:
        self_mask = np.array([tid == str(meter_id) for tid in twin_ids], dtype=bool)
        if self_mask.any():
            dists = np.where(self_mask, np.inf, dists)

    scale_dim = float(np.sqrt(twin_X.shape[1]))

    def _pick(target_label: int, k: int) -> list[dict[str, object]]:
        cand = np.where((twin_y == target_label) & np.isfinite(dists))[0]
        if len(cand) == 0:
            return []
        top_idx = cand[np.argsort(dists[cand])[:k]]
        items = []
        for i in top_idx:
            cid = twin_ids[int(i)]
            d = float(dists[int(i)])
            sim = float(1.0 / (1.0 + d / scale_dim))
            row = summary.loc[cid]
            items.append({
                "cons_no": cid,
                "distance": round(d, 3),
                "similarity": round(sim, 4),
                "flag": int(target_label),
                "lvl_mean": round(float(row["lvl_mean"]), 2),
                "lvl_std": round(float(row["lvl_std"]), 2),
                "drop_longest_low_run": int(round(float(row["drop_longest_low_run"]))),
                "drop_recovery_index": round(float(row["drop_recovery_index"]), 3),
            })
        return items

    finite_idx = np.where(np.isfinite(dists))[0]
    top30 = finite_idx[np.argsort(dists[finite_idx])[:30]]
    density = float(twin_y[top30].mean()) if len(top30) > 0 else 0.0

    return {
        "nearest_thieves": _pick(1, k_thieves),
        "nearest_honest": _pick(0, k_honest),
        "local_thief_density": round(density, 4),
        "reference_count": int(len(twin_ids)),
    }


def find_nearest_twins(
    df_single: pd.DataFrame,
    k_thieves: int = 3,
    k_honest: int = 3,
) -> dict[str, object]:
    """Find the closest confirmed thieves and honest meters in scaled feature space."""
    row = _extract_single_row(df_single)
    bundle = _load_bundle()
    meter_id = str(row["CONS_NO"].iloc[0]) if "CONS_NO" in row.columns else str(row.index[0])
    _, X_full, _ = _extract_base_and_full(row, bundle)
    return _twins_from_full(X_full, meter_id=meter_id, k_thieves=k_thieves, k_honest=k_honest)


def _consensus_from_full(X_full: np.ndarray, X_model: np.ndarray, n_base_cols: int, pred_prob: float | None = None) -> dict[str, object]:
    bundle = _load_bundle()
    cutoffs = bundle["risk_cutoffs"]
    watch_thr = float(cutoffs["Watchlist"])

    p_sup = float(bundle["model"].predict_proba(X_model)[:, 1][0]) if pred_prob is None else float(pred_prob)
    p_knn = float(bundle["knn_model"].predict_proba(X_full)[:, 1][0])
    if_score = float(X_full[0, n_base_cols])
    ref_scores = bundle["unsup_featurizer"].iforest_ref_scores_
    if_pct = float(
        np.clip(
            np.searchsorted(ref_scores, np.float32(if_score), side="right") / max(len(ref_scores), 1),
            0.0,
            1.0,
        )
    )

    novel_alert = bool((p_sup < watch_thr) and (if_pct >= 0.95))
    if novel_alert:
        agreement = "Zero-Day / Novel Anomaly"
    elif (p_sup >= watch_thr) and (p_knn >= watch_thr) and (if_pct >= 0.75):
        agreement = "High Consensus (Theft)"
    elif (p_sup < watch_thr) and (p_knn < watch_thr) and (if_pct < 0.75):
        agreement = "High Consensus (Honest)"
    else:
        agreement = "Mixed Signals"

    knn_name = f"v{str(bundle.get('version', '2'))[0]}_knn_{X_full.shape[1]}feat"
    return {
        "supervised_v2": {
            "model": str(bundle["model_name"]),
            "probability": round(p_sup, 5),
            "tier": _classify_tier(p_sup, cutoffs),
        },
        "knn_neighbor": {
            "model": knn_name,
            "probability": round(p_knn, 5),
            "tier": _classify_tier(p_knn, cutoffs),
        },
        "unsupervised_iforest": {
            "model": "IsolationForest (unlabelled pool)",
            "raw_score": round(if_score, 5),
            "percentile": round(if_pct, 4),
            "tier": "High" if if_pct >= 0.95 else ("Watchlist" if if_pct >= 0.85 else "Low"),
        },
        "novel_anomaly_alert": novel_alert,
        "agreement": agreement,
    }


def three_model_consensus(df_single: pd.DataFrame) -> dict[str, object]:
    """Compare supervised winner, k-NN neighbor track, and unsupervised Isolation Forest."""
    row = _extract_single_row(df_single)
    bundle = _load_bundle()
    base_cols = _base_feature_columns(bundle)
    _, X_full, X_model = _extract_base_and_full(row, bundle)
    return _consensus_from_full(X_full, X_model, n_base_cols=len(base_cols))


def analyze_meter_full(
    df_single: pd.DataFrame,
    tariff_dzd_per_kwh: float = DEFAULT_TARIFF_DZD_PER_KWH,
    top_n_drivers: int = 8,
    conformal_alpha: float = 0.10,
) -> dict[str, object]:
    """Run cleaning, features, tamper impact, SHAP, twins, consensus, archetype, conformal & counterfactuals."""
    row = _extract_single_row(df_single)
    meter_id = str(row["CONS_NO"].iloc[0]) if "CONS_NO" in row.columns else str(row.index[0])

    raw_for_clean = row if "CONS_NO" in row.columns else row.reset_index()
    raw_days, cleaned_df = align_and_clean_v2(raw_for_clean)
    raw_series = raw_days.iloc[0]
    cleaned_series = cleaned_df.iloc[0]
    active = bool(is_active(cleaned_df).iloc[0])

    tamper_impact = estimate_tamper_impact(raw_series, cleaned_series, tariff_dzd_per_kwh=tariff_dzd_per_kwh)
    if not active:
        return {
            "cons_no": meter_id,
            "active": False,
            "predicted_probability": None,
            "risk_tier": "Not scorable",
            "tamper_impact": tamper_impact,
            "explanation": None,
            "nearest_twins": None,
            "consensus": None,
            "archetype": None,
            "conformal": None,
            "counterfactual": None,
        }

    bundle = _load_bundle()
    base_cols = _base_feature_columns(bundle)
    if len(base_cols) >= len(FEATURE_V3_COLUMNS):
        f_base = build_features_v3(raw_for_clean, cleaned_df=cleaned_df, raw_days=raw_days)
    else:
        f_base = build_features_v2(raw_for_clean, cleaned_df=cleaned_df, raw_days=raw_days)

    X_base = np.nan_to_num(f_base[base_cols].to_numpy(dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    X_full = bundle["unsup_featurizer"].transform(X_base)
    n_cols = int(bundle["n_model_features"])
    X_model = X_full[:, :n_cols]

    explanation = _explain_from_full(X_full, X_model, top_n=top_n_drivers)
    pred_prob = float(explanation["predicted_probability"])
    nearest_twins = _twins_from_full(X_full, meter_id=meter_id, k_thieves=3, k_honest=3)
    consensus = _consensus_from_full(X_full, X_model, n_base_cols=len(base_cols), pred_prob=pred_prob)

    archetype = (
        bundle["archetype_classifier"].predict_one(X_base[0])
        if "archetype_classifier" in bundle and bundle["archetype_classifier"] is not None
        else None
    )
    conformal = (
        bundle["conformal_calibrator"].predict_one(pred_prob, alpha=conformal_alpha)
        if "conformal_calibrator" in bundle and bundle["conformal_calibrator"] is not None
        else None
    )
    counterfactual = (
        generate_counterfactual(
            X_base[0],
            bundle["model"],
            n_cols,
            base_cols,
            bundle["honest_medians"],
            bundle["risk_cutoffs"],
            FEATURE_V3_LABELS,
            unsup_featurizer=bundle["unsup_featurizer"],
        )
        if "honest_medians" in bundle and bundle["honest_medians"] is not None
        else None
    )

    return {
        "cons_no": meter_id,
        "active": True,
        "predicted_probability": pred_prob,
        "risk_tier": explanation["risk_tier"],
        "tamper_impact": tamper_impact,
        "explanation": explanation,
        "nearest_twins": nearest_twins,
        "consensus": consensus,
        "archetype": archetype,
        "conformal": conformal,
        "counterfactual": counterfactual,
    }
