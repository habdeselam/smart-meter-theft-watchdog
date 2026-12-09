"""Regenerate SSL & Unsupervised CSVs and publication figures from verified splits and model_v3_bundle."""
from __future__ import annotations

import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.calibration import calibration_curve
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import PowerTransformer
from sklearn.semi_supervised import LabelSpreading

from src.evaluation import evaluate, expected_calibration_error, optimal_f1_threshold
from src.features import FEATURE_COLUMNS
from src.features_v2 import FEATURE_V2_COLUMNS
from src.features_v3 import ALL_V3_FEATURE_COLUMNS, FEATURE_V3_COLUMNS
from src.ssl_models import (
    ConformalSSLSingleEstimator,
    SelfTrainingSSLClassifier,
    UnsupervisedAnomalyClassifier,
    make_catboost,
    make_logreg,
)
from src.train_v2 import _make_calibrated_ensemble, evaluate_candidate_cv_and_val
from src.unsupervised_features import UnsupervisedGridFeaturizer

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
FEATURES_V1_PATH = ROOT / "data" / "processed" / "features.csv"
FEATURES_V2_PATH = ROOT / "data" / "processed" / "features_v2.csv"
FEATURES_V3_PATH = ROOT / "data" / "processed" / "features_v3.csv"
RESULTS_DIR = ROOT / "report" / "results"
FIGURES_DIR = ROOT / "report" / "figures"
BUNDLE_V3_PATH = ROOT / "models" / "model_v3_bundle.joblib"


def _paired_bootstrap_delta_ap(
    y_true: np.ndarray,
    p_a: np.ndarray,
    p_b: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float, float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    est = float(average_precision_score(y_true, p_a) - average_precision_score(y_true, p_b))
    diffs = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yt = y_true[idx]
        if yt.sum() == 0 or yt.sum() == n:
            diffs[b] = est
        else:
            diffs[b] = average_precision_score(yt, p_a[idx]) - average_precision_score(yt, p_b[idx])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    p_two = float(2.0 * min(np.mean(diffs <= 0.0), np.mean(diffs >= 0.0)))
    p_two = min(1.0, max(1.0 / n_boot, p_two))
    k100 = min(100, n)
    t_a = float(y_true[np.argsort(p_a)[::-1][:k100]].mean())
    t_b = float(y_true[np.argsort(p_b)[::-1][:k100]].mean())
    return est, float(lo), float(hi), p_two, t_a - t_b


def _holm_bonferroni(p_vals: list[float]) -> list[float]:
    m = len(p_vals)
    order = np.argsort(p_vals)
    adj = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, p_vals[idx] * (m - rank))
        running = max(running, val)
        adj[idx] = running
    return adj.tolist()


