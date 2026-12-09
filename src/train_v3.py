"""End-to-end Semi-Supervised & Unsupervised ML v3 training, selection, and bundling.

Strictly follows split hygiene (zero supervised-only candidates, zero Active Learning):
  - UnsupervisedGridFeaturizer fits ONLY on the 24,988 active `unlabelled` meters (54D -> 63D).
  - Drift reference & honest medians fit ONLY on `labelled + unlabelled` active meters.
  - TheftArchetypeClassifier fits ONLY on confirmed `labelled` thieves + top suspicious `unlabelled` meters.
  - All candidate selection uses 5-fold StratifiedKFold OOF `average_precision_score` on `labelled` (2,716 rows),
    passing `X_unlabelled` cleanly inside each fold for SSL candidates.
  - `val` (3,995 rows) confirms metrics, sets calibrated tiers, and calibrates MondrianConformalClassifier.
  - `test` (7,914 rows) is scored ONCE by the single CV-selected winning SSL model.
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
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from src.archetypes import TheftArchetypeClassifier
from src.conformal import MondrianConformalClassifier
from src.evaluation import evaluate, expected_calibration_error, optimal_f1_threshold
from src.features_v3 import ALL_V3_FEATURE_COLUMNS, FEATURE_V3_COLUMNS, build_features_v3
from src.monitoring import fit_drift_reference
from src.ssl_models import (
    ConformalSSLSingleEstimator,
    ConformalSSLStackClassifier,
    GraphLabelSpreadingClassifier,
    SelfTrainingSSLClassifier,
    UnsupervisedAnomalyClassifier,
    conformal_select_pseudo_labels,
    make_catboost,
    make_hgb,
    make_lgbm,
    make_logreg,
    make_xgb,
    set_single_thread,
)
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


def _make_stacking_63() -> StackingClassifier:
    return StackingClassifier(
        estimators=[
            ("lgbm", make_lgbm(seed=42)),
            ("catboost", make_catboost(seed=42, iterations=450)),
            ("xgb", make_xgb(seed=42)),
            ("hgb", make_hgb(seed=42)),
            ("logreg", make_logreg(0.15, seed=42)),
        ],
        final_estimator=LogisticRegression(C=0.5, max_iter=1000, random_state=42),
        cv=5,
        stack_method="predict_proba",
        n_jobs=1,
    )


def build_candidate_specs() -> list[tuple[str, int, str, callable, str]]:
    """Return ordered list of 13 strictly Semi-Supervised & Unsupervised candidates."""
    return [
        (
            "v3_iforest_54feat",
            54,
            "unsupervised",
            lambda: UnsupervisedAnomalyClassifier(method="iforest", n_estimators=200, random_state=42),
            "Unsupervised Isolation Forest (200 trees, 0 labels) on 54 behavioral features",
        ),
        (
            "v3_lof_54feat",
            54,
            "unsupervised",
            lambda: UnsupervisedAnomalyClassifier(method="lof", n_neighbors=100, random_state=42),
            "Unsupervised Local Outlier Factor (k=100, 0 labels) on 54 behavioral features",
        ),
        (
            "v3_label_spreading_63feat",
            63,
            "ssl_pool",
            lambda: GraphLabelSpreadingClassifier(
                n_neighbors=50, alpha=0.5, max_iter=100, max_unlabelled=4000, random_state=42
            ),
            "Graph Label Spreading SSL (k=50, alpha=0.5) on 63 features",
        ),
        (
            "v3_self_training_63feat",
            63,
            "ssl_pool",
            lambda: SelfTrainingSSLClassifier(threshold=0.85, max_iter=5, random_state=42),
            "Self-Training SSL (LightGBM wrapper, thr=0.85) on 63 features",
        ),
        (
            "v3_logreg_63feat",
            63,
            "repr_ssl",
            lambda: make_logreg(0.15, seed=42),
            "Representation SSL: PowerTransformer + LogReg(C=0.15) on 63 features (+9 unsup_*)",
        ),
        (
            "v3_hgb_63feat",
            63,
            "repr_ssl",
            lambda: CalibratedClassifierCV(make_hgb(seed=42), method="sigmoid", cv=3),
            "Representation SSL: Calibrated HistGradientBoosting on 63 features (+9 unsup_*)",
        ),
        (
            "v3_xgb_63feat",
            63,
            "repr_ssl",
            lambda: CalibratedClassifierCV(make_xgb(seed=42), method="sigmoid", cv=3),
            "Representation SSL: Calibrated XGBoost on 63 features (+9 unsup_*)",
        ),
        (
            "v3_lgbm_63feat",
            63,
            "repr_ssl",
            lambda: CalibratedClassifierCV(make_lgbm(seed=42), method="sigmoid", cv=3),
            "Representation SSL: Calibrated LightGBM on 63 features (+9 unsup_*)",
        ),
        (
            "v3_catboost_63feat",
            63,
            "repr_ssl",
            lambda: make_catboost(seed=42, iterations=450),
            "Representation SSL: CatBoost(450, depth=4) on 63 features (+9 unsup_*)",
        ),
        (
            "v3_stacking_63feat",
            63,
            "repr_ssl",
            _make_stacking_63,
            "Representation SSL: 5-Model OOF Stack on 63 features (54 + 9 unlabelled)",
        ),
        (
            "v3_conformal_ssl_lgbm_63feat",
            63,
            "ssl_pool",
            lambda: ConformalSSLSingleEstimator(
                base_kind="lgbm", alpha_ssl=0.05, sample_weight_pseudo=0.35, max_honest=1200
            ),
            "Conformal-Filtered SSL (alpha=0.05, w=0.35) + 3-seed LightGBM on 63 features",
        ),
        (
            "v3_conformal_ssl_catboost_63feat",
            63,
            "ssl_pool",
            lambda: ConformalSSLSingleEstimator(
                base_kind="catboost", alpha_ssl=0.05, sample_weight_pseudo=0.35, max_honest=1200
            ),
            "Conformal-Filtered SSL (alpha=0.05, w=0.35) + 3-seed CatBoost on 63 features",
        ),
        (
            "v3_conformal_ssl_stack_63feat",
            63,
            "ssl_pool",
            lambda: ConformalSSLStackClassifier(
                alpha_ssl=0.05, sample_weight_pseudo=0.35, max_honest=1200
            ),
            "Conformal-Filtered SSL (alpha=0.05, w=0.35) + 5-Model OOF Stack on 63 features",
        ),
    ]


def evaluate_candidate(
    name: str,
    n_cols: int,
    kind: str,
    factory_fn: callable,
    description: str,
    X_lab_full: np.ndarray,
    y_lab: np.ndarray,
    X_unlab_full: np.ndarray,
    X_val_full: np.ndarray,
    y_val: np.ndarray,
    vac_mask_val: np.ndarray,
    skf: StratifiedKFold,
) -> tuple[dict[str, object], object]:
    t0 = time.perf_counter()
    X_lab = X_lab_full[:, :n_cols]
    X_unlab = X_unlab_full[:, :n_cols]
    X_val = X_val_full[:, :n_cols]

    oof_proba = np.zeros(len(y_lab), dtype=float)
    fold_aps: list[float] = []

    if kind == "unsupervised":
        full_est = factory_fn()
        full_est.fit(X_unlab, None, X_unlab=X_unlab)
        oof_proba = full_est.predict_proba(X_lab)[:, 1]
        for _, va_idx in skf.split(X_lab, y_lab):
            fold_aps.append(float(average_precision_score(y_lab[va_idx], oof_proba[va_idx])))
    else:
        for tr_idx, va_idx in skf.split(X_lab, y_lab):
            est = factory_fn()
            if kind == "ssl_pool":
                est.fit(X_lab[tr_idx], y_lab[tr_idx], X_unlab=X_unlab)
            else:
                est.fit(X_lab[tr_idx], y_lab[tr_idx])
            p_fold = est.predict_proba(X_lab[va_idx])[:, 1]
            oof_proba[va_idx] = p_fold
            fold_aps.append(float(average_precision_score(y_lab[va_idx], p_fold)))

        full_est = factory_fn()
        if kind == "ssl_pool":
            full_est.fit(X_lab, y_lab, X_unlab=X_unlab)
        else:
            full_est.fit(X_lab, y_lab)

    cv_ap_oof = float(average_precision_score(y_lab, oof_proba))
    cv_ap_mean = float(np.mean(fold_aps))
    cv_ap_std = float(np.std(fold_aps, ddof=1))
    cv_roc = float(roc_auc_score(y_lab, oof_proba))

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

    pseudo_note = ""
    if hasattr(full_est, "pseudo_counts_"):
        n_t, n_h = full_est.pseudo_counts_
        pseudo_note = f" [+{n_t}T/+{n_h}H]"

    row = {
        "model": name,
        "paradigm": "Unsupervised" if kind == "unsupervised" else "Semi-Supervised",
        "n_features": n_cols,
        "description": f"{description}{pseudo_note}",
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
        f"[{name:32s}] CV AP={cv_ap_oof:.4f} ({cv_ap_mean:.4f}+/-{cv_ap_std:.4f}) | "
        f"Val AP={val_ap:.4f} Top100={val_eval['top100_hits']:.3f} ROC={val_eval['roc_auc']:.4f} "
        f"ECE={val_ece:.4f} VacFA@High={vac_fa_high:.2f}% ({elapsed:.1f}s){pseudo_note}",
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

    for name, n_cols, kind, factory_fn, desc in build_candidate_specs():
        row, est = evaluate_candidate(
            name=name,
            n_cols=n_cols,
            kind=kind,
            factory_fn=factory_fn,
            description=desc,
            X_lab_full=X_lab_63,
            y_lab=y_lab,
            X_unlab_full=X_unlab_63,
            X_val_full=X_val_63,
            y_val=y_val,
            vac_mask_val=vac_mask_val,
            skf=skf,
        )
        rows.append(row)
        fitted_models[name] = (est, n_cols)

    comp_df = (
        pd.DataFrame(rows)
        .sort_values(["cv_ap_oof", "val_ap", "val_top100_hits"], ascending=False)
        .reset_index(drop=True)
    )
    comp_df.to_csv(CV_VAL_V3_CSV, index=False)
    print(f"\nSaved SSL + Unsupervised v3 CV/Val table ({len(comp_df)} models) to {CV_VAL_V3_CSV}", flush=True)

    winner_row = comp_df.iloc[0]
    winner_name = str(winner_row["model"])
    winner_model, winner_n_cols = fitted_models[winner_name]
    watch_thr = float(winner_row["val_watch_thr"])
    high_thr = float(winner_row["val_high_thr"])

    if float(winner_row["cv_ap_oof"]) < 0.240 or float(winner_row["val_ap"]) < 0.300:
        print(
            f"REPLAN_NEEDED: Best SSL winner ({winner_name}, CV AP={winner_row['cv_ap_oof']:.4f}, "
            f"Val AP={winner_row['val_ap']:.4f}) fell below quality floor (0.240 CV / 0.300 Val).",
            flush=True,
        )
        sys.exit(2)

    print(
        f"\n>>> Selected v3 SSL winner by 5-fold OOF CV AP: {winner_name} "
        f"(CV AP={winner_row['cv_ap_oof']:.4f} | Val AP={winner_row['val_ap']:.4f}, "
        f"Top-100={winner_row['val_top100_hits']:.3f})",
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

    # Auxiliary SSL + Unsupervised bundle components (zero pure-supervised models)
    sel_idx, sel_y, n_t_exp, n_h_exp = conformal_select_pseudo_labels(
        X_lab_63, y_lab, X_unlab_63, alpha_ssl=0.05, max_honest=1200, random_state=42
    )
    if len(sel_idx) > 0:
        X_exp = np.vstack([X_lab_63, X_unlab_63[sel_idx]])
        y_exp = np.concatenate([y_lab, sel_y])
        w_exp = np.concatenate([np.ones(len(y_lab), dtype=np.float64), np.full(len(sel_idx), 0.35, dtype=np.float64)])
    else:
        X_exp, y_exp, w_exp = X_lab_63, y_lab, np.ones(len(y_lab), dtype=np.float64)

    tree_explainer_model = make_lgbm(seed=42, n_jobs=1)
    tree_explainer_model.fit(X_exp, y_exp, sample_weight=w_exp)
    print(f"Fitted SSL TreeSHAP explainer on {len(y_lab)} labelled + {n_t_exp}T/{n_h_exp}H conformal pseudo-labels.", flush=True)

    graph_ssl_model = fitted_models["v3_label_spreading_63feat"][0]

    from sklearn.preprocessing import PowerTransformer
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

    set_single_thread(winner_model)
    set_single_thread(tree_explainer_model)
    set_single_thread(graph_ssl_model)

    bundle = {
        "version": "3.0-ssl",
        "paradigm": "Semi-Supervised Learning",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "feature_columns": list(FEATURE_V3_COLUMNS),
        "feature_v2_columns": list(FEATURE_V3_COLUMNS),
        "unsup_columns": list(UNSUP_FEATURE_COLUMNS),
        "all_columns": list(ALL_V3_FEATURE_COLUMNS),
        "unsup_featurizer": unsup_featurizer,
        "model": winner_model,
        "n_model_features": int(winner_n_cols),
        "tree_explainer_model": tree_explainer_model,
        "graph_ssl_model": graph_ssl_model,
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

    pseudo_info = None
    if hasattr(winner_model, "pseudo_counts_"):
        pseudo_info = {
            "theft": int(winner_model.pseudo_counts_[0]),
            "honest": int(winner_model.pseudo_counts_[1]),
        }

    meta = {
        "version": "3.0-ssl",
        "paradigm": "Semi-Supervised Learning",
        "model_name": winner_name,
        "settings": str(winner_row["description"]),
        "pseudo_labels": pseudo_info,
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
    print(f"Saved SSL v3 bundle to {BUNDLE_V3_PATH} ({BUNDLE_V3_PATH.stat().st_size / 1e6:.2f} MB) and metadata to {META_V3_PATH}.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate SSL + Unsupervised v3 theft-detection models.")
    parser.add_argument("--recompute-features", action="store_true", help="Force re-extraction of features_v3.csv.")
    args = parser.parse_args()
    run_training(force_recompute_features=args.recompute_features)
