"""54-feature vs 63-feature stacking ablation (CV + validation only).

Same folds (StratifiedKFold, 5 splits, shuffle, seed 42), same base-estimator
seeds (42), same meta-learner and same stacking factory as train_v3.py.
The sealed test split is never loaded.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation import evaluate, expected_calibration_error, optimal_f1_threshold  # noqa: E402
from src.features_v3 import FEATURE_V3_COLUMNS  # noqa: E402
from src.train_v3 import _make_stacking_63  # noqa: E402
from src.unsupervised_features import UnsupervisedGridFeaturizer  # noqa: E402

FEATURES_PATH = ROOT / "data" / "processed" / "features_v3.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
RAW_PATH = ROOT / "data" / "raw" / "data.csv"
OUT_CSV = ROOT / "report" / "results" / "ablation_54_vs_63.csv"
OUT_OOF = ROOT / "report" / "results" / "ablation_54_vs_63_oof.csv"


def main() -> None:
    t_start = time.perf_counter()
    feats = pd.read_csv(FEATURES_PATH, index_col="CONS_NO")
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    labels = pd.read_csv(RAW_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]

    feats = feats.reindex(split_df.index)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)
    lab_mask = active & split_df["split"].eq("labelled")
    unlab_mask = active & split_df["split"].eq("unlabelled")
    val_mask = active & split_df["split"].eq("val")

    X_lab_54 = feats.loc[lab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_unlab_54 = feats.loc[unlab_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_val_54 = feats.loc[val_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    y_lab = labels.loc[lab_mask].to_numpy(dtype=int)
    y_val = labels.loc[val_mask].to_numpy(dtype=int)

    featurizer = UnsupervisedGridFeaturizer()
    featurizer.fit(X_unlab_54)
    X_lab_63 = featurizer.transform(X_lab_54)
    X_val_63 = featurizer.transform(X_val_54)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    folds = list(skf.split(X_lab_63, y_lab))

    rows = []
    oof_store = {"CONS_NO": feats.index[lab_mask].to_numpy(), "y": y_lab}

    for n_cols in (54, 63):
        t0 = time.perf_counter()
        X_lab = X_lab_63[:, :n_cols]
        X_val = X_val_63[:, :n_cols]
        oof = np.zeros(len(y_lab), dtype=float)
        fold_aps = []

        for fold_i, (tr_idx, va_idx) in enumerate(folds, start=1):
            est = _make_stacking_63()
            est.fit(X_lab[tr_idx], y_lab[tr_idx])
            p_fold = est.predict_proba(X_lab[va_idx])[:, 1]
            oof[va_idx] = p_fold
            fold_ap = float(average_precision_score(y_lab[va_idx], p_fold))
            fold_aps.append(fold_ap)
            print(f"[{n_cols}D] fold {fold_i}/5 AP={fold_ap:.4f}", flush=True)

        est_full = _make_stacking_63()
        est_full.fit(X_lab, y_lab)
        p_val = est_full.predict_proba(X_val)[:, 1]

        cv_ap_oof = float(average_precision_score(y_lab, oof))
        cv_ap_mean = float(np.mean(fold_aps))
        cv_ap_std = float(np.std(fold_aps, ddof=1))
        cv_roc = float(roc_auc_score(y_lab, oof))
        val_ap = float(average_precision_score(y_val, p_val))
        val_thr = float(optimal_f1_threshold(y_val, p_val))
        val_eval = evaluate(y_val, p_val, threshold=val_thr)
        val_brier = float(brier_score_loss(y_val, p_val))
        val_ece = float(expected_calibration_error(y_val, p_val))
        elapsed = time.perf_counter() - t0

        rows.append(
            {
                "variant": f"stacking_{n_cols}feat",
                "n_features": n_cols,
                "cv_folds": 5,
                "cv_seed": 42,
                "base_seed": 42,
                "cv_ap_oof": round(cv_ap_oof, 4),
                "cv_ap_mean": round(cv_ap_mean, 4),
                "cv_ap_std": round(cv_ap_std, 4),
                "cv_roc_auc": round(cv_roc, 4),
                "val_ap": round(val_ap, 4),
                "val_pr_auc": val_eval["pr_auc"],
                "val_roc_auc": val_eval["roc_auc"],
                "val_top100_hits": val_eval["top100_hits"],
                "val_f1_opt": val_eval["f1"],
                "val_brier": round(val_brier, 4),
                "val_ece": round(val_ece, 4),
                "elapsed_s": round(elapsed, 2),
            }
        )
        oof_store[f"oof_{n_cols}"] = oof
        print(
            f"[{n_cols}D] CV OOF AP={cv_ap_oof:.4f} ({cv_ap_mean:.4f}+/-{cv_ap_std:.4f}) | "
            f"Val AP={val_ap:.4f} Top100={val_eval['top100_hits']:.2f} | {elapsed:.1f}s",
            flush=True,
        )

    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)
    pd.DataFrame(oof_store).to_csv(OUT_OOF, index=False)
    print("\n" + out.to_string(index=False))
    print(f"\nSaved {OUT_CSV} and {OUT_OOF} in {time.perf_counter() - t_start:.1f}s.")


if __name__ == "__main__":
    main()
