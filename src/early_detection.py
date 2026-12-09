"""Early-detection horizon benchmark (6m, 12m, 24m, 34m) for SSL & Unsupervised models."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import average_precision_score, roc_auc_score

from src.evaluation import evaluate, optimal_f1_threshold
from src.features_v3 import FEATURE_V3_COLUMNS, build_features_v3
from src.ssl_models import UnsupervisedAnomalyClassifier, make_catboost, make_lgbm
from src.unsupervised_features import UnsupervisedGridFeaturizer

ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
HORIZONS_CSV = ROOT / "report" / "results" / "v3_early_detection_horizons.csv"


def run_early_detection_benchmark(
    horizons_days: tuple[int, ...] = (180, 365, 730, 1035),
) -> pd.DataFrame:
    """Train and evaluate SSL LightGBM (63D), SSL CatBoost (63D), and Unsupervised IForest across history windows.

    Strictly uses active `labelled` (2,716) + `unlabelled` (24,988) -> `val` (3,995); never touches `test`.
    """
    t_start = time.perf_counter()
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    split_df.index = split_df.index.astype(str)
    active = split_df["active"].astype(bool)
    lab_ids = set(split_df.index[split_df["split"].eq("labelled") & active])
    unlab_ids = set(split_df.index[split_df["split"].eq("unlabelled") & active])
    val_ids = set(split_df.index[split_df["split"].eq("val") & active])
    keep_ids = lab_ids | unlab_ids | val_ids

    raw_df = pd.read_csv(RAW_DATA_PATH)
    raw_df["CONS_NO"] = raw_df["CONS_NO"].astype(str)
    raw_df = raw_df[raw_df["CONS_NO"].isin(keep_ids)].copy()

    labels = raw_df.set_index("CONS_NO")["FLAG"].astype(int)
    day_cols = raw_df.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    dates = pd.to_datetime(day_cols, format="%Y/%m/%d")
    order = np.argsort(dates.to_numpy())
    sorted_day_cols = [day_cols[int(i)] for i in order]

    lab_order = raw_df.loc[raw_df["CONS_NO"].isin(lab_ids), "CONS_NO"].tolist()
    unlab_order = raw_df.loc[raw_df["CONS_NO"].isin(unlab_ids), "CONS_NO"].tolist()
    val_order = raw_df.loc[raw_df["CONS_NO"].isin(val_ids), "CONS_NO"].tolist()

    y_lab = labels.loc[lab_order].to_numpy(dtype=int)
    y_val = labels.loc[val_order].to_numpy(dtype=int)

    rows: list[dict[str, object]] = []
    for h_days in horizons_days:
        h_eff = min(int(h_days), len(sorted_day_cols))
        sub_cols = ["CONS_NO"] + sorted_day_cols[:h_eff]
        sub_df = raw_df[sub_cols].copy()

        feats = build_features_v3(sub_df)
        X_unlab_54 = feats.loc[unlab_order, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
        X_lab_54 = feats.loc[lab_order, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
        X_val_54 = feats.loc[val_order, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)

        unsup = UnsupervisedGridFeaturizer()
        unsup.fit(X_unlab_54)
        X_lab_63 = unsup.transform(X_lab_54)
        X_val_63 = unsup.transform(X_val_54)

        lgbm = CalibratedClassifierCV(make_lgbm(seed=42), method="sigmoid", cv=3)
        cb = make_catboost(seed=42, iterations=450)
        iforest = UnsupervisedAnomalyClassifier(method="iforest", n_estimators=200, random_state=42)

        lgbm.fit(X_lab_63, y_lab)
        cb.fit(X_lab_63, y_lab)
        iforest.fit(X_unlab_54, None, X_unlab=X_unlab_54)

        specs = [
            ("SSL LightGBM (63D)", lgbm.predict_proba(X_val_63)[:, 1]),
            ("SSL CatBoost (63D)", cb.predict_proba(X_val_63)[:, 1]),
            ("Unsup. Isolation Forest (0-label)", iforest.predict_proba(X_val_54)[:, 1]),
        ]
        for m_name, p_val in specs:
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
                f"[Horizon {h_eff:4d}d | {m_name:33s}] Val AP={ap:.4f} Top100={ev['top100_hits']:.3f} ROC={roc:.4f}",
                flush=True,
            )

    res_df = pd.DataFrame(rows)
    HORIZONS_CSV.parent.mkdir(parents=True, exist_ok=True)
    res_df.to_csv(HORIZONS_CSV, index=False)
    print(f"Saved SSL early-detection horizons to {HORIZONS_CSV} in {time.perf_counter() - t_start:.1f}s.", flush=True)
    return res_df


if __name__ == "__main__":
    run_early_detection_benchmark()
