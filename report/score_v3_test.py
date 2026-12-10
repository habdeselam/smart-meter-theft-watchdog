"""Score the sealed test split ONCE with the frozen v3 bundle.

This script is reporting-only:
  * no model fitting, no threshold tuning, no candidate selection;
  * the High/Watchlist cutoffs are read from the saved bundle;
  * every aggregate is compared with report/results/v3_final_test_results.csv
    before any per-customer scores are saved.

The saved bundle contains a pandas StringArray whose pickle state is not
readable by pandas 2.3.x. The compatibility shim below only affects that
unused UI summary object; it does not alter the model, features or scores.
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import joblib
import joblib.numpy_pickle as npk
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation import evaluate, expected_calibration_error  # noqa: E402
from src.features_v3 import FEATURE_V3_COLUMNS  # noqa: E402

BUNDLE_PATH = ROOT / "models" / "model_v3_bundle.joblib"
FEATURES_PATH = ROOT / "data" / "processed" / "features_v3.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
RAW_PATH = ROOT / "data" / "raw" / "data.csv"
SAVED_METRICS_PATH = ROOT / "report" / "results" / "v3_final_test_results.csv"
OUT_PRED_PATH = ROOT / "report" / "results" / "v3_test_predictions.csv"
OUT_DIAG_PATH = ROOT / "report" / "results" / "v3_test_diagnostics.json"


def _install_pandas_pickle_compat() -> None:
    """Allow joblib to read the bundle's unused pandas StringArray summary."""
    if getattr(npk.NumpyUnpickler, "_v3_compat", False):
        return

    def safe_load_build(self):  # noqa: ANN001
        state = self.stack.pop()
        inst = self.stack[-1]
        setstate = getattr(inst, "__setstate__", None)
        if setstate is not None:
            try:
                setstate(state)
            except NotImplementedError:
                if isinstance(state, tuple) and len(state) == 2:
                    _dtype, values = state
                    self.stack[-1] = np.asarray(values, dtype=object)
                else:
                    raise
        elif isinstance(state, dict):
            for key, value in state.items():
                setattr(inst, key, value)
        else:
            for key, value in state:
                setattr(inst, key, value)

        if isinstance(self.stack[-1], (npk.NDArrayWrapper, npk.NumpyArrayWrapper)):
            array_wrapper = self.stack.pop()
            if isinstance(array_wrapper, npk.NDArrayWrapper):
                self.compat_mode = True
                payload = array_wrapper.read(self)
            else:
                payload = array_wrapper.read(self, self.ensure_native_byte_order)
            self.stack.append(payload)

    npk.NumpyUnpickler.dispatch = dict(npk.NumpyUnpickler.dispatch)
    npk.NumpyUnpickler.dispatch[pickle.BUILD[0]] = safe_load_build
    npk.NumpyUnpickler._v3_compat = True


def _rounded(value: float, digits: int) -> float:
    return float(round(float(value), digits))


