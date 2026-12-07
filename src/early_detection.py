"""Early-detection horizon benchmark (6m, 12m, 24m, 34m) on labelled -> val."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import average_precision_score, roc_auc_score

from src.evaluation import evaluate
from src.features_v3 import FEATURE_V3_COLUMNS, build_features_v3
from src.train_v2 import optimal_f1_threshold

ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
HORIZONS_CSV = ROOT / "report" / "results" / "v3_early_detection_horizons.csv"


def run_early_detection_benchmark(
    horizons_days: tuple[int, ...] = (180, 365, 730, 1035),
) -> pd.DataFrame:
    """Train and evaluate LightGBM & CatBoost across increasing chronological history windows.

    Strictly uses active `labelled` (2,716) -> `val` (3,995) rows; never touches `test`.
    """
    t_start = time.perf_counter()
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    active = split_df["active"].astype(bool)
    lab_ids = set(split_df.index[split_df["split"].eq("labelled") & active].astype(str))
    val_ids = set(split_df.index[split_df["split"].eq("val") & active].astype(str))
    keep_ids = lab_ids | val_ids

    raw_df = pd.read_csv(RAW_DATA_PATH)
    raw_df = raw_df[raw_df["CONS_NO"].astype(str).isin(keep_ids)].copy()

    labels = raw_df.set_index("CONS_NO")["FLAG"].astype(int)
    day_cols = raw_df.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    dates = pd.to_datetime(day_cols, format="%Y/%m/%d")
    order = np.argsort(dates.to_numpy())
    sorted_day_cols = [day_cols[int(i)] for i in order]

    is_lab = raw_df["CONS_NO"].astype(str).isin(lab_ids).to_numpy()
    is_val = raw_df["CONS_NO"].astype(str).isin(val_ids).to_numpy()
    y_lab = labels.loc[raw_df.loc[is_lab, "CONS_NO"]].to_numpy(dtype=int)
    y_val = labels.loc[raw_df.loc[is_val, "CONS_NO"]].to_numpy(dtype=int)

    rows: list[dict[str, object]] = []
    for h_days in horizons_days:
        h_eff = min(int(h_days), len(sorted_day_cols))
        sub_cols = ["CONS_NO"] + sorted_day_cols[:h_eff]
        sub_df = raw_df[sub_cols].copy()

        feats = build_features_v3(sub_df)
        X_lab = feats.loc[raw_df.loc[is_lab, "CONS_NO"], list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
        X_val = feats.loc[raw_df.loc[is_val, "CONS_NO"], list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)

        lgbm = CalibratedClassifierCV(
            LGBMClassifier(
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
            ),
            method="sigmoid",
            cv=3,
        )
        cb = CatBoostClassifier(
            iterations=450,
            learning_rate=0.03,
            depth=4,
            l2_leaf_reg=6.0,
            subsample=0.8,
            random_seed=42,
            verbose=0,
            thread_count=-1,
        )

        for m_name, model in [("LightGBM (v3)", lgbm), ("CatBoost (v3)", cb)]:
            model.fit(X_lab, y_lab)
            p_val = model.predict_proba(X_val)[:, 1]
            ap = float(average_precision_score(y_val, p_val))
            thr = optimal_f1_threshold(y_val, p_val)
            ev = evaluate(y_val, p_val, threshold=thr)
            roc = float(roc_auc_score(y_val, p_val))
            rows.append({
                "horizon_days": h_eff,
                "horizon_months": round(h_eff / 30.4375, 1),
                "model": m_name,
                "val_ap": round(ap, 4),
                "val_pr_auc_trap": ev["pr_auc"],
                "val_top100_hits": ev["top100_hits"],
                "val_roc_auc": round(roc, 4),
                "val_f1_opt": ev["f1"],
            })
            print(
                f"[Horizon {h_eff:4d}d | {m_name:14s}] Val AP={ap:.4f} Top100={ev['top100_hits']:.3f} ROC={roc:.4f}",
                flush=True,
            )

    res_df = pd.DataFrame(rows)
    HORIZONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    res_df.to_csv(HORIZONS_CSV, index=False)
    print(f"Saved early-detection horizons to {HORIZONS_CSV} in {time.perf_counter() - t_start:.1f}s.", flush=True)
    return res_df


if __name__ == "__main__":
    run_early_detection_benchmark()
