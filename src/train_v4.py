"""End-to-end classical ML v4 training, ablation benchmark, conformal SSL, and promotion gate.

Strict split hygiene (zero val/test leakage):
  1. `grid_reference` (1,035-day grid median & heatwave threshold) fits ONLY on
     `labelled + unlabelled` active meters (27,704 rows).
  2. `ClassicalMiniRocketTransformer` (84 balanced {-1, +2} kernels x 6 dilations -> 1,008 PPV)
     fits quantile biases ONLY on active `labelled + unlabelled` meters.
  3. `UnsupervisedGridFeaturizer` (68D -> 77D) fits ONLY on active `unlabelled` meters.
  4. All candidate models & stacks are selected by 5-fold StratifiedKFold OOF AP on
     `labelled` (2,716 rows) and confirmed on `val` (3,995 rows).
  5. Strict Promotion Gate: untouched `test` (7,914 rows) is scored ONCE ONLY if the best
     v4 candidate beats v3 (`v3_stacking_54feat`: CV OOF AP 0.2542, Val AP 0.3331).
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
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression, RidgeClassifierCV
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer, StandardScaler
from xgboost import XGBClassifier

from src.archetypes import TheftArchetypeClassifier
from src.conformal import MondrianConformalClassifier
from src.ensemble_v4 import BlendedStackEnsemble, SeedBaggedClassifier, set_single_thread_recursive
from src.evaluation import evaluate
from src.features_v2 import align_and_clean_v2
from src.features_v4 import (
    ALL_V4_FEATURE_COLUMNS,
    FEATURE_V4_COLUMNS,
    FEATURE_V4_LABELS,
    align_grid_vector,
    build_features_v4,
    fit_grid_reference,
)
from src.minirocket_classical import ClassicalMiniRocketTransformer
from src.monitoring import fit_drift_reference
from src.train_v2 import expected_calibration_error, optimal_f1_threshold
from src.unsupervised_features import UNSUP_FEATURE_COLUMNS, UnsupervisedGridFeaturizer

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
GRID_REF_V4_PATH = ROOT / "data" / "processed" / "grid_ref_v4.json"
FEATURES_V4_PATH = ROOT / "data" / "processed" / "features_v4.csv"
ROCKET_V4_PATH = ROOT / "data" / "processed" / "minirocket_v4.npz"
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "report" / "results"
BUNDLE_V4_PATH = MODELS_DIR / "model_v4_bundle.joblib"
META_V4_PATH = MODELS_DIR / "model_v4_meta.json"
META_V3_PATH = MODELS_DIR / "model_v3_meta.json"
CV_VAL_V4_CSV = RESULTS_DIR / "v4_cv_and_val_comparison.csv"
FINAL_TEST_V4_CSV = RESULTS_DIR / "v4_final_test_results.csv"


def _make_lgbm(seed: int = 42, **overrides) -> LGBMClassifier:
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
        random_state=seed,
        verbose=-1,
        n_jobs=-1,
    )
    params.update(overrides)
    return LGBMClassifier(**params)


def _make_catboost(seed: int = 42) -> CatBoostClassifier:
    return CatBoostClassifier(
        iterations=380,
        learning_rate=0.03,
        depth=4,
        l2_leaf_reg=6.0,
        subsample=0.8,
        random_seed=seed,
        allow_writing_files=False,
        verbose=0,
        thread_count=-1,
    )


def _make_xgb(seed: int = 42) -> XGBClassifier:
    return XGBClassifier(
        n_estimators=240,
        learning_rate=0.03,
        max_depth=3,
        min_child_weight=12,
        subsample=0.8,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        eval_metric="logloss",
        random_state=seed,
        n_jobs=-1,
    )


def _make_hgb(seed: int = 42) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.04,
        max_leaf_nodes=15,
        min_samples_leaf=35,
        l2_regularization=5.0,
        random_state=seed,
    )


def _make_logreg(c_val: float = 0.15, seed: int = 42):
    return make_pipeline(
        PowerTransformer(),
        LogisticRegression(C=c_val, max_iter=1000, random_state=seed),
    )


def _make_rocket_logreg(c_val: float = 0.03, seed: int = 42):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=c_val, max_iter=1000, random_state=seed),
    )


def _make_rocket_ridge():
    return make_pipeline(
        StandardScaler(),
        CalibratedClassifierCV(
            RidgeClassifierCV(alphas=np.logspace(1.0, 4.5, 10)),
            method="sigmoid",
            cv=3,
        ),
    )


def _fit_bag3(factory_fn, X: np.ndarray, y: np.ndarray, seeds: tuple[int, ...] = (42, 137, 2025)) -> SeedBaggedClassifier:
    models = []
    for sd in seeds:
        est = factory_fn(sd)
        est.fit(X, y)
        models.append(est)
    return SeedBaggedClassifier(models)


def _fit_with_weight(est, X: np.ndarray, y: np.ndarray, sample_weight: np.ndarray):
    """Fit sklearn/LGBM/CatBoost/XGB or pipeline supporting sample_weight cleanly."""
    if hasattr(est, "named_steps"):
        last_name = list(est.named_steps.keys())[-1]
        est.fit(X, y, **{f"{last_name}__sample_weight": sample_weight})
    else:
        est.fit(X, y, sample_weight=sample_weight)
    return est


def _load_or_build_v4_inputs(
    split_df: pd.DataFrame,
    force_recompute: bool = False,
) -> tuple[dict[str, object], pd.DataFrame, np.ndarray, ClassicalMiniRocketTransformer]:
    """Load or build frozen `grid_ref`, `features_v4`, and `minirocket_v4` strictly from train splits."""
    active = split_df["active"].astype(bool)
    train_pool_mask = split_df["split"].isin(["labelled", "unlabelled"]) & active

    grid_ref: dict[str, object] | None = None
    feats_68: pd.DataFrame | None = None
    if not force_recompute and GRID_REF_V4_PATH.exists() and FEATURES_V4_PATH.exists():
        cand_grid = json.loads(GRID_REF_V4_PATH.read_text(encoding="utf-8"))
        cand_feats = pd.read_csv(FEATURES_V4_PATH, index_col="CONS_NO")
        cand_feats.index = cand_feats.index.astype(str)
        cand_feats = cand_feats.reindex(split_df.index)
        if list(cand_feats.columns) == list(FEATURE_V4_COLUMNS) and len(cand_feats) == len(split_df):
            grid_ref = cand_grid
            feats_68 = cand_feats
            print(f"Loaded cached v4 grid_ref & features_v4 {feats_68.shape}.", flush=True)

    rocket_path = MODELS_DIR / "minirocket_v4_transformer.joblib"
    if (
        not force_recompute
        and grid_ref is not None
        and feats_68 is not None
        and ROCKET_V4_PATH.exists()
        and rocket_path.exists()
    ):
        rocket_npz = np.load(ROCKET_V4_PATH, allow_pickle=False)
        rocket_ids = pd.Index(rocket_npz["cons_no"].astype(str))
        if len(rocket_ids) == len(split_df) and (rocket_ids == split_df.index).all():
            minirocket = joblib.load(rocket_path)
            print(f"Loaded cached MiniROCKET {rocket_npz['X_rocket'].shape}.", flush=True)
            return grid_ref, feats_68, rocket_npz["X_rocket"].astype(np.float32), minirocket

    t0 = time.perf_counter()
    print(f"Loading raw data from {RAW_DATA_PATH} and cleaning...", flush=True)
    raw_df = pd.read_csv(RAW_DATA_PATH)
    raw_df["CONS_NO"] = raw_df["CONS_NO"].astype(str)
    raw_df = raw_df.set_index("CONS_NO").reindex(split_df.index)

    raw_days, clean_days = align_and_clean_v2(raw_df)
    train_clean = clean_days.loc[train_pool_mask]
    if grid_ref is None:
        grid_ref = fit_grid_reference(cleaned_train_active_df=train_clean)
        GRID_REF_V4_PATH.parent.mkdir(parents=True, exist_ok=True)
        GRID_REF_V4_PATH.write_text(json.dumps(grid_ref), encoding="utf-8")
        print(f"Fitted frozen grid_reference on {grid_ref['n_reference_meters']:,} train meters ({time.perf_counter() - t0:.1f}s).", flush=True)

    if feats_68 is None:
        t1 = time.perf_counter()
        feats_68 = build_features_v4(raw_df, grid_ref=grid_ref, cleaned_df=clean_days, raw_days=raw_days)
        feats_68.index = feats_68.index.astype(str)
        feats_68.to_csv(FEATURES_V4_PATH)
        print(f"Extracted 68D features_v4 {feats_68.shape} in {time.perf_counter() - t1:.1f}s.", flush=True)

    t2 = time.perf_counter()
    dates = pd.DatetimeIndex(clean_days.columns)
    grid_vec = align_grid_vector(dates, grid_ref)
    minirocket = ClassicalMiniRocketTransformer(
        dilations=(1, 2, 4, 8, 16, 32),
        quantiles=(0.33, 0.67),
        fit_sample_size=600,
        chunk_size=500,
        random_state=42,
    )
    minirocket.fit(train_clean.to_numpy(dtype=np.float32), grid_vec=grid_vec)
    X_rocket = minirocket.transform(clean_days.to_numpy(dtype=np.float32), grid_vec=grid_vec)
    np.savez_compressed(
        ROCKET_V4_PATH,
        cons_no=split_df.index.to_numpy(dtype=str),
        X_rocket=X_rocket.astype(np.float32),
    )
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(minirocket, rocket_path, compress=3)
    print(f"Transformed MiniROCKET PPV {X_rocket.shape} in {time.perf_counter() - t2:.1f}s.", flush=True)
    return grid_ref, feats_68, X_rocket.astype(np.float32), minirocket


def _score_predictions(
    name: str,
    n_features_desc: int,
    description: str,
    y_lab: np.ndarray,
    oof_proba: np.ndarray,
    fold_aps: list[float],
    y_val: np.ndarray,
    val_proba: np.ndarray,
    vac_mask_val: np.ndarray,
    elapsed_s: float,
) -> dict[str, object]:
    cv_ap_oof = float(average_precision_score(y_lab, oof_proba))
    cv_ap_mean = float(np.mean(fold_aps))
    cv_ap_std = float(np.std(fold_aps, ddof=1))
    cv_roc = float(roc_auc_score(y_lab, oof_proba))

    val_ap = float(average_precision_score(y_val, val_proba))
    watch_thr = optimal_f1_threshold(y_val, val_proba)
    val_eval = evaluate(y_val, val_proba, threshold=watch_thr)
    val_brier = float(brier_score_loss(y_val, val_proba))
    val_ece = expected_calibration_error(y_val, val_proba)

    high_thr = float(np.sort(val_proba)[::-1][min(99, len(val_proba) - 1)])
    vac_fa_high = float((val_proba[vac_mask_val] >= high_thr).mean() * 100.0) if vac_mask_val.any() else 0.0
    vac_fa_watch = float((val_proba[vac_mask_val] >= watch_thr).mean() * 100.0) if vac_mask_val.any() else 0.0

    row = {
        "model": name,
        "n_features": int(n_features_desc),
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
        "elapsed_s": round(elapsed_s, 2),
    }
    print(
        f"[{name:30s}] CV AP={cv_ap_oof:.4f} ({cv_ap_mean:.4f}+/-{cv_ap_std:.4f}) | "
        f"Val AP={val_ap:.4f} Top100={val_eval['top100_hits']:.3f} ROC={val_eval['roc_auc']:.4f} "
        f"ECE={val_ece:.4f} VacFA@High={vac_fa_high:.2f}% ({elapsed_s:.1f}s)",
        flush=True,
    )
    return row


def _eval_base_model_cv_and_full(
    X_lab: np.ndarray,
    y_lab: np.ndarray,
    X_val: np.ndarray,
    skf: StratifiedKFold,
    fit_fn,
) -> tuple[np.ndarray, list[float], np.ndarray, object, float]:
    t0 = time.perf_counter()
    oof = np.zeros(len(y_lab), dtype=np.float64)
    fold_aps: list[float] = []
    for tr_idx, va_idx in skf.split(X_lab, y_lab):
        est = fit_fn(X_lab[tr_idx], y_lab[tr_idx])
        p = est.predict_proba(X_lab[va_idx])[:, 1]
        oof[va_idx] = p
        fold_aps.append(float(average_precision_score(y_lab[va_idx], p)))
    full_est = fit_fn(X_lab, y_lab)
    val_p = full_est.predict_proba(X_val)[:, 1]
    return oof, fold_aps, val_p, full_est, time.perf_counter() - t0


def _eval_meta_blend(
    name: str,
    n_features_desc: int,
    description: str,
    base_keys: list[str],
    base_oofs: dict[str, np.ndarray],
    base_vals: dict[str, np.ndarray],
    base_models: dict[str, object],
    n_tab_cols: int,
    uses_rocket_key: str | None,
    y_lab: np.ndarray,
    y_val: np.ndarray,
    vac_mask_val: np.ndarray,
    skf: StratifiedKFold,
    elapsed_sum: float,
) -> tuple[dict[str, object], BlendedStackEnsemble]:
    """Cross-validate LogisticRegression meta-learner on strictly OOF base predictions."""
    t0 = time.perf_counter()
    X_meta_lab = np.column_stack([base_oofs[k] for k in base_keys])
    X_meta_val = np.column_stack([base_vals[k] for k in base_keys])

    oof_meta = np.zeros(len(y_lab), dtype=np.float64)
    fold_aps: list[float] = []
    for tr_idx, va_idx in skf.split(X_meta_lab, y_lab):
        meta = LogisticRegression(C=0.5, max_iter=1000, random_state=42)
        meta.fit(X_meta_lab[tr_idx], y_lab[tr_idx])
        p = meta.predict_proba(X_meta_lab[va_idx])[:, 1]
        oof_meta[va_idx] = p
        fold_aps.append(float(average_precision_score(y_lab[va_idx], p)))

    meta_full = LogisticRegression(C=0.5, max_iter=1000, random_state=42)
    meta_full.fit(X_meta_lab, y_lab)
    val_proba = meta_full.predict_proba(X_meta_val)[:, 1]

    tab_keys = [k for k in base_keys if k != uses_rocket_key]
    ensemble = BlendedStackEnsemble(
        n_tab_features=n_tab_cols,
        tab_learners=[base_models[k] for k in tab_keys],
        rocket_learner=base_models[uses_rocket_key] if uses_rocket_key else None,
        meta_learner=meta_full,
    )
    dt = elapsed_sum + (time.perf_counter() - t0)
    row = _score_predictions(name, n_features_desc, description, y_lab, oof_meta, fold_aps, y_val, val_proba, vac_mask_val, dt)
    return row, ensemble


def _conformal_select_pseudo(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_unlab: np.ndarray,
    alpha_ssl: float = 0.05,
    max_honest: int = 1200,
) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Select strict Mondrian conformal singleton pseudo-labels from `unlabelled` pool."""
    inner_skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    oof_tr = np.zeros(len(y_tr), dtype=np.float64)
    for itr, iva in inner_skf.split(X_tr, y_tr):
        lgb = _make_lgbm(seed=42)
        cb = _make_catboost(seed=42)
        lgb.fit(X_tr[itr], y_tr[itr])
        cb.fit(X_tr[itr], y_tr[itr])
        oof_tr[iva] = 0.5 * lgb.predict_proba(X_tr[iva])[:, 1] + 0.5 * cb.predict_proba(X_tr[iva])[:, 1]

    lgb_full = _make_lgbm(seed=42).fit(X_tr, y_tr)
    cb_full = _make_catboost(seed=42).fit(X_tr, y_tr)
    p_unlab = 0.5 * lgb_full.predict_proba(X_unlab)[:, 1] + 0.5 * cb_full.predict_proba(X_unlab)[:, 1]

    conf = MondrianConformalClassifier(default_alpha=alpha_ssl).fit(y_tr, oof_tr)
    p0, p1 = conf._p_values_arr(p_unlab)
    theft_mask = (p0 <= alpha_ssl) & (p1 > alpha_ssl)
    honest_mask = (p0 > alpha_ssl) & (p1 <= alpha_ssl)

    theft_idx = np.flatnonzero(theft_mask)
    honest_idx_all = np.flatnonzero(honest_mask)
    # Cap honest pseudo-labels to prevent diluting minority positive base rate
    if len(honest_idx_all) > max_honest:
        # Take lowest theft-probability confident honest meters cleanly
        honest_order = np.argsort(p_unlab[honest_idx_all])[:max_honest]
        honest_idx = honest_idx_all[honest_order]
    else:
        honest_idx = honest_idx_all

    sel_idx = np.concatenate([theft_idx, honest_idx])
    sel_y = np.concatenate([np.ones(len(theft_idx), dtype=int), np.zeros(len(honest_idx), dtype=int)])
    return sel_idx, sel_y, int(len(theft_idx)), int(len(honest_idx))