def main() -> int:
    _install_pandas_pickle_compat()
    bundle = joblib.load(BUNDLE_PATH)

    feats = pd.read_csv(FEATURES_PATH, index_col="CONS_NO")
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    labels = pd.read_csv(RAW_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]

    feats = feats.reindex(split_df.index)
    labels = labels.reindex(split_df.index).astype(int)
    active = split_df["active"].astype(bool)
    test_mask = active & split_df["split"].eq("test")

    test_ids = feats.index[test_mask]
    X_test_54 = feats.loc[test_mask, list(FEATURE_V3_COLUMNS)].to_numpy(dtype=np.float64)
    X_test_63 = bundle["unsup_featurizer"].transform(X_test_54)
    y_test = labels.loc[test_mask].to_numpy(dtype=int)

    n_model_features = int(bundle["n_model_features"])
    proba = bundle["model"].predict_proba(X_test_63[:, :n_model_features])[:, 1]

    high_thr = float(bundle["risk_cutoffs"]["High"])
    watch_thr = float(bundle["risk_cutoffs"]["Watchlist"])

    test_eval = evaluate(y_test, proba, threshold=watch_thr)
    ap = float(average_precision_score(y_test, proba))
    brier = float(brier_score_loss(y_test, proba))
    ece = float(expected_calibration_error(y_test, proba))

    test_df_54 = feats.loc[test_mask, list(FEATURE_V3_COLUMNS)]
    vac_mask = (
        (y_test == 0)
        & (test_df_54["drop_longest_low_run"].to_numpy() >= 14.0)
        & (test_df_54["drop_recovery_index"].to_numpy() >= 0.75)
        & (test_df_54["drop_recovery_index"].to_numpy() <= 1.25)
    )
    vac_fa_high = float((proba[vac_mask] >= high_thr).mean() * 100.0)

    computed = {
        "ap": _rounded(ap, 4),
        "pr_auc": _rounded(test_eval["pr_auc"], 4),
        "f1": _rounded(test_eval["f1"], 4),
        "roc_auc": _rounded(test_eval["roc_auc"], 4),
        "top100_hits": _rounded(test_eval["top100_hits"], 4),
        "brier": _rounded(brier, 4),
        "ece": _rounded(ece, 4),
        "vac_fa_high_pct": _rounded(vac_fa_high, 2),
    }

    saved = pd.read_csv(SAVED_METRICS_PATH)
    saved_test = saved[saved["split"].eq("test")].iloc[0].to_dict()
    keys = list(computed)
    mismatches = {
        key: {"computed": computed[key], "saved": float(saved_test[key])}
        for key in keys
        if abs(float(computed[key]) - float(saved_test[key])) > 5e-5
    }

    print("Computed test metrics:")
    for key in keys:
        print(f"  {key:18s} computed={computed[key]:.4f}  saved={float(saved_test[key]):.4f}")
    print(f"  n_test={len(y_test)}  thieves={int(y_test.sum())}  base_rate={y_test.mean():.4f}")
    print(f"  High cutoff={high_thr:.4f}  Watchlist cutoff={watch_thr:.4f}")

    if mismatches:
        print("\nSTOP: computed metrics do not match the saved test CSV.")
        print(json.dumps(mismatches, indent=2))
        return 3

    # High-tier confusion matrix (reporting only; frozen cutoff).
    pred_high = proba >= high_thr
    tn, fp, fn, tp = confusion_matrix(y_test, pred_high, labels=[0, 1]).ravel()
    precision_high = tp / (tp + fp) if (tp + fp) else 0.0
    recall_high = tp / (tp + fn) if (tp + fn) else 0.0
    fpr_high = fp / (fp + tn) if (fp + tn) else 0.0
    fnr_high = fn / (fn + tp) if (fn + tp) else 0.0

    # Per-class conformal coverage on test, using the frozen val-calibrated sets.
    conformal = bundle["conformal_calibrator"]
    alpha = float(conformal.default_alpha)
    p_honest, p_theft = conformal._p_values_arr(proba)
    inc_honest = p_honest > alpha
    inc_theft = p_theft > alpha
    honest_mask = y_test == 0
    theft_mask = y_test == 1
    conformal_test = {
        "alpha": alpha,
        "target_coverage": 1.0 - alpha,
        "honest_coverage": float(inc_honest[honest_mask].mean()),
        "theft_coverage": float(inc_theft[theft_mask].mean()),
        "overall_coverage": float(np.where(y_test == 0, inc_honest, inc_theft).mean()),
        "certain_honest_pct": float((inc_honest & ~inc_theft).mean() * 100.0),
        "certain_theft_pct": float((~inc_honest & inc_theft).mean() * 100.0),
        "uncertain_pct": float((inc_honest & inc_theft).mean() * 100.0),
        "empty_pct": float((~inc_honest & ~inc_theft).mean() * 100.0),
        "n_honest": int(honest_mask.sum()),
        "n_theft": int(theft_mask.sum()),
    }

    pred_df = pd.DataFrame(
        {
            "CONS_NO": test_ids,
            "y": y_test,
            "proba": proba,
            "vacation_like_honest": vac_mask.astype(int),
            "split": "test",
        }
    )
    pred_df.to_csv(OUT_PRED_PATH, index=False)

    diagnostics = {
        "source": "Frozen models/model_v3_bundle.joblib scored once on active test split; no tuning.",
        "n_test": int(len(y_test)),
        "n_thieves": int(y_test.sum()),
        "base_rate": float(y_test.mean()),
        "watch_threshold": watch_thr,
        "high_threshold": high_thr,
        "metrics": computed,
        "saved_metrics_match": True,
        "confusion_high": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
            "precision": float(precision_high),
            "recall": float(recall_high),
            "false_positive_rate": float(fpr_high),
            "false_negative_rate": float(fnr_high),
        },
        "conformal_test": conformal_test,
        "conformal_val_saved": bundle.get("conformal_calibrator").val_coverage_summary_,
    }
    OUT_DIAG_PATH.write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")

    print(f"\nSaved {OUT_PRED_PATH} ({len(pred_df)} rows).")
    print(f"Saved {OUT_DIAG_PATH}.")
    print("High-tier confusion:", diagnostics["confusion_high"])
    print("Conformal test coverage:", json.dumps(conformal_test, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
