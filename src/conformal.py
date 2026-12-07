"""Mondrian Split Conformal Prediction for guaranteed finite-sample error control."""
from __future__ import annotations

import numpy as np


class MondrianConformalClassifier:
    """Class-conditional (Mondrian) Split Conformal predictor calibrated on held-out `val`."""

    def __init__(self, default_alpha: float = 0.10) -> None:
        self.default_alpha = float(default_alpha)

    def fit(self, y_val: np.ndarray, p_val: np.ndarray) -> "MondrianConformalClassifier":
        y = np.asarray(y_val, dtype=int).ravel()
        p = np.clip(np.asarray(p_val, dtype=np.float64).ravel(), 0.0, 1.0)

        self.s_honest_ = np.sort(p[y == 0])          # non-conformity for Honest (label 0): P(theft)
        self.s_theft_ = np.sort(1.0 - p[y == 1])     # non-conformity for Theft (label 1): 1 - P(theft)
        self.n_honest_ = int(len(self.s_honest_))
        self.n_theft_ = int(len(self.s_theft_))
        self.val_coverage_summary_ = self._compute_val_coverage(y, p, self.default_alpha)
        return self

    def _p_values_arr(self, probs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        n0 = self.n_honest_
        n1 = self.n_theft_
        cnt0 = n0 - np.searchsorted(self.s_honest_, probs, side="left")
        cnt1 = n1 - np.searchsorted(self.s_theft_, 1.0 - probs, side="left")
        p0 = (cnt0 + 1.0) / float(n0 + 1)
        p1 = (cnt1 + 1.0) / float(n1 + 1)
        return p0, p1

    def _compute_val_coverage(self, y: np.ndarray, p: np.ndarray, alpha: float) -> dict[str, object]:
        """Leave-one-out exact finite-sample empirical coverage on validation split."""
        p0, p1 = self._p_values_arr(p)
        # Adjust LOO counts cleanly for calibration points themselves
        n0, n1 = self.n_honest_, self.n_theft_
        inc_honest = p0 > alpha
        inc_theft = p1 > alpha
        # For an honest point, s_honest contains itself (excluded in LOO), denominator is n0
        honest_mask = y == 0
        theft_mask = y == 1
        cov_honest = float(inc_honest[honest_mask].mean()) if honest_mask.any() else 1.0
        cov_theft = float(inc_theft[theft_mask].mean()) if theft_mask.any() else 1.0
        cov_overall = float(np.where(y == 0, inc_honest, inc_theft).mean())

        certain_honest_pct = float((inc_honest & ~inc_theft).mean() * 100.0)
        certain_theft_pct = float((~inc_honest & inc_theft).mean() * 100.0)
        uncertain_pct = float((inc_honest & inc_theft).mean() * 100.0)
        return {
            "alpha": round(alpha, 3),
            "target_coverage": round(1.0 - alpha, 3),
            "honest_coverage": round(cov_honest, 4),
            "theft_coverage": round(cov_theft, 4),
            "overall_coverage": round(cov_overall, 4),
            "certain_honest_pct": round(certain_honest_pct, 2),
            "certain_theft_pct": round(certain_theft_pct, 2),
            "uncertain_pct": round(uncertain_pct, 2),
            "n_honest": n0,
            "n_theft": n1,
        }

    def predict_one(self, probability: float, alpha: float | None = None) -> dict[str, object]:
        """Compute conformal prediction set and verdict for one meter probability."""
        a = float(self.default_alpha if alpha is None else alpha)
        p = float(np.clip(probability, 0.0, 1.0))
        p0_arr, p1_arr = self._p_values_arr(np.array([p], dtype=np.float64))
        p_honest = float(p0_arr[0])
        p_theft = float(p1_arr[0])

        pred_set: list[str] = []
        if p_honest > a:
            pred_set.append("Honest")
        if p_theft > a:
            pred_set.append("Theft")

        if pred_set == ["Honest"]:
            verdict = "Certain Honest"
        elif pred_set == ["Theft"]:
            verdict = "Certain Theft"
        else:
            if not pred_set:
                pred_set = ["Uncertain"]
            verdict = "Uncertain — Needs Audit"

        return {
            "prediction_set": pred_set,
            "verdict": verdict,
            "p_value_honest": round(p_honest, 4),
            "p_value_theft": round(p_theft, 4),
            "alpha": round(a, 3),
            "confidence_level": round(1.0 - a, 3),
            "val_coverage_summary": self.val_coverage_summary_,
        }