def _fit_conformal_ssl_ensemble(
    X_tr_tab: np.ndarray,
    X_tr_rocket: np.ndarray,
    y_tr: np.ndarray,
    X_unlab_tab: np.ndarray,
    X_unlab_rocket: np.ndarray,
    n_tab_cols: int,
    sample_weight_pseudo: float = 0.4,
) -> tuple[BlendedStackEnsemble, int, int]:
    """Select strict conformal singleton pseudo-labels and fit weighted blended ensemble."""
    sel_idx, sel_y, n_t, n_h = _conformal_select_pseudo(X_tr_tab, y_tr, X_unlab_tab)
    if len(sel_idx) == 0:
        X_aug_tab = X_tr_tab
        X_aug_rock = X_tr_rocket
        y_aug = y_tr
        w_aug = np.ones(len(y_tr), dtype=np.float64)
    else:
        X_aug_tab = np.vstack([X_tr_tab, X_unlab_tab[sel_idx]])
        X_aug_rock = np.vstack([X_tr_rocket, X_unlab_rocket[sel_idx]])
        y_aug = np.concatenate([y_tr, sel_y])
        w_aug = np.concatenate([
            np.ones(len(y_tr), dtype=np.float64),
            np.full(len(sel_idx), float(sample_weight_pseudo), dtype=np.float64),
        ])

    # Meta-features fit strictly over weighted inner 3-fold OOF on X_aug, then evaluated cleanly
    inner = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    meta_oof = np.zeros((len(y_aug), 5), dtype=np.float64)
    for itr, iva in inner.split(X_aug_tab, y_aug):
        m_lgb = _fit_with_weight(_make_lgbm(seed=42), X_aug_tab[itr], y_aug[itr], w_aug[itr])
        m_cb = _fit_with_weight(_make_catboost(seed=42), X_aug_tab[itr], y_aug[itr], w_aug[itr])
        m_xgb = _fit_with_weight(_make_xgb(seed=42), X_aug_tab[itr], y_aug[itr], w_aug[itr])
        m_lr = _fit_with_weight(_make_logreg(0.15, seed=42), X_aug_tab[itr], y_aug[itr], w_aug[itr])
        m_rk = _fit_with_weight(_make_rocket_logreg(0.03, seed=42), X_aug_rock[itr], y_aug[itr], w_aug[itr])
        meta_oof[iva, 0] = m_lgb.predict_proba(X_aug_tab[iva])[:, 1]
        meta_oof[iva, 1] = m_cb.predict_proba(X_aug_tab[iva])[:, 1]
        meta_oof[iva, 2] = m_xgb.predict_proba(X_aug_tab[iva])[:, 1]
        meta_oof[iva, 3] = m_lr.predict_proba(X_aug_tab[iva])[:, 1]
        meta_oof[iva, 4] = m_rk.predict_proba(X_aug_rock[iva])[:, 1]

    # Fit meta only on real labelled rows inside X_aug (first len(y_tr) rows) so threshold stays grounded
    meta_lr = LogisticRegression(C=0.5, max_iter=1000, random_state=42)
    meta_lr.fit(meta_oof[: len(y_tr)], y_tr)

    f_lgb = SeedBaggedClassifier([
        _fit_with_weight(_make_lgbm(seed=sd), X_aug_tab, y_aug, w_aug) for sd in (42, 137, 2025)
    ])
    f_cb = SeedBaggedClassifier([
        _fit_with_weight(_make_catboost(seed=sd), X_aug_tab, y_aug, w_aug) for sd in (42, 137, 2025)
    ])
    f_xgb = SeedBaggedClassifier([
        _fit_with_weight(_make_xgb(seed=sd), X_aug_tab, y_aug, w_aug) for sd in (42, 137, 2025)
    ])
    f_lr = _fit_with_weight(_make_logreg(0.15, seed=42), X_aug_tab, y_aug, w_aug)
    f_rk = _fit_with_weight(_make_rocket_logreg(0.03, seed=42), X_aug_rock, y_aug, w_aug)

    ens = BlendedStackEnsemble(
        n_tab_features=n_tab_cols,
        tab_learners=[f_lgb, f_cb, f_xgb, f_lr],
        rocket_learner=f_rk,
        meta_learner=meta_lr,
    )
    return ens, n_t, n_h


