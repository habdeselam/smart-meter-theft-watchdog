"""End-to-end classical ML v3 training, tuning, CatBoost/Stacking evaluation, and bundling.

Strictly follows split hygiene:
  - UnsupervisedGridFeaturizer fits ONLY on the 24,988 active `unlabelled` meters (54D -> 63D).
  - Drift reference & honest medians fit ONLY on `labelled + unlabelled` active meters.
  - TheftArchetypeClassifier fits ONLY on confirmed `labelled` thieves + top suspicious `unlabelled` meters.
  - All model selection uses 5-fold StratifiedKFold OOF `average_precision_score` on `labelled` (2,716 rows).
  - `val` (3,995 rows) confirms metrics, sets calibrated tiers, and calibrates MondrianConformalClassifier.
  - `test` (7,914 rows) is scored ONCE by the single CV-selected winning model (only if CV AP beats v2).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer
from xgboost import XGBClassifier

from src.archetypes import TheftArchetypeClassifier
from src.conformal import MondrianConformalClassifier
from src.evaluation import evaluate
from src.features_v3 import ALL_V3_FEATURE_COLUMNS, FEATURE_V3_COLUMNS, build_features_v3
from src.monitoring import fit_drift_reference
from src.train_v2 import expected_calibration_error, optimal_f1_threshold
from src.unsupervised_features import UNSUP_FEATURE_COLUMNS, UnsupervisedGridFeaturizer

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
FEATURES_V3_PATH = ROOT / "data" / "processed" / "features_v3.csv"
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "report" / "results"
BUNDLE_V3_PATH = MODELS_DIR / "model_v3_bundle.joblib"
META_V3_PATH = MODELS_DIR / "model_v3_meta.json"
CV_VAL_V3_CSV = RESULTS_DIR / "v3_cv_and_val_comparison.csv"
FINAL_TEST_V3_CSV = RESULTS_DIR / "v3_final_test_results.csv"


def load_or_build_features_v3(force_recompute: bool = False) -> pd.DataFrame:
    """Load cached 54-feature table or extract it from data/raw/data.csv."""
    if not force_recompute and FEATURES_V3_PATH.exists():
        cached = pd.read_csv(FEATURES_V3_PATH, index_col="CONS_NO")
        if list(cached.columns) == list(FEATURE_V3_COLUMNS) and len(cached) == 42372:
            print(f"Loaded cached features_v3 from {FEATURES_V3_PATH} ({cached.shape}).", flush=True)
            return cached

    t0 = time.perf_counter()
    print(f"Extracting 54 v3 features from {RAW_DATA_PATH}...", flush=True)
    raw_df = pd.read_csv(RAW_DATA_PATH)
    feats = build_features_v3(raw_df)
    FEATURES_V3_PATH.parent.mkdir(parents=True, exist_ok=True)
    feats.to_csv(FEATURES_V3_PATH)
    dt = time.perf_counter() - t0
    print(f"Extracted and saved {feats.shape} to {FEATURES_V3_PATH} in {dt:.2f}s.", flush=True)
    return feats


def _make_lgbm(**overrides) -> LGBMClassifier:
    params = dict(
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
    params.update(overrides)
    return LGBMClassifier(**params)


def _make_catboost() -> CatBoostClassifier:
    return CatBoostClassifier(
        iterations=450,
        learning_rate=0.03,
        depth=4,
        l2_leaf_reg=6.0,
        subsample=0.8,
        random_seed=42,
        verbose=0,
        thread_count=-1,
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


def _make_logreg(c_val: float = 0.15):
    return make_pipeline(
        PowerTransformer(),
        LogisticRegression(C=c_val, max_iter=1000, random_state=42),
    )


def _make_knn():
    return make_pipeline(
        PowerTransformer(),
        KNeighborsClassifier(n_neighbors=150, weights="distance", n_jobs=1),
    )


def _make_stacking() -> StackingClassifier:
    return StackingClassifier(
        estimators=[
            ("lgbm", _make_lgbm()),
            ("catboost", _make_catboost()),
            ("xgb", _make_xgb()),
            ("hgb", _make_hgb()),
            ("logreg", _make_logreg(0.15)),
        ],
        final_estimator=LogisticRegression(C=0.5, max_iter=1000, random_state=42),
        cv=5,
        stack_method="predict_proba",
        n_jobs=1,
    )


def _set_single_thread(obj: object, visited: set[int] | None = None) -> None:
    """Recursively set n_jobs=1 across fitted estimators for fast single-meter inference."""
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

    for attr in ("estimator", "base_estimator", "final_estimator_", "named_estimators_", "named_steps"):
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


_TUNE_GRID: list[dict[str, object]] = [
    {"n_estimators": 200, "learning_rate": 0.03, "num_leaves": 11, "max_depth": 3, "min_child_samples": 35, "colsample_bytree": 0.65, "reg_lambda": 5.0},
    {"n_estimators": 250, "learning_rate": 0.03, "num_leaves": 15, "max_depth": 4, "min_child_samples": 35, "colsample_bytree": 0.70, "reg_lambda": 5.0},
    {"n_estimators": 300, "learning_rate": 0.025, "num_leaves": 15, "max_depth": 4, "min_child_samples": 45, "colsample_bytree": 0.60, "reg_lambda": 8.0},
    {"n_estimators": 220, "learning_rate": 0.03, "num_leaves": 9, "max_depth": 3, "min_child_samples": 40, "colsample_bytree": 0.55, "reg_lambda": 8.0},
    {"n_estimators": 280, "learning_rate": 0.02, "num_leaves": 20, "max_depth": 5, "min_child_samples": 50, "colsample_bytree": 0.70, "reg_lambda": 10.0},
    {"n_estimators": 180, "learning_rate": 0.04, "num_leaves": 12, "max_depth": 4, "min_child_samples": 30, "colsample_bytree": 0.75, "reg_lambda": 3.0},
    {"n_estimators": 320, "learning_rate": 0.02, "num_leaves": 12, "max_depth": 4, "min_child_samples": 35, "colsample_bytree": 0.60, "reg_lambda": 6.0},
    {"n_estimators": 240, "learning_rate": 0.03, "num_leaves": 15, "max_depth": 4, "min_child_samples": 25, "colsample_bytree": 0.65, "reg_lambda": 5.0},
    {"n_estimators": 260, "learning_rate": 0.025, "num_leaves": 10, "max_depth": 3, "min_child_samples": 30, "colsample_bytree": 0.80, "reg_lambda": 4.0},
    {"n_estimators": 300, "learning_rate": 0.025, "num_leaves": 18, "max_depth": 5, "min_child_samples": 40, "colsample_bytree": 0.55, "reg_lambda": 10.0},
    {"n_estimators": 200, "learning_rate": 0.035, "num_leaves": 15, "max_depth": 4, "min_child_samples": 45, "colsample_bytree": 0.70, "reg_lambda": 7.0},
    {"n_estimators": 350, "learning_rate": 0.02, "num_leaves": 14, "max_depth": 4, "min_child_samples": 55, "colsample_bytree": 0.60, "reg_lambda": 12.0},
]


def _fit_inner_tuned_lgbm(X_tr: np.ndarray, y_tr: np.ndarray, calibrate: bool = True):
    """Select best LightGBM config strictly via inner 3-fold CV on X_tr, then fit on X_tr."""
    inner_skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    best_ap = -1.0
    best_cfg = _TUNE_GRID[0]
    for cfg in _TUNE_GRID:
        oof = np.zeros(len(y_tr), dtype=float)
        for itr, iva in inner_skf.split(X_tr, y_tr):
            clf = _make_lgbm(**cfg)
            clf.fit(X_tr[itr], y_tr[itr])
            oof[iva] = clf.predict_proba(X_tr[iva])[:, 1]
        ap = float(average_precision_score(y_tr, oof))
        if ap > best_ap:
            best_ap = ap
            best_cfg = cfg
    base = _make_lgbm(**best_cfg)
    est = CalibratedClassifierCV(base, method="sigmoid", cv=3) if calibrate else base
    est.fit(X_tr, y_tr)
    return est


def build_candidate_specs() -> list[tuple[str, int, callable, str]]:
    return [
        (
            "v2_lgbm_36feat",
            36,
            lambda: CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3),
            "v2 baseline: Calibrated LightGBM on 36 features",
        ),
        (
            "v3_lgbm_54feat",
            54,
            lambda: CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3),
            "Calibrated LightGBM on 54 v3 behavioral features",
        ),
        (
            "v3_lgbm_63feat",
            63,
            lambda: CalibratedClassifierCV(_make_lgbm(), method="sigmoid", cv=3),
            "Calibrated LightGBM on 63 features (54 base + 9 unlabelled)",
        ),
        (
            "v3_catboost_54feat",
            54,
            _make_catboost,
            "CatBoost(iterations=450, depth=4) on 54 v3 features",
        ),
        (
            "v3_catboost_63feat",
            63,
            _make_catboost,
            "CatBoost(iterations=450, depth=4) on 63 features (+9 unlabelled)",
        ),
        (
            "v3_xgb_54feat",
            54,
            lambda: CalibratedClassifierCV(_make_xgb(), method="sigmoid", cv=3),
            "Calibrated XGBoost on 54 v3 features",
        ),
        (
            "v3_xgb_63feat",
            63,
            lambda: CalibratedClassifierCV(_make_xgb(), method="sigmoid", cv=3),
            "Calibrated XGBoost on 63 features (+9 unlabelled)",
        ),
        (
            "v3_hgb_54feat",
            54,
            lambda: CalibratedClassifierCV(_make_hgb(), method="sigmoid", cv=3),
            "Calibrated HistGradientBoosting on 54 v3 features",
        ),
        (
            "v3_logreg_63feat",
            63,
            lambda: _make_logreg(0.15),
            "PowerTransformer + LogisticRegression(C=0.15) on 63 features",
        ),
        (
            "v3_stacking_54feat",
            54,
            _make_stacking,
            "StackingClassifier (LGBM+CatBoost+XGB+HGB+LogReg -> LogReg) on 54 features",
        ),
        (
            "v3_stacking_63feat",
            63,
            _make_stacking,
            "StackingClassifier (LGBM+CatBoost+XGB+HGB+LogReg -> LogReg) on 63 features",
        ),
    ]


def evaluate_candidate(
    name: str,
    n_cols: int,
    fit_fn: callable,
    description: str,
    X_lab_full: np.ndarray,
    y_lab: np.ndarray,
    X_val_full: np.ndarray,
    y_val: np.ndarray,
    vac_mask_val: np.ndarray,
    skf: StratifiedKFold,
) -> tuple[dict[str, object], object]:
    t0 = time.perf_counter()
    X_lab = X_lab_full[:, :n_cols]
    X_val = X_val_full[:, :n_cols]

    oof_proba = np.zeros(len(y_lab), dtype=float)
    fold_aps: list[float] = []
    for tr_idx, va_idx in skf.split(X_lab, y_lab):
        est = fit_fn(X_lab[tr_idx], y_lab[tr_idx])
        p_fold = est.predict_proba(X_lab[va_idx])[:, 1]
        oof_proba[va_idx] = p_fold
        fold_aps.append(float(average_precision_score(y_lab[va_idx], p_fold)))

    cv_ap_oof = float(average_precision_score(y_lab, oof_proba))
    cv_ap_mean = float(np.mean(fold_aps))
    cv_ap_std = float(np.std(fold_aps, ddof=1))
    cv_roc = float(roc_auc_score(y_lab, oof_proba))

    full_est = fit_fn(X_lab, y_lab)
    val_proba = full_est.predict_proba(X_val)[:, 1]
    val_ap = float(average_precision_score(y_val, val_proba))
    watch_thr = optimal_f1_threshold(y_val, val_proba)
    val_eval = evaluate(y_val, val_proba, threshold=watch_thr)
    val_brier = float(brier_score_loss(y_val, val_proba))
    val_ece = expected_calibration_error(y_val, val_proba)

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
        f"[{name:22s}] CV AP={cv_ap_oof:.4f} ({cv_ap_mean:.4f}+/-{cv_ap_std:.4f}) | "
        f"Val AP={val_ap:.4f} Top100={val_eval['top100_hits']:.3f} ROC={val_eval['roc_auc']:.4f} "
        f"ECE={val_ece:.4f} VacFA@High={vac_fa_high:.2f}% ({elapsed:.1f}s)",
        flush=True,
    )
    return row, full_est


def run_training(force_recompute_features: bool = False) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    feats_54 = load_or_build_features_v3(force_recompute=force_recompute_features)
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    labels = pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]

    feats_54 = feats_54.reindex(split_df.index)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)

    unlab_mask = split_df["split"].eq("unlabelled") & active
    lab_mask = split_df["split"].eq("labelled") & active
    val_mask = split_df["split"].eq("val") & active
    test_mask = split_df["split"].eq("test") & active

    print(
        f"Active splits -> unlabelled: {int(unlab_mask.sum()):,}, labelled: {int(lab_mask.sum()):,} "
        f"(thieves={int(labels[lab_mask].sum())}), val: {int(val_mask.sum()):,} "
        f"(thieves={int(labels[val_mask].sum())}), test: {int(test_mask.sum()):,} [CLOSED]",
        flush=True,
    )

    t0 = time.perf_counter()
    unsup_featurizer = UnsupervisedGridFeaturizer()
    X_unlab_54 = feats_54.loc[unlab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    unsup_featurizer.fit(X_unlab_54)
    print(f"Fitted UnsupervisedGridFeaturizer (54D->63D) in {time.perf_counter() - t0:.2f}s.", flush=True)

    X_unlab_63 = unsup_featurizer.transform(X_unlab_54)
    X_lab_54 = feats_54.loc[lab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_lab_63 = unsup_featurizer.transform(X_lab_54)
    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)

    X_val_54 = feats_54.loc[val_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_val_63 = unsup_featurizer.transform(X_val_54)
    y_val = labels.loc[val_mask].to_numpy(dtype=int)

    val_df_54 = feats_54.loc[val_mask, list(FEATURE_V3_COLUMNS)]
    vac_mask_val = (
        (y_val == 0)
        & (val_df_54["drop_longest_low_run"].to_numpy() >= 14.0)
        & (val_df_54["drop_recovery_index"].to_numpy() >= 0.75)
        & (val_df_54["drop_recovery_index"].to_numpy() <= 1.25)
    )
    print(f"Validation vacation-like honest cohort: {int(vac_mask_val.sum())} meters.", flush=True)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rows: list[dict[str, object]] = []
    fitted_models: dict[str, tuple[object, int]] = {}

    for name, n_cols, factory_fn, desc in build_candidate_specs():
        def _fit_standard(X_tr, y_tr, f=factory_fn):
            est = f()
            est.fit(X_tr, y_tr)
            return est

        row, est = evaluate_candidate(
            name=name,
            n_cols=n_cols,
            fit_fn=_fit_standard,
            description=desc,
            X_lab_full=X_lab_63,
            y_lab=y_lab,
            X_val_full=X_val_63,
            y_val=y_val,
            vac_mask_val=vac_mask_val,
            skf=skf,
        )
        rows.append(row)
        fitted_models[name] = (est, n_cols)

    # Inner-CV tuned LightGBM on 54 features
    tuned_row, tuned_est = evaluate_candidate(
        name="v3_lgbm_tuned_54feat",
        n_cols=54,
        fit_fn=lambda X_tr, y_tr: _fit_inner_tuned_lgbm(X_tr, y_tr, calibrate=True),
        description="12-config inner-CV tuned & calibrated LightGBM on 54 v3 features",
        X_lab_full=X_lab_63,
        y_lab=y_lab,
        X_val_full=X_val_63,
        y_val=y_val,
        vac_mask_val=vac_mask_val,
        skf=skf,
    )
    rows.append(tuned_row)
    fitted_models["v3_lgbm_tuned_54feat"] = (tuned_est, 54)

    comp_df = (
        pd.DataFrame(rows)
        .sort_values(["cv_ap_oof", "val_ap", "val_top100_hits"], ascending=False)
        .reset_index(drop=True)
    )
    comp_df.to_csv(CV_VAL_V3_CSV, index=False)
    print(f"\nSaved v3 CV/Val comparison table to {CV_VAL_V3_CSV}", flush=True)

    v2_ref_row = comp_df[comp_df["model"].eq("v2_lgbm_36feat")].iloc[0]
    v3_candidates = comp_df[comp_df["model"].ne("v2_lgbm_36feat")]
    winner_row = v3_candidates.iloc[0]
    winner_name = str(winner_row["model"])

    if float(winner_row["cv_ap_oof"]) <= float(v2_ref_row["cv_ap_oof"]):
        print(
            f"REPLAN_NEEDED: Best v3 candidate ({winner_name}, CV AP={winner_row['cv_ap_oof']:.4f}) "
            f"did not beat v2 reference ({v2_ref_row['cv_ap_oof']:.4f}). Stopping before touching test.",
            flush=True,
        )
        sys.exit(2)

    winner_model, winner_n_cols = fitted_models[winner_name]
    watch_thr = float(winner_row["val_watch_thr"])
    high_thr = float(winner_row["val_high_thr"])
    print(
        f"\n>>> Selected v3 winner by 5-fold OOF CV AP: {winner_name} "
        f"(CV AP={winner_row['cv_ap_oof']:.4f} vs v2 {v2_ref_row['cv_ap_oof']:.4f} | "
        f"Val AP={winner_row['val_ap']:.4f}, Top-100={winner_row['val_top100_hits']:.3f})",
        flush=True,
    )

    # Single untouched test pass
    X_test_54 = feats_54.loc[test_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_test_63 = unsup_featurizer.transform(X_test_54)
    y_test = labels.loc[test_mask].to_numpy(dtype=int)
    test_proba = winner_model.predict_proba(X_test_63[:, :winner_n_cols])[:, 1]
    test_ap = float(average_precision_score(y_test, test_proba))
    test_eval = evaluate(y_test, test_proba, threshold=watch_thr)
    test_brier = float(brier_score_loss(y_test, test_proba))
    test_ece = expected_calibration_error(y_test, test_proba)

    test_df_54 = feats_54.loc[test_mask, list(FEATURE_V3_COLUMNS)]
    vac_mask_test = (
        (y_test == 0)
        & (test_df_54["drop_longest_low_run"].to_numpy() >= 14.0)
        & (test_df_54["drop_recovery_index"].to_numpy() >= 0.75)
        & (test_df_54["drop_recovery_index"].to_numpy() <= 1.25)
    )
    test_vac_fa_high = float((test_proba[vac_mask_test] >= high_thr).mean() * 100.0) if vac_mask_test.any() else 0.0

    val_proba_win = winner_model.predict_proba(X_val_63[:, :winner_n_cols])[:, 1]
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
    pd.DataFrame(final_rows).to_csv(FINAL_TEST_V3_CSV, index=False)
    print(
        f"Untouched test (1 run): AP={test_ap:.4f} | PR-AUC={test_eval['pr_auc']:.4f} | "
        f"Top-100={test_eval['top100_hits']:.3f} ({test_eval['top100_hits']/y_test.mean():.2f}x lift) | "
        f"ROC={test_eval['roc_auc']:.4f} | ECE={test_ece:.4f} | VacFA@High={test_vac_fa_high:.2f}%",
        flush=True,
    )

    # Auxiliary classical ML components (strictly zero val/test leakage in fit)
    tree_explainer_model = _make_lgbm()
    tree_explainer_model.fit(X_lab_63, y_lab)

    knn_model = CalibratedClassifierCV(_make_knn(), method="sigmoid", cv=3)
    knn_model.fit(X_lab_63, y_lab)

    twin_scaler = PowerTransformer()
    twin_X_scaled = np.clip(
        np.nan_to_num(twin_scaler.fit_transform(X_lab_63), nan=0.0, posinf=15.0, neginf=-15.0),
        -15.0,
        15.0,
    ).astype(np.float32)
    lab_ids = feats_54.index[lab_mask].astype(str).tolist()
    twin_summary = feats_54.loc[lab_mask, ["lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"]].copy()
    twin_summary.index = twin_summary.index.astype(str)
    twin_summary["FLAG"] = y_lab.astype(int)

    # Archetype K-Means on confirmed `labelled` thieves + top 500 suspicious `unlabelled` meters
    p_unlab_prelim = winner_model.predict_proba(X_unlab_63[:, :winner_n_cols])[:, 1]
    top_unlab_idx = np.argsort(p_unlab_prelim)[::-1][:500]
    X_suspicious = np.vstack([X_lab_54[y_lab == 1], X_unlab_54[top_unlab_idx]])
    archetype_clf = TheftArchetypeClassifier(n_clusters=4, random_state=42).fit(X_suspicious, FEATURE_V3_COLUMNS)

    # Mondrian Split Conformal Prediction calibrated strictly on `val`
    conformal_clf = MondrianConformalClassifier(default_alpha=0.10).fit(y_val, val_proba_win)

    # Drift reference & honest medians on `labelled + unlabelled` active meters
    train_pool_mask = lab_mask | unlab_mask
    train_pool_df = feats_54.loc[train_pool_mask, list(FEATURE_V3_COLUMNS)]
    drift_ref = fit_drift_reference(train_pool_df, max_sample=2000, seed=42)

    honest_lab_df = feats_54.loc[lab_mask, list(FEATURE_V3_COLUMNS)].iloc[y_lab == 0]
    honest_medians = {col: float(honest_lab_df[col].median()) for col in FEATURE_V3_COLUMNS}

    _set_single_thread(winner_model)
    _set_single_thread(tree_explainer_model)
    _set_single_thread(knn_model)

    bundle = {
        "version": "3.0",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "feature_columns": list(FEATURE_V3_COLUMNS),
        "feature_v2_columns": list(FEATURE_V3_COLUMNS),  # backward compat
        "unsup_columns": list(UNSUP_FEATURE_COLUMNS),
        "all_columns": list(ALL_V3_FEATURE_COLUMNS),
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
        "archetype_classifier": archetype_clf,
        "conformal_calibrator": conformal_clf,
        "drift_reference": drift_ref,
        "honest_medians": honest_medians,
        "risk_cutoffs": {
            "High": round(high_thr, 4),
            "Watchlist": round(watch_thr, 4),
        },
        "val_metrics": final_rows[0],
        "test_metrics": final_rows[1],
        "sklearn_version": sklearn.__version__,
    }
    joblib.dump(bundle, BUNDLE_V3_PATH, compress=3)

    meta = {
        "version": "3.0",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "sklearn_version": sklearn.__version__,
        "n_base_features": len(FEATURE_V3_COLUMNS),
        "n_unsup_features": len(UNSUP_FEATURE_COLUMNS),
        "n_total_features": len(ALL_V3_FEATURE_COLUMNS),
        "n_model_features": int(winner_n_cols),
        "feature_columns": list(FEATURE_V3_COLUMNS),
        "all_columns": list(ALL_V3_FEATURE_COLUMNS),
        "unlabelled_rows": int(len(X_unlab_54)),
        "train_rows": int(len(y_lab)),
        "train_thieves": int(y_lab.sum()),
        "risk_cutoffs": {
            "High": round(high_thr, 4),
            "Watchlist": round(watch_thr, 4),
        },
        "cv_ap_oof": float(winner_row["cv_ap_oof"]),
        "cv_ap_mean": float(winner_row["cv_ap_mean"]),
        "cv_ap_std": float(winner_row["cv_ap_std"]),
        "conformal_val_coverage": conformal_clf.val_coverage_summary_,
        "archetypes": list(archetype_clf.cluster_to_name_.values()),
        "val_metrics": final_rows[0],
        "test_metrics": final_rows[1],
    }
    META_V3_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved v3 bundle to {BUNDLE_V3_PATH} ({BUNDLE_V3_PATH.stat().st_size / 1e6:.2f} MB) and metadata to {META_V3_PATH}.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate v3 ML theft-detection models.")
    parser.add_argument("--recompute-features", action="store_true", help="Force re-extraction of features_v3.csv.")
    args = parser.parse_args()
    run_training(force_recompute_features=args.recompute_features)
