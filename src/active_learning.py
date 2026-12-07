"""Human-in-the-loop Active Learning query selection, live refitting, and offline benchmark curve."""
from __future__ import annotations

import functools
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

from src.evaluation import evaluate
from src.features_v2 import FEATURE_V2_COLUMNS
from src.features_v3 import FEATURE_V3_COLUMNS

ROOT = Path(__file__).resolve().parent.parent
V3_BUNDLE_PATH = ROOT / "models" / "model_v3_bundle.joblib"
V2_BUNDLE_PATH = ROOT / "models" / "model_v2_bundle.joblib"
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
FEATURES_V3_PATH = ROOT / "data" / "processed" / "features_v3.csv"
FEATURES_V2_PATH = ROOT / "data" / "processed" / "features_v2.csv"
AL_CURVE_CSV = ROOT / "report" / "results" / "v2_active_learning_curve.csv"


@functools.lru_cache(maxsize=1)
def _load_bundle() -> dict[str, object]:
    if V3_BUNDLE_PATH.exists():
        return joblib.load(V3_BUNDLE_PATH)
    return joblib.load(V2_BUNDLE_PATH)


@functools.lru_cache(maxsize=1)
def _load_split_and_labels() -> tuple[pd.DataFrame, pd.Series]:
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    labels = pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
    return split_df, labels.reindex(split_df.index).astype(int)


@functools.lru_cache(maxsize=1)
def _load_cached_features() -> pd.DataFrame:
    bundle = _load_bundle()
    base_cols = _active_base_cols(bundle)
    if len(base_cols) >= len(FEATURE_V3_COLUMNS) and FEATURES_V3_PATH.exists():
        return pd.read_csv(FEATURES_V3_PATH, index_col="CONS_NO")
    return pd.read_csv(FEATURES_V2_PATH, index_col="CONS_NO")


def _active_base_cols(bundle: dict[str, object]) -> list[str]:
    if "feature_columns" in bundle:
        return list(bundle["feature_columns"])
    return list(bundle.get("feature_v2_columns", FEATURE_V2_COLUMNS))


@functools.lru_cache(maxsize=1)
def _baseline_val_state() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, float]]:
    """Precompute and cache labelled/val transformed matrices and baseline val metrics."""
    bundle = _load_bundle()
    unsup_featurizer = bundle["unsup_featurizer"]
    base_cols = _active_base_cols(bundle)
    split_df, labels = _load_split_and_labels()
    feats_df = _load_cached_features().reindex(split_df.index)
    active = split_df["active"].astype(bool)

    lab_mask = split_df["split"].eq("labelled") & active
    val_mask = split_df["split"].eq("val") & active

    X_lab_ext = unsup_featurizer.transform(feats_df.loc[lab_mask, base_cols].to_numpy(dtype=np.float64))
    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)
    X_val_ext = unsup_featurizer.transform(feats_df.loc[val_mask, base_cols].to_numpy(dtype=np.float64))
    y_val = labels.loc[val_mask].to_numpy(dtype=int)

    base_model = _fast_lgbm()
    base_model.fit(X_lab_ext, y_lab)
    p_val_before = base_model.predict_proba(X_val_ext)[:, 1]
    before_eval = evaluate(y_val, p_val_before, threshold=float(bundle["risk_cutoffs"]["Watchlist"]))
    before_metrics = {
        "ap": round(float(average_precision_score(y_val, p_val_before)), 4),
        "pr_auc": before_eval["pr_auc"],
        "roc_auc": before_eval["roc_auc"],
        "top100_hits": before_eval["top100_hits"],
    }
    return X_lab_ext, y_lab, X_val_ext, y_val, before_metrics


def _fast_lgbm() -> LGBMClassifier:
    return LGBMClassifier(
        n_estimators=150,
        learning_rate=0.04,
        num_leaves=15,
        max_depth=4,
        min_child_samples=30,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        random_state=42,
        verbose=-1,
        n_jobs=1,
    )


