"""End-to-end classical ML v2 training, ablation, calibration, and evaluation script.

Strictly follows split hygiene:
  - UnsupervisedGridFeaturizer fits ONLY on the 24,988 active `unlabelled` meters.
  - All candidate selection uses 5-fold StratifiedKFold CV `average_precision_score` on `labelled` (2,716 rows).
  - `val` (3,995 rows) confirms generalization, checks calibration & vacation false-alarms, and freezes thresholds.
  - `test` (7,914 rows) is scored ONCE by the single CV-selected winning model.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from lightgbm import LGBMClassifier
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer
from xgboost import XGBClassifier

from src.evaluation import evaluate
from src.features import FEATURE_COLUMNS
from src.features_v2 import FEATURE_V2_COLUMNS, build_features_v2
from src.unsupervised_features import ALL_V2_FEATURE_COLUMNS, UNSUP_FEATURE_COLUMNS, UnsupervisedGridFeaturizer

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
FEATURES_V2_PATH = ROOT / "data" / "processed" / "features_v2.csv"
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "report" / "results"
BUNDLE_PATH = MODELS_DIR / "model_v2_bundle.joblib"
META_PATH = MODELS_DIR / "model_v2_meta.json"
CV_VAL_CSV = RESULTS_DIR / "v2_cv_and_val_comparison.csv"
FINAL_TEST_CSV = RESULTS_DIR / "v2_final_test_results.csv"


def expected_calibration_error(y_true: np.ndarray, y_proba: np.ndarray, n_bins: int = 10) -> float:
    """Compute 10-bin Expected Calibration Error (ECE)."""
    y_t = np.asarray(y_true, dtype=float)
    y_p = np.asarray(y_proba, dtype=float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_t)
    if n == 0:
        return 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_p >= lo) & (y_p <= hi if i == n_bins - 1 else y_p < hi)
        if mask.any():
            ece += (mask.sum() / n) * abs(float(y_t[mask].mean()) - float(y_p[mask].mean()))
    return float(ece)


def optimal_f1_threshold(y_true: np.ndarray, y_proba: np.ndarray) -> float:
    """Pick the probability threshold maximizing F1 on a reference split (e.g., val)."""
    precision, recall, thresholds = precision_recall_curve(y_true, y_proba)
    if len(thresholds) == 0:
        return 0.5
    f1_scores = np.divide(
        2 * precision[:-1] * recall[:-1],
        precision[:-1] + recall[:-1],
        out=np.zeros_like(thresholds, dtype=float),
        where=(precision[:-1] + recall[:-1]) > 0,
    )
    best_idx = int(np.argmax(f1_scores))
    return float(thresholds[best_idx])


def load_or_build_features_v2(force_recompute: bool = False) -> pd.DataFrame:
    """Load cached 36-feature table or extract it from data/raw/data.csv."""
    if not force_recompute and FEATURES_V2_PATH.exists():
        cached = pd.read_csv(FEATURES_V2_PATH, index_col="CONS_NO")
        if list(cached.columns) == list(FEATURE_V2_COLUMNS) and len(cached) == 42372:
            print(f"Loaded cached features_v2 from {FEATURES_V2_PATH} ({cached.shape}).", flush=True)
            return cached

    t0 = time.perf_counter()
    print(f"Extracting 36 v2 features from {RAW_DATA_PATH}...", flush=True)
    raw_df = pd.read_csv(RAW_DATA_PATH)
    feats = build_features_v2(raw_df)
    FEATURES_V2_PATH.parent.mkdir(parents=True, exist_ok=True)
    feats.to_csv(FEATURES_V2_PATH)
    dt = time.perf_counter() - t0
    print(f"Extracted and saved {feats.shape} to {FEATURES_V2_PATH} in {dt:.2f}s.", flush=True)
    return feats


def _make_lgbm() -> LGBMClassifier:
    return LGBMClassifier(
        n_estimators=250,
        learning_rate=0.03,
        num_leaves=15,
        max_depth=4,
        min_child_samples=35,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        random_state=42,
        verbose=-1,
        n_jobs=-1,
    )


def _make_xgb() -> XGBClassifier:
    return XGBClassifier(
        n_estimators=250,
        learning_rate=0.03,
        max_depth=3,
        min_child_weight=12,
        subsample=0.8,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )


def _make_hgb() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.04,
        max_leaf_nodes=15,
        min_samples_leaf=35,
        l2_regularization=5.0,
        random_state=42,
    )


def _make_et() -> ExtraTreesClassifier:
    return ExtraTreesClassifier(
        n_estimators=250,
        min_samples_leaf=15,
        max_features="sqrt",
        random_state=42,
        n_jobs=-1,
    )


def _make_logreg():
    return make_pipeline(
        PowerTransformer(),
        LogisticRegression(C=0.2, max_iter=1000, random_state=42),
    )


def _make_knn():
    return make_pipeline(
        PowerTransformer(),
        KNeighborsClassifier(n_neighbors=150, weights="distance", n_jobs=1),
    )


def _set_single_thread(obj: object, visited: set[int] | None = None) -> None:
    """Recursively set n_jobs=1 across fitted scikit-learn pipelines, ensembles, and calibrators."""
    if obj is None:
        return
    if visited is None:
        visited = set()
    oid = id(obj)
    if oid in visited:
        return
    visited.add(oid)

    if hasattr(obj, "n_jobs"):
        try:
            setattr(obj, "n_jobs", 1)
        except Exception:
            pass

    for attr in ("estimator", "base_estimator", "named_estimators_", "named_steps"):
        if hasattr(obj, attr):
            val = getattr(obj, attr)
            if isinstance(val, dict):
                for sub in val.values():
                    _set_single_thread(sub, visited)
            else:
                _set_single_thread(val, visited)

    for list_attr in ("estimators", "estimators_", "calibrated_classifiers_", "steps"):
        if hasattr(obj, list_attr):
            items = getattr(obj, list_attr)
            if isinstance(items, (list, tuple)):
                for item in items:
                    if isinstance(item, tuple) and len(item) == 2:
                        _set_single_thread(item[1], visited)
                    else:
                        _set_single_thread(item, visited)


def _make_calibrated_ensemble() -> VotingClassifier:
    return VotingClassifier(
        estimators=[
            ("lgbm", CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3)),
            ("xgb", CalibratedClassifierCV(_make_xgb(), method="sigmoid", cv=3)),
            ("et", CalibratedClassifierCV(_make_et(), method="sigmoid", cv=3)),
            ("logreg", _make_logreg()),
            ("knn", CalibratedClassifierCV(_make_knn(), method="sigmoid", cv=3)),
        ],
        voting="soft",
        weights=[2.0, 2.0, 1.0, 1.0, 1.0],
    )


def _make_ssl_student() -> VotingClassifier:
    """Tree-based soft ensemble supporting per-sample confidence weights."""
    return VotingClassifier(
        estimators=[
            ("lgbm", CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3)),
            ("xgb", CalibratedClassifierCV(_make_xgb(), method="sigmoid", cv=3)),
            ("et", CalibratedClassifierCV(_make_et(), method="sigmoid", cv=3)),
        ],
        voting="soft",
        weights=[2.0, 2.0, 1.0],
    )


def _fit_with_conservative_ssl(
    X_lab: np.ndarray,
    y_lab: np.ndarray,
    X_unlab: np.ndarray,
) -> VotingClassifier | CalibratedClassifierCV:
    """Two-stage conservative SSL: score unlabelled pool with fast LGBM teacher, add top rows at 0.25 weight."""
    teacher = CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3)
    teacher.fit(X_lab, y_lab)
    p_unlab = teacher.predict_proba(X_unlab)[:, 1]

    thief_idx = np.where(p_unlab >= 0.70)[0]
    if len(thief_idx) > 100:
        thief_idx = thief_idx[np.argsort(p_unlab[thief_idx])[::-1][:100]]

    honest_idx = np.where(p_unlab <= 0.03)[0]
    if len(honest_idx) > 1500:
        honest_idx = honest_idx[np.argsort(p_unlab[honest_idx])[:1500]]

    if len(thief_idx) == 0 and len(honest_idx) == 0:
        return teacher

    pseudo_idx = np.concatenate([thief_idx, honest_idx])
    pseudo_y = np.concatenate([
        np.ones(len(thief_idx), dtype=int),
        np.zeros(len(honest_idx), dtype=int),
    ])
    X_comb = np.vstack([X_lab, X_unlab[pseudo_idx]])
    y_comb = np.concatenate([y_lab, pseudo_y])
    weights = np.concatenate([
        np.ones(len(y_lab), dtype=float),
        np.full(len(pseudo_y), 0.25, dtype=float),
    ])

    student = _make_ssl_student()
    student.fit(X_comb, y_comb, sample_weight=weights)
    return student


def build_candidate_specs() -> list[tuple[str, int, callable, str]]:
    """Return ordered list of (name, n_cols, factory_fn, description)."""
    return [
        (
            "v1_knn_13feat",
            13,
            _make_knn,
            "v1 baseline: PowerTransformer + kNN(150, distance) on 13 features",
        ),
        (
            "v2_knn_45feat",
            45,
            lambda: CalibratedClassifierCV(_make_knn(), method="sigmoid", cv=3),
            "Calibrated kNN(150, distance) on 36 base + 9 unlabelled features",
        ),
        (
            "v2_logreg_45feat",
            45,
            _make_logreg,
            "PowerTransformer + LogisticRegression(C=0.2) on 45 features",
        ),
        (
            "v2_hgb_36feat",
            36,
            lambda: CalibratedClassifierCV(_make_hgb(), method="sigmoid", cv=3),
            "Ablation: Calibrated HistGradientBoosting on 36 features (no unlabelled)",
        ),
        (
            "v2_hgb_45feat",
            45,
            lambda: CalibratedClassifierCV(_make_hgb(), method="sigmoid", cv=3),
            "Calibrated HistGradientBoosting on 45 features (+9 unlabelled)",
        ),
        (
            "v2_lgbm_36feat",
            36,
            lambda: CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3),
            "Ablation: Calibrated LightGBM on 36 features (no unlabelled)",
        ),
        (
            "v2_lgbm_45feat",
            45,
            lambda: CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3),
            "Calibrated LightGBM on 45 features (+9 unlabelled)",
        ),
        (
            "v2_xgb_45feat",
            45,
            lambda: CalibratedClassifierCV(_make_xgb(), method="sigmoid", cv=3),
            "Calibrated XGBoost on 45 features (+9 unlabelled)",
        ),
        (
            "v2_extratrees_45feat",
            45,
            lambda: CalibratedClassifierCV(_make_et(), method="sigmoid", cv=3),
            "Calibrated ExtraTrees(250) on 45 features (+9 unlabelled)",
        ),
        (
            "v2_calibrated_ensemble",
            45,
            _make_calibrated_ensemble,
            "Weighted soft VotingClassifier (Calibrated LGBM+XGB+ET+LogReg+kNN) on 45 features",
        ),
    ]


def evaluate_candidate_cv_and_val(
    name: str,
    n_cols: int,
    factory_fn: callable,
    description: str,
    X_lab_full: np.ndarray,
    y_lab: np.ndarray,
    X_val_full: np.ndarray,
    y_val: np.ndarray,
    vac_mask_val: np.ndarray,
    skf: StratifiedKFold,
    X_unlab_full: np.ndarray | None = None,
    is_ssl: bool = False,
) -> tuple[dict[str, object], object]:
    """Run 5-fold CV on `labelled` and confirm calibration/metrics on `val`."""
    t0 = time.perf_counter()
    X_lab = X_lab_full[:, :n_cols]
    X_val = X_val_full[:, :n_cols]

    oof_proba = np.zeros(len(y_lab), dtype=float)
    fold_aps: list[float] = []
    for tr_idx, va_idx in skf.split(X_lab, y_lab):
        if is_ssl:
            assert X_unlab_full is not None
            est = _fit_with_conservative_ssl(X_lab[tr_idx], y_lab[tr_idx], X_unlab_full[:, :n_cols])
        else:
            est = factory_fn()
            est.fit(X_lab[tr_idx], y_lab[tr_idx])
        p_fold = est.predict_proba(X_lab[va_idx])[:, 1]
        oof_proba[va_idx] = p_fold
        fold_aps.append(float(average_precision_score(y_lab[va_idx], p_fold)))

    cv_ap_oof = float(average_precision_score(y_lab, oof_proba))
    cv_ap_mean = float(np.mean(fold_aps))
    cv_ap_std = float(np.std(fold_aps, ddof=1))
    cv_roc = float(roc_auc_score(y_lab, oof_proba))

    # Fit on full `labelled` split and score `val`
    if is_ssl:
        assert X_unlab_full is not None
        full_est = _fit_with_conservative_ssl(X_lab, y_lab, X_unlab_full[:, :n_cols])
    else:
        full_est = factory_fn()
        full_est.fit(X_lab, y_lab)

    val_proba = full_est.predict_proba(X_val)[:, 1]
    val_ap = float(average_precision_score(y_val, val_proba))
    val_eval = evaluate(y_val, val_proba, threshold=optimal_f1_threshold(y_val, val_proba))
    val_brier = float(brier_score_loss(y_val, val_proba))
    val_ece = expected_calibration_error(y_val, val_proba)

    watch_thr = optimal_f1_threshold(y_val, val_proba)
    high_thr = float(np.sort(val_proba)[::-1][min(99, len(val_proba) - 1)])
    vac_fa_high = float((val_proba[vac_mask_val] >= high_thr).mean() * 100.0) if vac_mask_val.any() else 0.0
    vac_fa_watch = float((val_proba[vac_mask_val] >= watch_thr).mean() * 100.0) if vac_mask_val.any() else 0.0
    elapsed = time.perf_counter() - t0

    row = {
        "model": name,
        "n_features": n_cols,
        "description": description,
        "cv_ap_oof": round(cv_ap_oof, 4),
        "cv_ap_mean": round(cv_ap_mean, 4),
        "cv_ap_std": round(cv_ap_std, 4),
        "cv_roc_auc": round(cv_roc, 4),
        "val_ap": round(val_ap, 4),
        "val_pr_auc_trap": val_eval["pr_auc"],
        "val_roc_auc": val_eval["roc_auc"],
        "val_top100_hits": val_eval["top100_hits"],
        "val_f1_opt": val_eval["f1"],
        "val_brier": round(val_brier, 4),
        "val_ece": round(val_ece, 4),
        "val_watch_thr": round(watch_thr, 4),
        "val_high_thr": round(high_thr, 4),
        "vac_fa_high_pct": round(vac_fa_high, 2),
        "vac_fa_watch_pct": round(vac_fa_watch, 2),
        "elapsed_s": round(elapsed, 2),
    }
    print(
        f"[{name:24s}] CV AP={cv_ap_oof:.4f} ({cv_ap_mean:.4f}+/-{cv_ap_std:.4f}) | "
        f"Val AP={val_ap:.4f} Top100={val_eval['top100_hits']:.3f} ROC={val_eval['roc_auc']:.4f} "
        f"ECE={val_ece:.4f} VacFA@High={vac_fa_high:.2f}% ({elapsed:.1f}s)",
        flush=True,
    )
    return row, full_est


def run_training(force_recompute_features: bool = False) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    feats_36 = load_or_build_features_v2(force_recompute=force_recompute_features)
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    labels = pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]

    # Align indices identically
    feats_36 = feats_36.reindex(split_df.index)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)

    unlab_mask = split_df["split"].eq("unlabelled") & active
    lab_mask = split_df["split"].eq("labelled") & active
    val_mask = split_df["split"].eq("val") & active
    test_mask = split_df["split"].eq("test") & active

    print(
        f"Active splits -> unlabelled: {int(unlab_mask.sum()):,}, labelled: {int(lab_mask.sum()):,} "
        f"(thieves={int(labels[lab_mask].sum())}), val: {int(val_mask.sum()):,} "
        f"(thieves={int(labels[val_mask].sum())}), test: {int(test_mask.sum()):,} "
        f"(thieves={int(labels[test_mask].sum())}) [CLOSED]",
        flush=True,
    )

    # Fit UnsupervisedGridFeaturizer strictly on active unlabelled meters
    t0 = time.perf_counter()
    unsup_featurizer = UnsupervisedGridFeaturizer()
    X_unlab_36 = feats_36.loc[unlab_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64)
    unsup_featurizer.fit(X_unlab_36)
    print(f"Fitted UnsupervisedGridFeaturizer on {len(X_unlab_36):,} unlabelled meters in {time.perf_counter() - t0:.2f}s.", flush=True)

    X_unlab_45 = unsup_featurizer.transform(X_unlab_36)
    X_lab_45 = unsup_featurizer.transform(feats_36.loc[lab_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)

    X_val_45 = unsup_featurizer.transform(feats_36.loc[val_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    y_val = labels.loc[val_mask].to_numpy(dtype=int)
    val_df_36 = feats_36.loc[val_mask, list(FEATURE_V2_COLUMNS)]
    vac_mask_val = (
        (y_val == 0)
        & (val_df_36["drop_longest_low_run"].to_numpy() >= 14.0)
        & (val_df_36["drop_recovery_index"].to_numpy() >= 0.75)
        & (val_df_36["drop_recovery_index"].to_numpy() <= 1.25)
    )
    print(f"Validation vacation-like honest cohort: {int(vac_mask_val.sum())} meters.", flush=True)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    rows: list[dict[str, object]] = []
    fitted_models: dict[str, tuple[object, int]] = {}

    for name, n_cols, factory_fn, desc in build_candidate_specs():
        row, est = evaluate_candidate_cv_and_val(
            name=name,
            n_cols=n_cols,
            factory_fn=factory_fn,
            description=desc,
            X_lab_full=X_lab_45,
            y_lab=y_lab,
            X_val_full=X_val_45,
            y_val=y_val,
            vac_mask_val=vac_mask_val,
            skf=skf,
        )
        rows.append(row)
        fitted_models[name] = (est, n_cols)

    # Conservative SSL candidate evaluated cleanly inside each fold
    ssl_row, ssl_est = evaluate_candidate_cv_and_val(
        name="v2_calibrated_ssl_ensemble",
        n_cols=45,
        factory_fn=_make_calibrated_ensemble,
        description="Two-stage conservative SSL ensemble (+high-conf pseudo-labels at 0.25 weight)",
        X_lab_full=X_lab_45,
        y_lab=y_lab,
        X_val_full=X_val_45,
        y_val=y_val,
        vac_mask_val=vac_mask_val,
        skf=skf,
        X_unlab_full=X_unlab_45,
        is_ssl=True,
    )
    rows.append(ssl_row)
    fitted_models["v2_calibrated_ssl_ensemble"] = (ssl_est, 45)

    comp_df = pd.DataFrame(rows).sort_values(["cv_ap_oof", "val_ap", "val_top100_hits"], ascending=False).reset_index(drop=True)
    comp_df.to_csv(CV_VAL_CSV, index=False)
    print(f"\nSaved comparison table to {CV_VAL_CSV}", flush=True)

    # Strictly select winner by highest 5-fold CV average_precision_score (excluding SSL unless strictly > supervised ensemble)
    sup_best = comp_df[comp_df["model"].ne("v2_calibrated_ssl_ensemble")].iloc[0]
    if ssl_row["cv_ap_oof"] > sup_best["cv_ap_oof"]:
        winner_row = comp_df[comp_df["model"].eq("v2_calibrated_ssl_ensemble")].iloc[0]
    else:
        winner_row = sup_best

    winner_name = str(winner_row["model"])
    winner_model, winner_n_cols = fitted_models[winner_name]
    watch_thr = float(winner_row["val_watch_thr"])
    high_thr = float(winner_row["val_high_thr"])
    print(f"\n>>> Selected v2 winner by 5-fold CV AP: {winner_name} (CV AP={winner_row['cv_ap_oof']:.4f}, Val AP={winner_row['val_ap']:.4f}, Top-100={winner_row['val_top100_hits']:.3f})", flush=True)

    # Single untouched test run on the single selected winning model
    X_test_45 = unsup_featurizer.transform(feats_36.loc[test_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    y_test = labels.loc[test_mask].to_numpy(dtype=int)
    test_proba = winner_model.predict_proba(X_test_45[:, :winner_n_cols])[:, 1]
    test_ap = float(average_precision_score(y_test, test_proba))
    test_eval = evaluate(y_test, test_proba, threshold=watch_thr)
    test_brier = float(brier_score_loss(y_test, test_proba))
    test_ece = expected_calibration_error(y_test, test_proba)
    test_df_36 = feats_36.loc[test_mask, list(FEATURE_V2_COLUMNS)]
    vac_mask_test = (
        (y_test == 0)
        & (test_df_36["drop_longest_low_run"].to_numpy() >= 14.0)
        & (test_df_36["drop_recovery_index"].to_numpy() >= 0.75)
        & (test_df_36["drop_recovery_index"].to_numpy() <= 1.25)
    )
    test_vac_fa_high = float((test_proba[vac_mask_test] >= high_thr).mean() * 100.0) if vac_mask_test.any() else 0.0

    val_proba_win = winner_model.predict_proba(X_val_45[:, :winner_n_cols])[:, 1]
    val_eval_win = evaluate(y_val, val_proba_win, threshold=watch_thr)

    final_rows = [
        {
            "split": "val",
            "n_meters": int(len(y_val)),
            "n_thieves": int(y_val.sum()),
            "base_rate": round(float(y_val.mean()), 4),
            "model": winner_name,
            "watch_threshold": round(watch_thr, 4),
            "high_threshold": round(high_thr, 4),
            "ap": round(float(winner_row["val_ap"]), 4),
            "pr_auc": val_eval_win["pr_auc"],
            "f1": val_eval_win["f1"],
            "roc_auc": val_eval_win["roc_auc"],
            "top100_hits": val_eval_win["top100_hits"],
            "brier": round(float(winner_row["val_brier"]), 4),
            "ece": round(float(winner_row["val_ece"]), 4),
            "vac_fa_high_pct": round(float(winner_row["vac_fa_high_pct"]), 2),
        },
        {
            "split": "test",
            "n_meters": int(len(y_test)),
            "n_thieves": int(y_test.sum()),
            "base_rate": round(float(y_test.mean()), 4),
            "model": winner_name,
            "watch_threshold": round(watch_thr, 4),
            "high_threshold": round(high_thr, 4),
            "ap": round(test_ap, 4),
            "pr_auc": test_eval["pr_auc"],
            "f1": test_eval["f1"],
            "roc_auc": test_eval["roc_auc"],
            "top100_hits": test_eval["top100_hits"],
            "brier": round(test_brier, 4),
            "ece": round(test_ece, 4),
            "vac_fa_high_pct": round(test_vac_fa_high, 2),
        },
    ]
    pd.DataFrame(final_rows).to_csv(FINAL_TEST_CSV, index=False)
    print(
        f"Untouched test (1 run): AP={test_ap:.4f} | PR-AUC={test_eval['pr_auc']:.4f} | "
        f"Top-100={test_eval['top100_hits']:.3f} ({test_eval['top100_hits']/y_test.mean():.2f}x lift) | "
        f"ROC={test_eval['roc_auc']:.4f} | ECE={test_ece:.4f} | VacFA@High={test_vac_fa_high:.2f}%",
        flush=True,
    )

    # Fit dedicated TreeSHAP explainer model + k-NN consensus model + Nearest Twin reference
    tree_explainer_model = _make_lgbm()
    tree_explainer_model.fit(X_lab_45, y_lab)

    knn_model, _ = fitted_models["v2_knn_45feat"]

    _set_single_thread(winner_model)
    _set_single_thread(tree_explainer_model)
    _set_single_thread(knn_model)

    twin_scaler = PowerTransformer()
    twin_X_scaled = np.clip(
        np.nan_to_num(twin_scaler.fit_transform(X_lab_45), nan=0.0, posinf=15.0, neginf=-15.0),
        -15.0,
        15.0,
    ).astype(np.float32)

    lab_ids = feats_36.index[lab_mask].astype(str).tolist()
    twin_summary = feats_36.loc[lab_mask, ["lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"]].copy()
    twin_summary.index = twin_summary.index.astype(str)
    twin_summary["FLAG"] = y_lab.astype(int)

    bundle = {
        "version": "2.0",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "feature_v2_columns": list(FEATURE_V2_COLUMNS),
        "unsup_columns": list(UNSUP_FEATURE_COLUMNS),
        "all_columns": list(ALL_V2_FEATURE_COLUMNS),
        "unsup_featurizer": unsup_featurizer,
        "model": winner_model,
        "n_model_features": int(winner_n_cols),
        "tree_explainer_model": tree_explainer_model,
        "knn_model": knn_model,
        "twin_scaler": twin_scaler,
        "twin_X_scaled": twin_X_scaled,
        "twin_ids": lab_ids,
        "twin_y": y_lab.astype(np.int8),
        "twin_summary": twin_summary,
        "risk_cutoffs": {
            "High": round(high_thr, 4),
            "Watchlist": round(watch_thr, 4),
        },
        "val_metrics": final_rows[0],
        "test_metrics": final_rows[1],
        "sklearn_version": sklearn.__version__,
    }
    joblib.dump(bundle, BUNDLE_PATH, compress=3)

    meta = {
        "version": "2.0",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "sklearn_version": sklearn.__version__,
        "n_base_features": len(FEATURE_V2_COLUMNS),
        "n_unsup_features": len(UNSUP_FEATURE_COLUMNS),
        "n_total_features": len(ALL_V2_FEATURE_COLUMNS),
        "n_model_features": int(winner_n_cols),
        "feature_v2_columns": list(FEATURE_V2_COLUMNS),
        "all_columns": list(ALL_V2_FEATURE_COLUMNS),
        "unlabelled_rows": int(len(X_unlab_36)),
        "train_rows": int(len(y_lab)),
        "train_thieves": int(y_lab.sum()),
        "risk_cutoffs": {
            "High": round(high_thr, 4),
            "Watchlist": round(watch_thr, 4),
        },
        "cv_ap_oof": float(winner_row["cv_ap_oof"]),
        "cv_ap_mean": float(winner_row["cv_ap_mean"]),
        "cv_ap_std": float(winner_row["cv_ap_std"]),
        "val_metrics": final_rows[0],
        "test_metrics": final_rows[1],
    }
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved bundle to {BUNDLE_PATH} ({BUNDLE_PATH.stat().st_size / 1e6:.2f} MB) and metadata to {META_PATH}.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate v2 ML theft-detection models.")
    parser.add_argument("--recompute-features", action="store_true", help="Force re-extraction of features_v2.csv.")
    args = parser.parse_args()
    run_training(force_recompute_features=args.recompute_features)
