from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import auc, f1_score, precision_recall_curve, roc_auc_score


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


# Owner: Student B · due Day 3 · used by: every model, so all results are comparable.
def evaluate(
    y_true: np.ndarray | pd.Series,
    y_proba: np.ndarray | pd.Series,
    threshold: float = 0.5,
) -> dict[str, float]:
    """Score one model's theft probabilities against the true labels.

    Input:
        `y_true`:    true labels, 0 = honest, 1 = theft.
        `y_proba`:   the model's probability of theft for the same customers.
        `threshold`: probability above which a customer counts as "theft".
                     Choose it on the validation set, never on the test set.

    Output, a dict with:
        "pr_auc"      area under the precision-recall curve (MAIN metric)
        "f1"          F1 score at `threshold`
        "roc_auc"     area under the ROC curve
        "top100_hits" share of the 100 highest-probability customers who are
                      real thieves, i.e. the audit hit rate if inspectors
                      visited only those 100

    Never report accuracy: a model that calls everyone honest scores 91.5%.
    Only F1 depends on `threshold`; the other three use the probabilities.
    """
    y_true_arr = np.asarray(y_true).astype(int).ravel()
    y_proba_arr = np.asarray(y_proba).astype(float).ravel()

    if len(y_true_arr) != len(y_proba_arr):
        raise ValueError(
            f"Shape mismatch: y_true has {len(y_true_arr)} elements, "
            f"but y_proba has {len(y_proba_arr)} elements."
        )

    # If only one class is present in the evaluated sample, AUC metrics are undefined
    if len(np.unique(y_true_arr)) < 2:
        pr_auc = float("nan")
        roc_auc = float("nan")
    else:
        # 1. PR-AUC (Precision-Recall curve) - Primary metric for imbalanced fraud
        precision, recall, _ = precision_recall_curve(y_true_arr, y_proba_arr)
        pr_auc = float(auc(recall, precision))

        # 2. ROC-AUC
        roc_auc = float(roc_auc_score(y_true_arr, y_proba_arr))

    # 3. F1 score at the specified decision threshold
    y_pred = (y_proba_arr >= threshold).astype(int)
    f1 = float(f1_score(y_true_arr, y_pred, zero_division=0))

    # 4. Top-100 audit hit rate
    # Take the 100 customers with highest predicted theft probabilities
    k_top = min(100, len(y_proba_arr))
    if k_top > 0:
        top_indices = np.argsort(y_proba_arr)[::-1][:k_top]
        top100_hits = float(np.mean(y_true_arr[top_indices]))
    else:
        top100_hits = 0.0

    return {
        "pr_auc": round(pr_auc, 4),
        "f1": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "top100_hits": round(top100_hits, 4),
    }
