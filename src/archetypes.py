"""Unsupervised theft archetype clustering (pure scikit-learn K-Means)."""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.preprocessing import PowerTransformer

from src.features_v3 import FEATURE_V3_COLUMNS

ARCHETYPE_DESCRIPTIONS: dict[str, str] = {
    "Sustained Line Bypass": (
        "Prolonged consumption collapse with low post-drop recovery, indicating a continuous meter bypass."
    ),
    "Meter Unplugging & Reporting Gaps": (
        "High missingness, long reporting blackouts, and repeated near-zero streaks consistent with meter disconnection."
    ),
    "Seasonal / Summer AC Tampering": (
        "Sharp summer-vs-winter distortion or year-over-year cooling-season drop suggesting seasonal load diversion."
    ),
    "Erratic / Intermittent Toggling": (
        "Frequent short drop episodes, high day-to-day volatility, and spiky bursts pointing to intermittent tampering."
    ),
}

ARCHETYPE_NAMES: tuple[str, ...] = tuple(ARCHETYPE_DESCRIPTIONS.keys())


class TheftArchetypeClassifier:
    """K-Means (k=4) classifier assigning suspicious meters to operational theft patterns."""

    def __init__(self, n_clusters: int = 4, random_state: int = 42) -> None:
        self.n_clusters = n_clusters
        self.random_state = random_state

    def fit(self, X_suspicious: np.ndarray, feature_names: tuple[str, ...] = FEATURE_V3_COLUMNS) -> "TheftArchetypeClassifier":
        X_arr = np.nan_to_num(np.asarray(X_suspicious, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
        self.n_features_in_ = min(X_arr.shape[1], len(feature_names))
        self.feature_names_ = list(feature_names[: self.n_features_in_])
        X_sub = X_arr[:, : self.n_features_in_]

        self.scaler_ = PowerTransformer()
        X_scaled = np.clip(np.nan_to_num(self.scaler_.fit_transform(X_sub), nan=0.0, posinf=10.0, neginf=-10.0), -10.0, 10.0)

        k_eff = min(self.n_clusters, len(X_scaled))
        self.kmeans_ = KMeans(n_clusters=k_eff, random_state=self.random_state, n_init=20)
        self.kmeans_.fit(X_scaled)
        self.cluster_to_name_ = self._assign_semantic_names(self.kmeans_.cluster_centers_, X_scaled)
        return self

    def _assign_semantic_names(self, centers: np.ndarray, X_scaled: np.ndarray) -> dict[int, str]:
        """Map K-Means centroids 1-to-1 to semantic archetypes via feature z-scores."""
        col_idx = {name: i for i, name in enumerate(self.feature_names_)}
        std_vec = np.maximum(X_scaled.std(axis=0), 1e-6)
        mean_vec = X_scaled.mean(axis=0)
        z_centers = (centers - mean_vec) / std_vec

        def _z(cid: int, feat: str, sign: float = 1.0) -> float:
            idx = col_idx.get(feat)
            return float(sign * z_centers[cid, idx]) if idx is not None else 0.0

        k_eff = centers.shape[0]
        affinity = np.zeros((k_eff, len(ARCHETYPE_NAMES)), dtype=np.float64)
        for cid in range(k_eff):
            # 0: Sustained Line Bypass
            affinity[cid, 0] = (
                _z(cid, "drop_longest_low_run", 1.0)
                + _z(cid, "tmp_max_drop_cusum", 1.0)
                + _z(cid, "v3_below_half_ratio", 1.0)
                + _z(cid, "drop_recovery_index", -1.0)
                + _z(cid, "tmp_post_drop_ratio", -1.0)
            )
            # 1: Meter Unplugging & Reporting Gaps
            affinity[cid, 1] = (
                _z(cid, "raw_missing_ratio", 1.5)
                + _z(cid, "raw_longest_gap", 1.5)
                + _z(cid, "raw_zero_ratio", 1.0)
                + _z(cid, "v3_zero_run_max", 1.0)
            )
            # 2: Seasonal / Summer AC Tampering
            affinity[cid, 2] = (
                abs(_z(cid, "drop_summer_winter_ratio", 1.0))
                + _z(cid, "tmp_yoy_max_drop", -1.0)
                + _z(cid, "v3_q3_share", -0.8)
                + _z(cid, "v3_worst_month_drop", -0.8)
            )
            # 3: Erratic / Intermittent Toggling
            affinity[cid, 3] = (
                _z(cid, "v3_n_drop_episodes", 1.2)
                + _z(cid, "lvl_cv", 1.0)
                + _z(cid, "v3_day_diff_abs_mean_norm", 1.0)
                + _z(cid, "lvl_vol_7d", 1.0)
                + _z(cid, "raw_spike_ratio", 0.8)
            )

        row_ind, col_ind = linear_sum_assignment(-affinity)
        return {int(r): ARCHETYPE_NAMES[int(c)] for r, c in zip(row_ind, col_ind)}

    def predict_one(self, x_row: np.ndarray) -> dict[str, object]:
        """Assign one meter feature vector to its closest theft archetype."""
        arr = np.asarray(x_row, dtype=np.float64).ravel()[: self.n_features_in_].reshape(1, -1)
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        x_scaled = np.clip(np.nan_to_num(self.scaler_.transform(arr), nan=0.0, posinf=10.0, neginf=-10.0), -10.0, 10.0)

        dists = self.kmeans_.transform(x_scaled)[0]
        best_id = int(np.argmin(dists))
        name = self.cluster_to_name_.get(best_id, ARCHETYPE_NAMES[best_id % len(ARCHETYPE_NAMES)])

        logits = -dists / max(float(np.sqrt(self.n_features_in_)), 1.0)
        logits -= float(logits.max())
        probs = np.exp(logits)
        probs /= float(probs.sum())

        dist_map = {
            self.cluster_to_name_.get(i, f"Cluster {i}"): round(float(d), 3)
            for i, d in enumerate(dists)
        }
        return {
            "archetype_id": best_id,
            "archetype_name": name,
            "description": ARCHETYPE_DESCRIPTIONS.get(name, ""),
            "confidence": round(float(probs[best_id]), 4),
            "cluster_distances": dist_map,
        }