def suggest_next_queries(
    cons_nos: list[str] | pd.Series | np.ndarray,
    proba: list[float] | pd.Series | np.ndarray,
    iforest_pct: list[float] | pd.Series | np.ndarray | None = None,
    n: int = 10,
    strategy: str = "uncertainty",
    exclude_ids: set[str] | list[str] | None = None,
) -> list[dict[str, object]]:
    """Suggest the next batch of unlabelled meters for field inspection under a query strategy."""
    ids = np.asarray(cons_nos, dtype=str)
    p = np.clip(np.asarray(proba, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    ifp = np.asarray(iforest_pct, dtype=np.float64) if iforest_pct is not None else None

    excluded = set(str(x) for x in exclude_ids) if exclude_ids else set()
    keep = np.array([cid not in excluded for cid in ids], dtype=bool)
    if not keep.any():
        return []

    strat = strategy.lower().strip()
    if strat == "high_risk":
        scores = p
    elif strat == "disagreement" and ifp is not None:
        order_ranks = np.argsort(np.argsort(p)) / max(len(p) - 1, 1)
        scores = np.abs(order_ranks - ifp)
    else:
        strat = "uncertainty"
        scores = -(p * np.log2(p) + (1.0 - p) * np.log2(1.0 - p))

    cand_idx = np.where(keep)[0]
    chosen = cand_idx[np.argsort(scores[cand_idx])[::-1][: max(1, int(n))]]

    out: list[dict[str, object]] = []
    for rank, idx in enumerate(chosen, 1):
        out.append({
            "rank": rank,
            "cons_no": str(ids[idx]),
            "probability": round(float(p[idx]), 5),
            "iforest_percentile": round(float(ifp[idx]), 4) if ifp is not None else None,
            "strategy_score": round(float(scores[idx]), 5),
            "strategy": strat,
        })
    return out


def retrain_with_feedback(
    feedback_records: list[dict[str, object]],
    features_v2_df: pd.DataFrame | None = None,
) -> dict[str, object]:
    """Append field-verified feedback labels and refit a fast classifier in <1s."""
    t0 = time.perf_counter()
    bundle = _load_bundle()
    unsup_featurizer = bundle["unsup_featurizer"]
    base_cols = _active_base_cols(bundle)
    split_df, _ = _load_split_and_labels()
    feats_df = (_load_cached_features() if features_v2_df is None else features_v2_df).reindex(split_df.index)

    active = split_df["active"].astype(bool)
    lab_mask = split_df["split"].eq("labelled") & active
    protected_ids = set(split_df.index[split_df["split"].isin(["val", "test"])].astype(str))

    X_lab_ext, y_lab_orig, X_val_ext, y_val, before_metrics = _baseline_val_state()
    lab_ids = feats_df.index[lab_mask].astype(str).tolist()
    lab_pos = {cid: idx for idx, cid in enumerate(lab_ids)}
    y_lab_arr = y_lab_orig.copy()

    extra_ids: list[str] = []
    extra_labels: list[int] = []
    n_valid = 0
    for rec in feedback_records:
        cid = str(rec["cons_no"])
        if cid in feats_df.index and cid not in protected_ids:
            lbl = 1 if int(rec["label"]) == 1 else 0
            n_valid += 1
            if cid in lab_pos:
                y_lab_arr[lab_pos[cid]] = lbl
            else:
                extra_ids.append(cid)
                extra_labels.append(lbl)

    if extra_ids:
        X_extra_ext = unsup_featurizer.transform(
            feats_df.loc[extra_ids, base_cols].to_numpy(dtype=np.float64)
        )
        X_comb_ext = np.vstack([X_lab_ext, X_extra_ext])
        y_comb = np.concatenate([y_lab_arr, np.array(extra_labels, dtype=int)])
    else:
        X_comb_ext = X_lab_ext
        y_comb = y_lab_arr

    updated_model = _fast_lgbm()
    updated_model.fit(X_comb_ext, y_comb)
    p_val_after = updated_model.predict_proba(X_val_ext)[:, 1]
    after_eval = evaluate(y_val, p_val_after, threshold=float(bundle["risk_cutoffs"]["Watchlist"]))
    after_metrics = {
        "ap": round(float(average_precision_score(y_val, p_val_after)), 4),
        "pr_auc": after_eval["pr_auc"],
        "roc_auc": after_eval["roc_auc"],
        "top100_hits": after_eval["top100_hits"],
    }

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "n_added": n_valid,
        "total_labelled": int(len(y_comb)),
        "before_metrics": before_metrics,
        "after_metrics": after_metrics,
        "elapsed_ms": round(elapsed_ms, 1),
        "model": updated_model,
    }


def simulate_active_learning_curve(
    n_rounds: int = 6,
    batch_size: int = 25,
    seed: int = 42,
) -> pd.DataFrame:
    """Compare Uncertainty Sampling, High-Risk Querying, and Random Audits on the unlabelled pool."""
    bundle = _load_bundle()
    unsup_featurizer = bundle["unsup_featurizer"]
    base_cols = _active_base_cols(bundle)
    watch_thr = float(bundle["risk_cutoffs"]["Watchlist"])

    split_df, labels = _load_split_and_labels()
    feats_df = _load_cached_features().reindex(split_df.index)
    active = split_df["active"].astype(bool)

    lab_mask = split_df["split"].eq("labelled") & active
    unlab_mask = split_df["split"].eq("unlabelled") & active
    val_mask = split_df["split"].eq("val") & active

    X_lab_45 = unsup_featurizer.transform(feats_df.loc[lab_mask, base_cols].to_numpy(dtype=np.float64))
    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)

    X_pool_45 = unsup_featurizer.transform(feats_df.loc[unlab_mask, base_cols].to_numpy(dtype=np.float64))
    y_pool = labels.loc[unlab_mask].to_numpy(dtype=int)

    X_val_45 = unsup_featurizer.transform(feats_df.loc[val_mask, base_cols].to_numpy(dtype=np.float64))
    y_val = labels.loc[val_mask].to_numpy(dtype=int)

    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []

    for strategy in ("uncertainty", "high_risk", "random"):
        X_cur = X_lab_45.copy()
        y_cur = y_lab.copy()
        available = np.ones(len(y_pool), dtype=bool)
        cum_found = 0

        for rnd in range(n_rounds + 1):
            clf = _fast_lgbm()
            clf.fit(X_cur, y_cur)
            p_val = clf.predict_proba(X_val_45)[:, 1]
            ev = evaluate(y_val, p_val, threshold=watch_thr)
            val_ap = float(average_precision_score(y_val, p_val))
            val_roc = float(roc_auc_score(y_val, p_val))

            rows.append({
                "round": rnd,
                "strategy": strategy,
                "total_labelled": int(len(y_cur)),
                "cumulative_audit_thieves": int(cum_found),
                "val_ap": round(val_ap, 4),
                "val_pr_auc_trap": ev["pr_auc"],
                "val_top100_hits": ev["top100_hits"],
                "val_roc_auc": round(val_roc, 4),
            })

            if rnd == n_rounds:
                break

            avail_idx = np.where(available)[0]
            k_pick = min(batch_size, len(avail_idx))
            if k_pick == 0:
                break

            if strategy == "random":
                picked = rng.choice(avail_idx, size=k_pick, replace=False)
            else:
                p_pool = np.clip(clf.predict_proba(X_pool_45[avail_idx])[:, 1], 1e-6, 1.0 - 1e-6)
                if strategy == "high_risk":
                    scores = p_pool
                else:
                    scores = -(p_pool * np.log2(p_pool) + (1.0 - p_pool) * np.log2(1.0 - p_pool))
                picked = avail_idx[np.argsort(scores)[::-1][:k_pick]]

            available[picked] = False
            cum_found += int(y_pool[picked].sum())
            X_cur = np.vstack([X_cur, X_pool_45[picked]])
            y_cur = np.concatenate([y_cur, y_pool[picked]])

    curve_df = pd.DataFrame(rows)
    AL_CURVE_CSV.parent.mkdir(parents=True, exist_ok=True)
    curve_df.to_csv(AL_CURVE_CSV, index=False)
    return curve_df