def run_training(force_recompute_features: bool = False) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    split_df.index = split_df.index.astype(str)
    labels = pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
    labels.index = labels.index.astype(str)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)

    grid_ref, feats_68, X_rocket_all, minirocket = _load_or_build_v4_inputs(
        split_df=split_df,
        force_recompute=force_recompute_features,
    )

    unlab_mask = (split_df["split"].eq("unlabelled") & active).to_numpy()
    lab_mask = (split_df["split"].eq("labelled") & active).to_numpy()
    val_mask = (split_df["split"].eq("val") & active).to_numpy()
    test_mask = (split_df["split"].eq("test") & active).to_numpy()

    X_unlab_68 = feats_68.iloc[unlab_mask][list(FEATURE_V4_COLUMNS)].to_numpy(dtype=np.float64)
    X_lab_68 = feats_68.iloc[lab_mask][list(FEATURE_V4_COLUMNS)].to_numpy(dtype=np.float64)
    y_lab = labels.iloc[lab_mask].to_numpy(dtype=int)
    X_val_68 = feats_68.iloc[val_mask][list(FEATURE_V4_COLUMNS)].to_numpy(dtype=np.float64)
    y_val = labels.iloc[val_mask].to_numpy(dtype=int)

    X_unlab_rock = X_rocket_all[unlab_mask]
    X_lab_rock = X_rocket_all[lab_mask]
    X_val_rock = X_rocket_all[val_mask]

    t_u = time.perf_counter()
    unsup_featurizer = UnsupervisedGridFeaturizer()
    unsup_featurizer.fit(X_unlab_68)
    X_unlab_77 = unsup_featurizer.transform(X_unlab_68)
    X_lab_77 = unsup_featurizer.transform(X_lab_68)
    X_val_77 = unsup_featurizer.transform(X_val_68)
    print(f"Fitted UnsupervisedGridFeaturizer (68D->77D) in {time.perf_counter() - t_u:.2f}s.", flush=True)

    val_df_68 = feats_68.iloc[val_mask]
    vac_mask_val = (
        (y_val == 0)
        & (val_df_68["drop_longest_low_run"].to_numpy() >= 14.0)
        & (val_df_68["drop_recovery_index"].to_numpy() >= 0.75)
        & (val_df_68["drop_recovery_index"].to_numpy() <= 1.25)
    )

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rows: list[dict[str, object]] = []
    base_oofs: dict[str, np.ndarray] = {}
    base_vals: dict[str, np.ndarray] = {}
    base_models: dict[str, object] = {}
    base_times: dict[str, float] = {}
    winner_candidates: dict[str, dict[str, object]] = {}

    # 1. Pure MiniROCKET linear & ridge baselines (1,008 PPV features)
    for r_name, r_factory, r_desc in [
        ("v4_minirocket_logreg", lambda: _make_rocket_logreg(0.03, seed=42), "Classical MiniROCKET (1,008 PPV) + LogisticRegression(C=0.03)"),
        ("v4_minirocket_ridge", _make_rocket_ridge, "Classical MiniROCKET (1,008 PPV) + Calibrated RidgeClassifierCV"),
    ]:
        def _fit_r(X_tr, y_tr, f=r_factory):
            m = f()
            m.fit(X_tr, y_tr)
            return m

        oof, f_aps, val_p, m_full, dt = _eval_base_model_cv_and_full(X_lab_rock, y_lab, X_val_rock, skf, _fit_r)
        row = _score_predictions(r_name, X_lab_rock.shape[1], r_desc, y_lab, oof, f_aps, y_val, val_p, vac_mask_val, dt)
        rows.append(row)
        base_oofs[r_name], base_vals[r_name], base_models[r_name], base_times[r_name] = oof, val_p, m_full, dt
        winner_candidates[r_name] = {
            "model": m_full,
            "n_tab_cols": 68,
            "uses_rocket": True,
            "rocket_only": True,
            "row": row,
        }

    # 2. Tabular single-seed & 3-seed bagged base models (68D and 77D)
    base_specs = [
        ("lgbm_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: CalibratedClassifierCV(_make_lgbm(42), method="sigmoid", cv=3).fit(X_tr, y_tr), "Calibrated LightGBM on 68 v4 grid-residual features"),
        ("catboost_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: _make_catboost(42).fit(X_tr, y_tr), "CatBoost(depth=4, iter=380) on 68 v4 grid-residual features"),
        ("xgb_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: CalibratedClassifierCV(_make_xgb(42), method="sigmoid", cv=3).fit(X_tr, y_tr), "Calibrated XGBoost on 68 v4 features"),
        ("hgb_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: CalibratedClassifierCV(_make_hgb(42), method="sigmoid", cv=3).fit(X_tr, y_tr), "Calibrated HistGradientBoosting on 68 v4 features"),
        ("logreg_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: _make_logreg(0.15, 42).fit(X_tr, y_tr), "PowerTransformer + LogisticRegression on 68 v4 features"),
        ("lgbm_bag3_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: _fit_bag3(lambda sd: CalibratedClassifierCV(_make_lgbm(sd), method="sigmoid", cv=3), X_tr, y_tr), "3-seed bagged Calibrated LightGBM on 68 v4 features"),
        ("catboost_bag3_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: _fit_bag3(_make_catboost, X_tr, y_tr), "3-seed bagged CatBoost on 68 v4 features"),
        ("xgb_bag3_68", X_lab_68, X_val_68, 68, lambda X_tr, y_tr: _fit_bag3(lambda sd: CalibratedClassifierCV(_make_xgb(sd), method="sigmoid", cv=3), X_tr, y_tr), "3-seed bagged Calibrated XGBoost on 68 v4 features"),
        ("lgbm_bag3_77", X_lab_77, X_val_77, 77, lambda X_tr, y_tr: _fit_bag3(lambda sd: CalibratedClassifierCV(_make_lgbm(sd), method="sigmoid", cv=3), X_tr, y_tr), "3-seed bagged Calibrated LightGBM on 77 v4+unsup features"),
        ("catboost_bag3_77", X_lab_77, X_val_77, 77, lambda X_tr, y_tr: _fit_bag3(_make_catboost, X_tr, y_tr), "3-seed bagged CatBoost on 77 v4+unsup features"),
        ("xgb_bag3_77", X_lab_77, X_val_77, 77, lambda X_tr, y_tr: _fit_bag3(lambda sd: CalibratedClassifierCV(_make_xgb(sd), method="sigmoid", cv=3), X_tr, y_tr), "3-seed bagged Calibrated XGBoost on 77 v4+unsup features"),
        ("hgb_77", X_lab_77, X_val_77, 77, lambda X_tr, y_tr: CalibratedClassifierCV(_make_hgb(42), method="sigmoid", cv=3).fit(X_tr, y_tr), "Calibrated HistGradientBoosting on 77 v4+unsup features"),
        ("logreg_77", X_lab_77, X_val_77, 77, lambda X_tr, y_tr: _make_logreg(0.15, 42).fit(X_tr, y_tr), "PowerTransformer + LogisticRegression on 77 v4+unsup features"),
    ]

    for b_key, Xl, Xv, n_c, fit_fn, desc in base_specs:
        oof, f_aps, val_p, m_full, dt = _eval_base_model_cv_and_full(Xl, y_lab, Xv, skf, fit_fn)
        row = _score_predictions(f"v4_{b_key}", n_c, desc, y_lab, oof, f_aps, y_val, val_p, vac_mask_val, dt)
        rows.append(row)
        base_oofs[b_key], base_vals[b_key], base_models[b_key], base_times[b_key] = oof, val_p, m_full, dt
        winner_candidates[f"v4_{b_key}"] = {
            "model": m_full,
            "n_tab_cols": n_c,
            "uses_rocket": False,
            "rocket_only": False,
            "row": row,
        }

    # Pick stronger MiniROCKET linear head by CV OOF AP
    best_rk_key = (
        "v4_minirocket_ridge"
        if average_precision_score(y_lab, base_oofs["v4_minirocket_ridge"])
        >= average_precision_score(y_lab, base_oofs["v4_minirocket_logreg"])
        else "v4_minirocket_logreg"
    )

    # 3. Stacked Ensembles (68D, 68D+Rocket, 68D Bagged+Rocket, 77D Bagged+Rocket)
    stack_specs = [
        (
            "v4_stack_68feat",
            68,
            ["lgbm_68", "catboost_68", "xgb_68", "hgb_68", "logreg_68"],
            None,
            68,
            "OOF LogisticRegression meta-stack (LGBM+CatBoost+XGB+HGB+LogReg) on 68 v4 features",
        ),
        (
            "v4_stack_68feat_rocket",
            68 + 1008,
            ["lgbm_68", "catboost_68", "xgb_68", "hgb_68", "logreg_68", best_rk_key],
            best_rk_key,
            68,
            f"OOF Stack (5 tabular + {best_rk_key}) on 68 v4 + 1,008 MiniROCKET features",
        ),
        (
            "v4_multiseed_bagged_stack_rocket",
            68 + 1008,
            ["lgbm_bag3_68", "catboost_bag3_68", "xgb_bag3_68", "hgb_68", "logreg_68", best_rk_key],
            best_rk_key,
            68,
            f"3-seed bagged LGBM/CatBoost/XGB + HGB + LogReg + {best_rk_key} (68+1,008 feat)",
        ),
        (
            "v4_bagged_stack_77feat_rocket",
            77 + 1008,
            ["lgbm_bag3_77", "catboost_bag3_77", "xgb_bag3_77", "hgb_77", "logreg_77", best_rk_key],
            best_rk_key,
            77,
            f"3-seed bagged LGBM/CatBoost/XGB + HGB + LogReg + {best_rk_key} (77+1,008 feat)",
        ),
    ]

    for s_name, s_dim, s_keys, rk_key, n_tab, s_desc in stack_specs:
        s_row, s_ens = _eval_meta_blend(
            name=s_name,
            n_features_desc=s_dim,
            description=s_desc,
            base_keys=s_keys,
            base_oofs=base_oofs,
            base_vals=base_vals,
            base_models=base_models,
            n_tab_cols=n_tab,
            uses_rocket_key=rk_key,
            y_lab=y_lab,
            y_val=y_val,
            vac_mask_val=vac_mask_val,
            skf=skf,
            elapsed_sum=sum(base_times[k] for k in s_keys),
        )
        rows.append(s_row)
        winner_candidates[s_name] = {
            "model": s_ens,
            "n_tab_cols": n_tab,
            "uses_rocket": rk_key is not None,
            "rocket_only": False,
            "row": s_row,
        }

    # 4. Conformal-Filtered Semi-Supervised Learning (uses 24,988 unlabelled meters!)
    t_ssl = time.perf_counter()
    oof_ssl = np.zeros(len(y_lab), dtype=np.float64)
    ssl_fold_aps: list[float] = []
    pseudo_stats: list[tuple[int, int]] = []
    for tr_idx, va_idx in skf.split(X_lab_68, y_lab):
        fold_ens, n_t, n_h = _fit_conformal_ssl_ensemble(
            X_tr_tab=X_lab_68[tr_idx],
            X_tr_rocket=X_lab_rock[tr_idx],
            y_tr=y_lab[tr_idx],
            X_unlab_tab=X_unlab_68,
            X_unlab_rocket=X_unlab_rock,
            n_tab_cols=68,
            sample_weight_pseudo=0.4,
        )
        pseudo_stats.append((n_t, n_h))
        p_ssl = fold_ens.predict_proba_split(X_lab_68[va_idx], X_lab_rock[va_idx])[:, 1]
        oof_ssl[va_idx] = p_ssl
        ssl_fold_aps.append(float(average_precision_score(y_lab[va_idx], p_ssl)))

    full_ssl_ens, n_t_full, n_h_full = _fit_conformal_ssl_ensemble(
        X_tr_tab=X_lab_68,
        X_tr_rocket=X_lab_rock,
        y_tr=y_lab,
        X_unlab_tab=X_unlab_68,
        X_unlab_rocket=X_unlab_rock,
        n_tab_cols=68,
        sample_weight_pseudo=0.4,
    )
    val_ssl_p = full_ssl_ens.predict_proba_split(X_val_68, X_val_rock)[:, 1]
    dt_ssl = time.perf_counter() - t_ssl
    ssl_row = _score_predictions(
        "v4_conformal_ssl_stack",
        68 + 1008,
        f"Conformal SSL (alpha=0.05, +{n_t_full} Theft / +{n_h_full} Honest pseudo-labels, w=0.4) + Rocket Stack",
        y_lab,
        oof_ssl,
        ssl_fold_aps,
        y_val,
        val_ssl_p,
        vac_mask_val,
        dt_ssl,
    )
    print(f"    Conformal SSL fold pseudo-label counts (Theft, Honest): {pseudo_stats}, full=({n_t_full}, {n_h_full})", flush=True)
    rows.append(ssl_row)
    winner_candidates["v4_conformal_ssl_stack"] = {
        "model": full_ssl_ens,
        "n_tab_cols": 68,
        "uses_rocket": True,
        "rocket_only": False,
        "row": ssl_row,
    }

    comp_df = (
        pd.DataFrame(rows)
        .sort_values(["cv_ap_oof", "val_ap", "val_top100_hits"], ascending=False)
        .reset_index(drop=True)
    )
    comp_df.to_csv(CV_VAL_V4_CSV, index=False)
    print(f"\nSaved v4 CV/Val comparison table ({len(comp_df)} models) to {CV_VAL_V4_CSV}.", flush=True)

    # Check Strict Promotion Gate vs v3
    v3_meta = json.loads(META_V3_PATH.read_text(encoding="utf-8"))
    v3_cv_ap = float(v3_meta["cv_ap_oof"])
    v3_val_ap = float(v3_meta["val_metrics"]["ap"])
    best_row = comp_df.iloc[0]
    best_name = str(best_row["model"])
    best_cv_ap = float(best_row["cv_ap_oof"])
    best_val_ap = float(best_row["val_ap"])

    print(
        f"\n>>> Promotion Check vs v3 ({v3_meta['model_name']} CV AP={v3_cv_ap:.4f}, Val AP={v3_val_ap:.4f}): "
        f"Best v4 = {best_name} (CV AP={best_cv_ap:.4f}, Val AP={best_val_ap:.4f}, Top-100={best_row['val_top100_hits']:.3f})",
        flush=True,
    )

    if not (best_cv_ap > v3_cv_ap and best_val_ap > v3_val_ap):
        print(
            "PROMOTION_SKIPPED: Best v4 candidate did not beat BOTH v3 CV AP and v3 Val AP. Keeping v3 in production and leaving test untouched.",
            flush=True,
        )
        return

    cand = winner_candidates[best_name]
    winner_model = cand["model"]
    winner_n_tab = int(cand["n_tab_cols"])
    uses_rocket = bool(cand["uses_rocket"])
    rocket_only = bool(cand["rocket_only"])
    watch_thr = float(best_row["val_watch_thr"])
    high_thr = float(best_row["val_high_thr"])

    # Score untouched test ONCE
    X_test_68 = feats_68.iloc[test_mask][list(FEATURE_V4_COLUMNS)].to_numpy(dtype=np.float64)
    X_test_77 = unsup_featurizer.transform(X_test_68)
    X_test_rock = X_rocket_all[test_mask]
    y_test = labels.iloc[test_mask].to_numpy(dtype=int)

    if rocket_only:
        test_proba = winner_model.predict_proba(X_test_rock)[:, 1]
        val_proba_win = winner_model.predict_proba(X_val_rock)[:, 1]
    elif uses_rocket:
        X_t_tab = X_test_77 if winner_n_tab > 68 else X_test_68
        X_v_tab = X_val_77 if winner_n_tab > 68 else X_val_68
        test_proba = winner_model.predict_proba_split(X_t_tab, X_test_rock)[:, 1]
        val_proba_win = winner_model.predict_proba_split(X_v_tab, X_val_rock)[:, 1]
    else:
        X_t_tab = X_test_77 if winner_n_tab > 68 else X_test_68
        X_v_tab = X_val_77 if winner_n_tab > 68 else X_val_68
        test_proba = winner_model.predict_proba(X_t_tab)[:, 1]
        val_proba_win = winner_model.predict_proba(X_v_tab)[:, 1]

    test_ap = float(average_precision_score(y_test, test_proba))
    test_eval = evaluate(y_test, test_proba, threshold=watch_thr)
    test_brier = float(brier_score_loss(y_test, test_proba))
    test_ece = expected_calibration_error(y_test, test_proba)
    test_df_68 = feats_68.iloc[test_mask]
    vac_mask_test = (
        (y_test == 0)
        & (test_df_68["drop_longest_low_run"].to_numpy() >= 14.0)
        & (test_df_68["drop_recovery_index"].to_numpy() >= 0.75)
        & (test_df_68["drop_recovery_index"].to_numpy() <= 1.25)
    )
    test_vac_fa_high = float((test_proba[vac_mask_test] >= high_thr).mean() * 100.0) if vac_mask_test.any() else 0.0
    val_eval_win = evaluate(y_val, val_proba_win, threshold=watch_thr)

    final_rows = [
        {
            "split": "val",
            "n_meters": int(len(y_val)),
            "n_thieves": int(y_val.sum()),
            "base_rate": round(float(y_val.mean()), 4),
            "model": best_name,
            "watch_threshold": round(watch_thr, 4),
            "high_threshold": round(high_thr, 4),
            "ap": round(float(best_row["val_ap"]), 4),
            "pr_auc": val_eval_win["pr_auc"],
            "f1": val_eval_win["f1"],
            "roc_auc": val_eval_win["roc_auc"],
            "top100_hits": val_eval_win["top100_hits"],
            "brier": round(float(best_row["val_brier"]), 4),
            "ece": round(float(best_row["val_ece"]), 4),
            "vac_fa_high_pct": round(float(best_row["vac_fa_high_pct"]), 2),
        },
        {
            "split": "test",
            "n_meters": int(len(y_test)),
            "n_thieves": int(y_test.sum()),
            "base_rate": round(float(y_test.mean()), 4),
            "model": best_name,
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
    pd.DataFrame(final_rows).to_csv(FINAL_TEST_V4_CSV, index=False)
    print(
        f"Untouched test (1 run, v4): AP={test_ap:.4f} | PR-AUC={test_eval['pr_auc']:.4f} | "
        f"Top-100={test_eval['top100_hits']:.3f} ({test_eval['top100_hits']/y_test.mean():.2f}x lift) | "
        f"ROC={test_eval['roc_auc']:.4f} | ECE={test_ece:.4f} | VacFA@High={test_vac_fa_high:.2f}%",
        flush=True,
    )

    # Auxiliary explainability, conformal, archetypes, twins & drift components (zero val/test leakage)
    tree_explainer_model = _make_lgbm(seed=42)
    tree_explainer_model.fit(X_lab_77, y_lab)

    knn_model = CalibratedClassifierCV(
        make_pipeline(PowerTransformer(), KNeighborsClassifier(n_neighbors=150, weights="distance", n_jobs=1)),
        method="sigmoid",
        cv=3,
    )
    knn_model.fit(X_lab_77, y_lab)

    twin_scaler = PowerTransformer()
    twin_X_scaled = np.clip(
        np.nan_to_num(twin_scaler.fit_transform(X_lab_77), nan=0.0, posinf=15.0, neginf=-15.0),
        -15.0,
        15.0,
    ).astype(np.float32)
    lab_ids = feats_68.iloc[lab_mask].index.astype(str).tolist()
    twin_summary = feats_68.iloc[lab_mask][["lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"]].copy()
    twin_summary.index = twin_summary.index.astype(str)
    twin_summary["FLAG"] = y_lab.astype(int)

    # Archetypes fitted on confirmed labelled thieves + top 500 suspicious unlabelled meters (68D base)
    if uses_rocket or rocket_only:
        p_unlab_prelim = (
            winner_model.predict_proba(X_unlab_rock)[:, 1]
            if rocket_only
            else winner_model.predict_proba_split(X_unlab_77 if winner_n_tab > 68 else X_unlab_68, X_unlab_rock)[:, 1]
        )
    else:
        p_unlab_prelim = winner_model.predict_proba(X_unlab_77 if winner_n_tab > 68 else X_unlab_68)[:, 1]
    top_unlab_idx = np.argsort(p_unlab_prelim)[::-1][:500]
    X_suspicious = np.vstack([X_lab_68[y_lab == 1], X_unlab_68[top_unlab_idx]])
    archetype_clf = TheftArchetypeClassifier(n_clusters=4, random_state=42).fit(X_suspicious, FEATURE_V4_COLUMNS)

    conformal_clf = MondrianConformalClassifier(default_alpha=0.10).fit(y_val, val_proba_win)

    train_pool_df = feats_68.iloc[lab_mask | unlab_mask][list(FEATURE_V4_COLUMNS)]
    drift_ref = fit_drift_reference(train_pool_df, max_sample=2000, seed=42)
    honest_lab_df = feats_68.iloc[lab_mask][list(FEATURE_V4_COLUMNS)].iloc[y_lab == 0]
    honest_medians = {col: float(honest_lab_df[col].median()) for col in FEATURE_V4_COLUMNS}

    set_single_thread_recursive(winner_model)
    set_single_thread_recursive(tree_explainer_model)
    set_single_thread_recursive(knn_model)

    bundle = {
        "version": "4.0",
        "model_name": best_name,
        "settings": str(best_row["description"]),
        "feature_columns": list(FEATURE_V4_COLUMNS),
        "feature_labels": FEATURE_V4_LABELS,
        "unsup_columns": list(UNSUP_FEATURE_COLUMNS),
        "all_columns": list(ALL_V4_FEATURE_COLUMNS),
        "grid_reference": grid_ref,
        "minirocket_transformer": minirocket if (uses_rocket or rocket_only) else None,
        "uses_minirocket": uses_rocket or rocket_only,
        "rocket_only": rocket_only,
        "unsup_featurizer": unsup_featurizer,
        "model": winner_model,
        "n_model_features": int(winner_n_tab),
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
    joblib.dump(bundle, BUNDLE_V4_PATH, compress=3)

    meta = {
        "version": "4.0",
        "model_name": best_name,
        "settings": str(best_row["description"]),
        "sklearn_version": sklearn.__version__,
        "n_base_features": len(FEATURE_V4_COLUMNS),
        "n_unsup_features": len(UNSUP_FEATURE_COLUMNS),
        "n_rocket_features": int(minirocket.n_output_features) if (uses_rocket or rocket_only) else 0,
        "n_total_features": len(ALL_V4_FEATURE_COLUMNS) + (int(minirocket.n_output_features) if (uses_rocket or rocket_only) else 0),
        "n_model_features": int(winner_n_tab),
        "uses_minirocket": uses_rocket or rocket_only,
        "rocket_only": rocket_only,
        "feature_columns": list(FEATURE_V4_COLUMNS),
        "all_columns": list(ALL_V4_FEATURE_COLUMNS),
        "unlabelled_rows": int(len(X_unlab_68)),
        "train_rows": int(len(y_lab)),
        "train_thieves": int(y_lab.sum()),
        "risk_cutoffs": {
            "High": round(high_thr, 4),
            "Watchlist": round(watch_thr, 4),
        },
        "cv_ap_oof": float(best_row["cv_ap_oof"]),
        "cv_ap_mean": float(best_row["cv_ap_mean"]),
        "cv_ap_std": float(best_row["cv_ap_std"]),
        "conformal_val_coverage": conformal_clf.val_coverage_summary_,
        "archetypes": list(archetype_clf.cluster_to_name_.values()),
        "val_metrics": final_rows[0],
        "test_metrics": final_rows[1],
    }
    META_V4_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved v4 bundle to {BUNDLE_V4_PATH} ({BUNDLE_V4_PATH.stat().st_size / 1e6:.2f} MB) and metadata to {META_V4_PATH}.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate classical ML v4 theft-detection models.")
    parser.add_argument("--recompute-features", action="store_true", help="Force recomputation of v4 feature/MiniROCKET caches.")
    args = parser.parse_args()
    run_training(force_recompute_features=args.recompute_features)