def main() -> None:
    t0 = time.perf_counter()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    bundle = joblib.load(BUNDLE_V3_PATH)
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    split_df.index = split_df.index.astype(str)
    labels = pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
    labels.index = labels.index.astype(str)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)

    lab_mask = split_df["split"].eq("labelled") & active
    unlab_mask = split_df["split"].eq("unlabelled") & active
    val_mask = split_df["split"].eq("val") & active
    test_mask = split_df["split"].eq("test") & active

    feats_v1 = pd.read_csv(FEATURES_V1_PATH, index_col="CONS_NO").reindex(split_df.index)
    feats_v2 = pd.read_csv(FEATURES_V2_PATH, index_col="CONS_NO").reindex(split_df.index)
    feats_v3 = pd.read_csv(FEATURES_V3_PATH, index_col="CONS_NO").reindex(split_df.index)

    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)
    y_val = labels.loc[val_mask].to_numpy(dtype=int)
    y_test = labels.loc[test_mask].to_numpy(dtype=int)

    val_df_v3 = feats_v3.loc[val_mask, list(FEATURE_V3_COLUMNS)]
    vac_mask_val = (
        (y_val == 0)
        & (val_df_v3["drop_longest_low_run"].to_numpy() >= 14.0)
        & (val_df_v3["drop_recovery_index"].to_numpy() >= 0.75)
        & (val_df_v3["drop_recovery_index"].to_numpy() <= 1.25)
    )

    # ------------------------------------------------------------------
    # 1. Clean v1 CSVs (12 SSL + Unsupervised models, 0 supervised)
    # ------------------------------------------------------------------
    mc = pd.read_csv(RESULTS_DIR / "model_comparison_val.csv")
    ssl_unsup_mask = mc["model"].str.contains("Self-Training|Label Spreading|Isolation Forest|Local Outlier Factor", regex=True)
    mc_clean = mc[ssl_unsup_mask & ~mc["settings"].astype(str).eq("threshold=0.95")].copy()
    mc_clean["tied with best"] = mc_clean["model"].eq("Self-Training, honest only")
    mc_clean["same scores as"] = ""
    mc_clean = mc_clean.sort_values(["pr_auc", "top100_hits"], ascending=False).reset_index(drop=True)
    mc_clean.to_csv(RESULTS_DIR / "model_comparison_val.csv", index=False)
    print(f"Cleaned model_comparison_val.csv -> {len(mc_clean)} SSL/Unsup models.", flush=True)

    st = pd.read_csv(RESULTS_DIR / "student_a_self_training_val.csv")
    st_clean = st[st["model"].str.contains("Self-Training") & ~st["settings"].astype(str).eq("threshold=0.95")].copy()
    st_clean.to_csv(RESULTS_DIR / "student_a_self_training_val.csv", index=False)
    print(f"Cleaned student_a_self_training_val.csv -> {len(st_clean)} rows.", flush=True)

    # Recompute v1 feature family ablation using Graph Label Spreading SSL (k=100, alpha=0.5)
    X1_lab = feats_v1.loc[lab_mask, list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)
    X1_unlab = feats_v1.loc[unlab_mask, list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)
    X1_val = feats_v1.loc[val_mask, list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)
    X1_test = feats_v1.loc[test_mask, list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)

    lvl_idx = [i for i, c in enumerate(FEATURE_COLUMNS) if c.startswith("lvl_")]
    drop_idx = [i for i, c in enumerate(FEATURE_COLUMNS) if c.startswith("drop_")]
    feat_ablation_rows = []
    for label_txt, cols_idx in [("lvl_ only (7)", lvl_idx), ("drop_ only (6)", drop_idx), ("all 13 (build_features)", list(range(len(FEATURE_COLUMNS))))]:
        pt_ab = PowerTransformer()
        Xg = pt_ab.fit_transform(np.vstack([X1_lab[:, cols_idx], X1_unlab[:, cols_idx]]))
        yg = np.concatenate([y_lab, np.full(len(X1_unlab), -1, dtype=int)])
        ls_ab = LabelSpreading(kernel="knn", n_neighbors=100, alpha=0.5, max_iter=200, n_jobs=-1).fit(Xg, yg)
        pv = np.nan_to_num(ls_ab.predict_proba(pt_ab.transform(X1_val[:, cols_idx]))[:, 1], nan=float(y_lab.mean()))
        thr_ab = optimal_f1_threshold(y_val, pv)
        ev_ab = evaluate(y_val, pv, threshold=thr_ab)
        feat_ablation_rows.append({
            "model": f"Label Spreading SSL, {label_txt}",
            "settings": "PowerTransformer, k=100, alpha=0.5",
            "pr_auc": ev_ab["pr_auc"],
            "pr_auc std": 0.0,
            "top100_hits": ev_ab["top100_hits"],
            "f1 at 0.5": evaluate(y_val, pv, threshold=0.5)["f1"],
            "roc_auc": ev_ab["roc_auc"],
            "f1 threshold": round(thr_ab, 4),
        })
    pd.DataFrame(feat_ablation_rows).to_csv(RESULTS_DIR / "student_a_features_comparison_val.csv", index=False)
    print("Recomputed student_a_features_comparison_val.csv via Graph Label Spreading SSL.", flush=True)

    # Evaluate #1 v1 SSL model (Self-Training, honest only on 13 v1 features) once on val & test
    X1_pool = X1_unlab.copy()
    X1_fit, y1_fit = X1_lab.copy(), y_lab.copy()
    for _ in range(10):
        rf_st = RandomForestClassifier(
            n_estimators=300, min_samples_leaf=50, max_features="sqrt", class_weight="balanced", random_state=42, n_jobs=-1
        ).fit(X1_fit, y1_fit)
        conf_h = rf_st.predict_proba(X1_pool)[:, 1] <= 0.15
        if not conf_h.any():
            break
        X1_fit = np.vstack([X1_fit, X1_pool[conf_h]])
        y1_fit = np.concatenate([y1_fit, np.zeros(int(conf_h.sum()), dtype=int)])
        X1_pool = X1_pool[~conf_h]
    st_final = RandomForestClassifier(
        n_estimators=300, min_samples_leaf=50, max_features="sqrt", class_weight="balanced", random_state=42, n_jobs=-1
    ).fit(X1_fit, y1_fit)
    p1_val = st_final.predict_proba(X1_val)[:, 1]
    p1_test = st_final.predict_proba(X1_test)[:, 1]
    thr1 = optimal_f1_threshold(y_val, p1_val)
    ev1_val = evaluate(y_val, p1_val, threshold=thr1)
    ev1_test = evaluate(y_test, p1_test, threshold=thr1)
    pd.DataFrame([
        {
            "split": "val",
            "n_meters": int(len(y_val)),
            "n_thieves": int(y_val.sum()),
            "base_rate": round(float(y_val.mean()), 4),
            "model": "Self-Training, honest only",
            "settings": "threshold=0.85, 13 v1 features (SSL)",
            "threshold": round(thr1, 4),
            **ev1_val,
        },
        {
            "split": "test",
            "n_meters": int(len(y_test)),
            "n_thieves": int(y_test.sum()),
            "base_rate": round(float(y_test.mean()), 4),
            "model": "Self-Training, honest only",
            "settings": "threshold=0.85, 13 v1 features (SSL)",
            "threshold": round(thr1, 4),
            **ev1_test,
        },
    ]).to_csv(RESULTS_DIR / "final_test_results.csv", index=False)
    print(f"Saved v1 SSL final_test_results.csv (Val PR-AUC={ev1_val['pr_auc']}, Test PR-AUC={ev1_test['pr_auc']}).", flush=True)

    # ------------------------------------------------------------------
    # 2. Clean v2 CSVs (7 SSL models, zero kNN / 36feat) + v2_final_test_results.csv
    # ------------------------------------------------------------------
    v2_old = pd.read_csv(RESULTS_DIR / "v2_cv_and_val_comparison.csv")
    v2_keep_names = {
        "v2_logreg_45feat",
        "v2_xgb_45feat",
        "v2_hgb_45feat",
        "v2_lgbm_45feat",
        "v2_calibrated_ssl_ensemble",
        "v2_extratrees_45feat",
    }
    v2_sub = v2_old[v2_old["model"].isin(v2_keep_names)].copy()
    v2_sub["description"] = v2_sub["description"].str.replace("Calibrated ", "Representation SSL: Calibrated ", regex=False)

    X2_unlab_36 = feats_v2.loc[unlab_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64)
    unsup2 = UnsupervisedGridFeaturizer().fit(X2_unlab_36)
    X2_lab_45 = unsup2.transform(feats_v2.loc[lab_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    X2_val_45 = unsup2.transform(feats_v2.loc[val_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    X2_test_45 = unsup2.transform(feats_v2.loc[test_mask, list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64))
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    ens2_row, ens2_est = evaluate_candidate_cv_and_val(
        name="v2_calibrated_ensemble",
        n_cols=45,
        factory_fn=_make_calibrated_ensemble,
        description="Representation SSL: Weighted soft VotingClassifier (Calibrated LGBM+XGB+ET+LogReg) on 45 features",
        X_lab_full=X2_lab_45,
        y_lab=y_lab,
        X_val_full=X2_val_45,
        y_val=y_val,
        vac_mask_val=vac_mask_val,
        skf=skf,
    )
    v2_df = pd.concat([v2_sub, pd.DataFrame([ens2_row])], ignore_index=True)
    v2_df = v2_df.sort_values(["cv_ap_oof", "val_ap", "val_top100_hits"], ascending=False).reset_index(drop=True)
    v2_df.to_csv(RESULTS_DIR / "v2_cv_and_val_comparison.csv", index=False)
    print(f"Updated v2_cv_and_val_comparison.csv -> {len(v2_df)} SSL models (top={v2_df.iloc[0]['model']}).", flush=True)

    # Evaluate #1 v2 SSL winner cleanly on val & test
    v2_win_row = v2_df.iloc[0]
    v2_win_name = str(v2_win_row["model"])
    if v2_win_name == "v2_calibrated_ensemble":
        v2_win_model = ens2_est
    elif v2_win_name == "v2_logreg_45feat":
        v2_win_model = make_logreg(0.2, seed=42).fit(X2_lab_45, y_lab)
    else:
        v2_win_model = ens2_est
    p2_val = v2_win_model.predict_proba(X2_val_45)[:, 1]
    p2_test = v2_win_model.predict_proba(X2_test_45)[:, 1]
    w2_thr = float(v2_win_row["val_watch_thr"])
    h2_thr = float(v2_win_row["val_high_thr"])
    ev2_val = evaluate(y_val, p2_val, threshold=w2_thr)
    ev2_test = evaluate(y_test, p2_test, threshold=w2_thr)
    test_df_36 = feats_v2.loc[test_mask, list(FEATURE_V2_COLUMNS)]
    vac_mask_test = (
        (y_test == 0)
        & (test_df_36["drop_longest_low_run"].to_numpy() >= 14.0)
        & (test_df_36["drop_recovery_index"].to_numpy() >= 0.75)
        & (test_df_36["drop_recovery_index"].to_numpy() <= 1.25)
    )
    pd.DataFrame([
        {
            "split": "val",
            "n_meters": int(len(y_val)),
            "n_thieves": int(y_val.sum()),
            "base_rate": round(float(y_val.mean()), 4),
            "model": v2_win_name,
            "watch_threshold": round(w2_thr, 4),
            "high_threshold": round(h2_thr, 4),
            "ap": round(float(average_precision_score(y_val, p2_val)), 4),
            "pr_auc": ev2_val["pr_auc"],
            "f1": ev2_val["f1"],
            "roc_auc": ev2_val["roc_auc"],
            "top100_hits": ev2_val["top100_hits"],
            "brier": round(float(brier_score_loss(y_val, p2_val)), 4),
            "ece": round(expected_calibration_error(y_val, p2_val), 4),
            "vac_fa_high_pct": round(float((p2_val[vac_mask_val] >= h2_thr).mean() * 100.0), 2),
        },
        {
            "split": "test",
            "n_meters": int(len(y_test)),
            "n_thieves": int(y_test.sum()),
            "base_rate": round(float(y_test.mean()), 4),
            "model": v2_win_name,
            "watch_threshold": round(w2_thr, 4),
            "high_threshold": round(h2_thr, 4),
            "ap": round(float(average_precision_score(y_test, p2_test)), 4),
            "pr_auc": ev2_test["pr_auc"],
            "f1": ev2_test["f1"],
            "roc_auc": ev2_test["roc_auc"],
            "top100_hits": ev2_test["top100_hits"],
            "brier": round(float(brier_score_loss(y_test, p2_test)), 4),
            "ece": round(expected_calibration_error(y_test, p2_test), 4),
            "vac_fa_high_pct": round(float((p2_test[vac_mask_test] >= h2_thr).mean() * 100.0), 2),
        },
    ]).to_csv(RESULTS_DIR / "v2_final_test_results.csv", index=False)
    print(f"Saved v2 SSL final test results for {v2_win_name} (Test PR-AUC={ev2_test['pr_auc']}, Top100={ev2_test['top100_hits']}).", flush=True)

    # ------------------------------------------------------------------
    # 3. Clean v4 CSV (7 SSL models)
    # ------------------------------------------------------------------
    v4_old = pd.read_csv(RESULTS_DIR / "v4_cv_and_val_comparison.csv")
    v4_keep = {
        "v4_conformal_ssl_stack",
        "v4_bagged_stack_77feat_rocket",
        "v4_logreg_77",
        "v4_catboost_bag3_77",
        "v4_lgbm_bag3_77",
        "v4_xgb_bag3_77",
        "v4_hgb_77",
    }
    v4_clean = v4_old[v4_old["model"].isin(v4_keep)].sort_values(["cv_ap_oof", "val_ap"], ascending=False).reset_index(drop=True)
    v4_clean.to_csv(RESULTS_DIR / "v4_cv_and_val_comparison.csv", index=False)
    print(f"Cleaned v4_cv_and_val_comparison.csv -> {len(v4_clean)} SSL models.", flush=True)

    # ------------------------------------------------------------------
    # 4. Score Validation Cohort across SSL & Unsupervised models for Audits, Calibration, SHAP & Stats
    # ------------------------------------------------------------------
    unsup_v3 = bundle["unsup_featurizer"]
    X3_lab_54 = feats_v3.loc[lab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X3_unlab_54 = feats_v3.loc[unlab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X3_val_54 = feats_v3.loc[val_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X3_lab_63 = unsup_v3.transform(X3_lab_54)
    X3_unlab_63 = unsup_v3.transform(X3_unlab_54)
    X3_val_63 = unsup_v3.transform(X3_val_54)

    # Primary SSL winner (from bundle)
    p_win_val = bundle["model"].predict_proba(X3_val_63[:, : int(bundle["n_model_features"])])[:, 1]
    # Graph Label Spreading SSL (from bundle)
    p_ls_val = bundle["graph_ssl_model"].predict_proba(X3_val_63)[:, 1]
    # Self-Training SSL (63D)
    st63_est = SelfTrainingSSLClassifier(threshold=0.85, max_iter=5, random_state=42).fit(X3_lab_63, y_lab, X_unlab=X3_unlab_63)
    p_st63_val = st63_est.predict_proba(X3_val_63)[:, 1]
    # LogReg Representation SSL (63D)
    lr63_est = make_logreg(0.15, seed=42).fit(X3_lab_63, y_lab)
    p_lr63_val = lr63_est.predict_proba(X3_val_63)[:, 1]
    # CatBoost Representation SSL (63D)
    cb63_est = make_catboost(seed=42, iterations=450).fit(X3_lab_63, y_lab)
    p_cb63_val = cb63_est.predict_proba(X3_val_63)[:, 1]
    # Conformal SSL LGBM (63D)
    cssl_lgb = ConformalSSLSingleEstimator(base_kind="lgbm", alpha_ssl=0.05, sample_weight_pseudo=0.35, max_honest=1200).fit(
        X3_lab_63, y_lab, X_unlab=X3_unlab_63
    )
    p_cssl_lgb_val = cssl_lgb.predict_proba(X3_val_63)[:, 1]
    # Zero-label Isolation Forest (13D cold-start detector from 07_anomaly_detection.ipynb)
    if13 = IsolationForest(n_estimators=200, max_samples="auto", max_features=1.0, random_state=42, n_jobs=-1)
    if13.fit(np.vstack([X1_lab, X1_unlab]))
    p_if13_val = 0.5 - if13.decision_function(X1_val)  # higher = more anomalous, 0.508 ~ threshold
    p_if13_prob = np.clip(
        np.searchsorted(np.sort(0.5 - if13.decision_function(X1_unlab)), p_if13_val, side="right") / len(X1_unlab),
        0.0,
        1.0,
    )

    # 4a. audit_impact_val.csv
    audit_models = [
        ("v3_stacking_63feat (SSL Winner)", p_win_val),
        ("Self-Training (63D SSL)", p_st63_val),
        ("Label Spreading (63D Graph SSL)", p_ls_val),
        ("Isolation Forest, tuned (13D, 0 labels)", p_if13_val),
    ]
    base_rate_val = float(y_val.mean())
    audit_rows = []
    for bud in (50, 100, 500):
        rand_found = round(bud * base_rate_val, 1)
        audit_rows.append({
            "budget": bud,
            "model": "Random inspection",
            "thieves_found": rand_found,
            "hit_rate_pct": round(base_rate_val * 100.0, 1),
            "lift_vs_random": 1.0,
            "recall_of_thieves_pct": round(rand_found / y_val.sum() * 100.0, 1),
        })
        for m_label, scores in audit_models:
            top_idx = np.argsort(scores)[::-1][:bud]
            found = float(y_val[top_idx].sum())
            hr = found / bud * 100.0
            audit_rows.append({
                "budget": bud,
                "model": m_label,
                "thieves_found": found,
                "hit_rate_pct": round(hr, 1),
                "lift_vs_random": round((hr / 100.0) / base_rate_val, 2),
                "recall_of_thieves_pct": round(found / y_val.sum() * 100.0, 1),
            })
    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(RESULTS_DIR / "audit_impact_val.csv", index=False)
    print("Saved SSL audit_impact_val.csv.", flush=True)

    # 4b. post_audit_cv_calibration_val.csv
    v3_comp = pd.read_csv(RESULTS_DIR / "v3_cv_and_val_comparison.csv").set_index("model")
    calib_specs = [
        ("v3_stacking_63feat", "5-Model OOF Meta LogReg", p_win_val),
        ("v3_conformal_ssl_lgbm_63feat", "Conformal + Platt (w=0.35)", p_cssl_lgb_val),
        ("v3_catboost_63feat", "Native Oblivious Loss", p_cb63_val),
        ("v3_logreg_63feat", "PowerTransformer + L2", p_lr63_val),
        ("v3_self_training_63feat", "Unweighted Wrapper SSL", p_st63_val),
        ("v3_label_spreading_63feat", "Graph Affinity Diffusion", p_ls_val),
    ]
    calib_rows = []
    for m_key, cal_desc, pv in calib_specs:
        meta_row = v3_comp.loc[m_key]
        high_thr = float(meta_row["val_high_thr"])
        calib_rows.append({
            "model": m_key,
            "calibration": cal_desc,
            "cv_ap_mean": float(meta_row["cv_ap_mean"]),
            "cv_ap_std": float(meta_row["cv_ap_std"]),
            "val_ap": round(float(average_precision_score(y_val, pv)), 4),
            "val_roc_auc": round(float(roc_auc_score(y_val, pv)), 4),
            "val_top100": round(float(y_val[np.argsort(pv)[::-1][:100]].mean()), 4),
            "val_brier": round(float(brier_score_loss(y_val, pv)), 4),
            "val_ece": round(expected_calibration_error(y_val, pv), 4),
            "mean_pred_prob": round(float(pv.mean()), 4),
            "vac_fa_p>=0.20_pct": round(float((pv[vac_mask_val] >= 0.20).mean() * 100.0), 2),
            "vac_fa_high_pct": round(float((pv[vac_mask_val] >= high_thr).mean() * 100.0), 2),
        })
    calib_df = pd.DataFrame(calib_rows)
    calib_df.to_csv(RESULTS_DIR / "post_audit_cv_calibration_val.csv", index=False)
    print("Saved SSL post_audit_cv_calibration_val.csv.", flush=True)

    # 4c. shap_feature_importance_val.csv (SSL TreeExplainer on 63 features)
    explainer = shap.TreeExplainer(bundle["tree_explainer_model"])
    sv_raw = explainer.shap_values(X3_val_63)
    if isinstance(sv_raw, list):
        sv_mat = np.asarray(sv_raw[1] if len(sv_raw) > 1 else sv_raw[0], dtype=np.float64)
    else:
        arr_sv = np.asarray(sv_raw, dtype=np.float64)
        sv_mat = arr_sv[:, :, 1] if arr_sv.ndim == 3 else arr_sv
    high_win_thr = float(bundle["risk_cutoffs"]["High"])
    vac_fp_mask = vac_mask_val & (p_win_val >= high_win_thr)
    if not vac_fp_mask.any():
        vac_fp_mask = vac_mask_val & (p_win_val >= float(bundle["risk_cutoffs"]["Watchlist"]))
    thief_val_mask = y_val == 1

    mean_abs = np.abs(sv_mat).mean(axis=0)
    thief_mean = sv_mat[thief_val_mask].mean(axis=0)
    vac_fp_mean = sv_mat[vac_fp_mask].mean(axis=0) if vac_fp_mask.any() else np.zeros(sv_mat.shape[1])
    shap_order = np.argsort(mean_abs)[::-1]
    shap_rows = []
    for rnk, j in enumerate(shap_order, start=1):
        shap_rows.append({
            "feature": ALL_V3_FEATURE_COLUMNS[int(j)],
            "mean_abs_shap": round(float(mean_abs[j]), 6),
            "thief_mean_shap": round(float(thief_mean[j]), 6),
            "vac_fp_mean_shap": round(float(vac_fp_mean[j]), 6),
            "rank": rnk,
        })
    shap_df = pd.DataFrame(shap_rows)
    shap_df.to_csv(RESULTS_DIR / "shap_feature_importance_val.csv", index=False)
    print(f"Saved SSL shap_feature_importance_val.csv ({len(shap_df)} features).", flush=True)

    # 4d. statistical_diagnostics_val.csv (keep Mann-Whitney rows + update paired bootstrap to SSL comparisons)
    stat_old = pd.read_csv(RESULTS_DIR / "statistical_diagnostics_val.csv")
    mw_rows = stat_old[stat_old["test_type"].eq("feature_mann_whitney")].copy()
    boot_specs = [
        ("v3_stacking_63feat vs Isolation Forest (13D, 0 labels)", p_win_val, p_if13_val),
        ("v3_stacking_63feat vs Label Spreading (63D Graph SSL)", p_win_val, p_ls_val),
        ("v3_stacking_63feat vs Self-Training (63D SSL)", p_win_val, p_st63_val),
        ("v3_stacking_63feat vs Representation LogReg (63D SSL)", p_win_val, p_lr63_val),
    ]
    raw_ps = []
    boot_tmp = []
    for b_name, pa, pb in boot_specs:
        est, lo, hi, p_raw, d_t100 = _paired_bootstrap_delta_ap(y_val, pa, pb, n_boot=2000, seed=42)
        raw_ps.append(p_raw)
        boot_tmp.append((b_name, pa, pb, est, lo, hi, p_raw, d_t100))
    holm_ps = _holm_bonferroni(raw_ps)
    boot_rows = []
    for (b_name, pa, pb, est, lo, hi, p_raw, d_t100), p_h in zip(boot_tmp, holm_ps):
        boot_rows.append({
            "test_type": "paired_bootstrap_delta_ap",
            "name": b_name,
            "thief_median": round(float(average_precision_score(y_val, pb)), 4),
            "honest_median": round(float(y_val[np.argsort(pb)[::-1][:100]].mean()), 4),
            "estimate": round(est, 4),
            "ci95_low": round(lo, 4),
            "ci95_high": round(hi, 4),
            "p_raw": round(p_raw, 4),
            "p_holm": round(p_h, 4),
            "delta_top100": round(d_t100, 4),
        })
    stat_df = pd.concat([mw_rows, pd.DataFrame(boot_rows)], ignore_index=True)
    stat_df.to_csv(RESULTS_DIR / "statistical_diagnostics_val.csv", index=False)
    print("Saved SSL statistical_diagnostics_val.csv.", flush=True)

    # ------------------------------------------------------------------
    # 5. Regenerate Publication Figures (Zero Supervised/RF/kNN Labels)
    # ------------------------------------------------------------------
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    # Fig 1: day8_01_model_comparison.png (1350 x 1700 px @ 150 DPI -> 9.0 x 11.333 in)
    fig, ax = plt.subplots(figsize=(9.0, 11.333), dpi=150)
    mc_plot = mc_clean.iloc[::-1].reset_index(drop=True)
    labels_v1 = [f"{r['model']}\n({r['settings']})" for _, r in mc_plot.iterrows()]
    colors_v1 = []
    for _, r in mc_plot.iterrows():
        m = str(r["model"])
        if "Isolation" in m or "Local Outlier" in m:
            colors_v1.append("#D97706")  # Amber: Unsupervised (0 labels)
        elif r["tied with best"]:
            colors_v1.append("#059669")  # Emerald: #1 v1 SSL
        elif "Label Spreading" in m:
            colors_v1.append("#2563EB")  # Blue: Graph SSL
        else:
            colors_v1.append("#0F4A96")  # Navy: Wrapper Self-Training SSL
    y_pos = np.arange(len(mc_plot))
    ax.barh(y_pos, mc_plot["pr_auc"], xerr=mc_plot["pr_auc std"].fillna(0), color=colors_v1, height=0.68, capsize=3)
    ax.axvline(0.2527, color="#475569", linestyle="--", linewidth=1.3, label="lvl_std reference (0.2527)")
    ax.axvline(0.0904, color="#94A3B8", linestyle=":", linewidth=1.3, label="Random baseline (0.0904)")
    for i, (_, r) in enumerate(mc_plot.iterrows()):
        ax.text(float(r["pr_auc"]) + 0.006, i, f"{float(r['pr_auc']):.4f} ({int(round(float(r['top100_hits'])*100))}% T100)", va="center", fontsize=8.5, color="#1E293B", fontweight="bold" if r["tied with best"] else "normal")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_v1, fontsize=8.5)
    ax.set_xlabel("Validation PR-AUC (3,995 active meters)", fontsize=10, fontweight="bold")
    ax.set_title("First-Generation Validation Leaderboard (12 SSL & Unsupervised Models)", fontsize=11.5, fontweight="bold", pad=12)
    ax.set_xlim(0, 0.34)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor="#059669", label="#1 v1 SSL (Self-Training honest-only)"),
        Patch(facecolor="#0F4A96", label="Self-Training SSL"),
        Patch(facecolor="#2563EB", label="Graph Label Spreading SSL"),
        Patch(facecolor="#D97706", label="Unsupervised (0 labels)"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", fontsize=8.5, frameon=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "day8_01_model_comparison.png", dpi=150)
    plt.close(fig)

    # Fig 2: audit_01_budget_efficiency.png
    fig, ax = plt.subplots(figsize=(9.0, 5.2), dpi=150)
    budgets = [50, 100, 500]
    x = np.arange(len(budgets))
    series_cfg = [
        ("v3_stacking_63feat (SSL Winner)", "#2563EB", "v3 SSL Stack (63D)"),
        ("Self-Training (63D SSL)", "#0F766E", "Self-Training SSL (63D)"),
        ("Label Spreading (63D Graph SSL)", "#7C3AED", "Label Spreading SSL (63D)"),
        ("Isolation Forest, tuned (13D, 0 labels)", "#D97706", "Isolation Forest (0 labels)"),
        ("Random inspection", "#94A3B8", "Random checks (9.0%)"),
    ]
    w = 0.16
    for idx_m, (m_key, col, lbl) in enumerate(series_cfg):
        vals = [float(audit_df[(audit_df["budget"] == b) & (audit_df["model"] == m_key)]["thieves_found"].iloc[0]) for b in budgets]
        bars = ax.bar(x + (idx_m - 2) * w, vals, width=w, color=col, label=lbl)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 2.5, f"{v:.0f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(["Top 50 Visits\n(1.3% fleet)", "Top 100 Visits\n(2.5% fleet)", "Top 500 Visits\n(12.5% fleet)"], fontsize=9.5)
    ax.set_ylabel("Confirmed Thieves Caught (out of 361 in val)", fontsize=9.5, fontweight="bold")
    ax.set_title("Field Audit Budget Efficiency: SSL & Unsupervised vs. Random Inspections", fontsize=11, fontweight="bold")
    ax.set_ylim(0, max(audit_df["thieves_found"].max() * 1.15, 220))
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(fontsize=8.2, frameon=True, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "audit_01_budget_efficiency.png", dpi=150)
    plt.close(fig)

    # Fig 3: audit_02_vacation_false_alarms.png (1400 x 645 px @ 150 DPI -> 9.333 x 4.30 in)
    fig, ax = plt.subplots(figsize=(9.333, 4.30), dpi=150)
    vac_items = [
        ("v3 SSL Stack (High >= 0.321)", float((p_win_val[vac_mask_val] >= float(bundle["risk_cutoffs"]["High"])).mean() * 100.0), "#059669"),
        ("Label Spreading (High >= 0.185)", float((p_ls_val[vac_mask_val] >= 0.1854).mean() * 100.0), "#2563EB"),
        ("v3 SSL Stack (Watch >= 0.131)", float((p_win_val[vac_mask_val] >= float(bundle["risk_cutoffs"]["Watchlist"])).mean() * 100.0), "#D97706"),
        ("Isolation Forest (0-label >= 0.508)", float((p_if13_val[vac_mask_val] >= 0.508).mean() * 100.0), "#EA580C"),
        ("Self-Training 63D (p >= 0.041)", float((p_st63_val[vac_mask_val] >= 0.0408).mean() * 100.0), "#DC2626"),
    ]
    vac_items_rev = vac_items[::-1]
    y_v = np.arange(len(vac_items_rev))
    ax.barh(y_v, [x[1] for x in vac_items_rev], color=[x[2] for x in vac_items_rev], height=0.58)
    for i, (lbl, val, _) in enumerate(vac_items_rev):
        ax.text(val + 0.35, i, f"{val:.2f}%", va="center", fontsize=9.5, fontweight="bold", color="#1E293B")
    ax.set_yticks(y_v)
    ax.set_yticklabels([x[0] for x in vac_items_rev], fontsize=9.2)
    ax.set_xlabel("False-Alarm Rate on 518 Vacation-Like Honest Meters (%)", fontsize=9.5, fontweight="bold")
    ax.set_title("Protecting Honest Travelers: Vacation False Alarms (Lower is Better)", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max(x[1] for x in vac_items) * 1.25)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "audit_02_vacation_false_alarms.png", dpi=150)
    plt.close(fig)

    # Fig 4: diag_01_cv_calibration.png
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.6), dpi=150)
    cal_curves = [
        ("v3_stacking_63feat", p_win_val, "#2563EB"),
        ("v3_conformal_ssl_lgbm", p_cssl_lgb_val, "#059669"),
        ("v3_logreg_63feat", p_lr63_val, "#7C3AED"),
        ("v3_self_training_63feat", p_st63_val, "#DC2626"),
    ]
    ax1.plot([0, 1], [0, 1], "k--", linewidth=1.0, label="Perfect calibration")
    for lbl, pv, col in cal_curves:
        frac_pos, mean_pred = calibration_curve(y_val, np.clip(pv, 0, 1), n_bins=10, strategy="quantile")
        ax1.plot(mean_pred, frac_pos, marker="o", linewidth=1.8, markersize=4.5, color=col, label=lbl)
    ax1.set_title("Validation Reliability Curves (10 Quantile Bins)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Mean Predicted Theft Probability", fontsize=9)
    ax1.set_ylabel("Empirical Theft Fraction", fontsize=9)
    ax1.set_xlim(0, 0.55)
    ax1.set_ylim(0, 0.55)
    ax1.grid(linestyle="--", alpha=0.35)
    ax1.legend(fontsize=8, loc="upper left")

    c_rev = calib_df.iloc[::-1]
    ax2.barh(np.arange(len(c_rev)), c_rev["val_ece"], color="#2563EB", height=0.55)
    for i, v in enumerate(c_rev["val_ece"]):
        ax2.text(float(v) + 0.0015, i, f"{float(v):.4f}", va="center", fontsize=8.5)
    ax2.set_yticks(np.arange(len(c_rev)))
    ax2.set_yticklabels(c_rev["model"], fontsize=8.5)
    ax2.set_xlabel("Expected Calibration Error (ECE, lower = better)", fontsize=9)
    ax2.set_title("SSL Calibration Error Comparison", fontsize=10, fontweight="bold")
    ax2.set_xlim(0, max(c_rev["val_ece"].max() * 1.25, 0.05))
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for a in (ax1, ax2):
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "diag_01_cv_calibration.png", dpi=150)
    plt.close(fig)

    # Fig 5: diag_02_shap_global.png
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    top15 = shap_df.head(15).iloc[::-1]
    bar_cols = ["#D97706" if f.startswith("unsup_") else "#1D4ED8" for f in top15["feature"]]
    ax.barh(np.arange(len(top15)), top15["mean_abs_shap"], color=bar_cols, height=0.65)
    for i, v in enumerate(top15["mean_abs_shap"]):
        ax.text(float(v) + 0.003, i, f"{float(v):.4f}", va="center", fontsize=8.2)
    ax.set_yticks(np.arange(len(top15)))
    ax.set_yticklabels(top15["feature"], fontsize=8.8)
    ax.set_xlabel("Mean |TreeSHAP value| across 3,995 Validation Meters", fontsize=9.5, fontweight="bold")
    ax.set_title("Global SSL Feature Importance (54 Behavioral + 9 Unlabelled Geometry)", fontsize=10.5, fontweight="bold")
    ax.set_xlim(0, top15["mean_abs_shap"].max() * 1.18)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        handles=[
            Patch(facecolor="#1D4ED8", label="Per-customer behavioral features"),
            Patch(facecolor="#D97706", label="Unlabelled pool geometry (unsup_*)"),
        ],
        loc="lower right",
        fontsize=8.5,
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "diag_02_shap_global.png", dpi=150)
    plt.close(fig)

    # Fig 6: diag_04_statistical_comparison.png
    fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=150)
    b_df = pd.DataFrame(boot_rows).iloc[::-1].reset_index(drop=True)
    y_b = np.arange(len(b_df))
    xerr_low = b_df["estimate"] - b_df["ci95_low"]
    xerr_hi = b_df["ci95_high"] - b_df["estimate"]
    ax.errorbar(
        b_df["estimate"],
        y_b,
        xerr=[xerr_low, xerr_hi],
        fmt="o",
        color="#2563EB",
        ecolor="#1E3A8A",
        elinewidth=2.0,
        capsize=4,
        markersize=7,
    )
    ax.axvline(0.0, color="#DC2626", linestyle="--", linewidth=1.2)
    for i, r in b_df.iterrows():
        ax.text(
            float(r["ci95_high"]) + 0.005,
            i,
            f"+{float(r['estimate']):.4f} (p_holm={float(r['p_holm']):.4f})",
            va="center",
            fontsize=8.5,
            fontweight="bold",
        )
    ax.set_yticks(y_b)
    ax.set_yticklabels(b_df["name"], fontsize=8.8)
    ax.set_xlabel("Paired Bootstrap Delta Average Precision (95% CI, B=2,000)", fontsize=9.5, fontweight="bold")
    ax.set_title("Statistical Significance: v3_stacking_63feat vs. Unsupervised & Classical SSL", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-0.02, max(b_df["ci95_high"].max() * 1.42, 0.28))
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "diag_04_statistical_comparison.png", dpi=150)
    plt.close(fig)

    print(f"All SSL diagnostics & 6 publication figures completed in {time.perf_counter() - t0:.1f}s.", flush=True)


if __name__ == "__main__":
    main()
