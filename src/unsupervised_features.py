"""Classical unsupervised representation extractor fitted strictly on unlabelled meters.

Learns density, manifold (PCA), cluster-geometry (MiniBatchKMeans), and local-peer
(k-NN distance) features purely from the 24,988 active `unlabelled` meters (`FLAG` never
seen), converting the 90% unlabelled pool into leakage-free Representation SSL features for
semi-supervised estimators and anomaly consensus scoring.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import MiniBatchKMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import PowerTransformer

from .features_v2 import FEATURE_V2_COLUMNS

UNSUP_FEATURE_COLUMNS: tuple[str, ...] = (
    "unsup_iforest_score",
    "unsup_pca_recon_err",
    "unsup_pca_1",
    "unsup_pca_2",
    "unsup_pca_3",
    "unsup_pca_4",
    "unsup_kmeans_min_dist",
    "unsup_kmeans_dist_ratio",
    "unsup_knn30_dist",
)

ALL_V2_FEATURE_COLUMNS: tuple[str, ...] = FEATURE_V2_COLUMNS + UNSUP_FEATURE_COLUMNS


class UnsupervisedGridFeaturizer(BaseEstimator, TransformerMixin):
    """Fit classical unsupervised geometry on unlabelled smart meters and append 9 features."""

    def __init__(
        self,
        n_pca_components: int = 8,
        n_clusters: int = 8,
        n_neighbors: int = 30,
        iforest_estimators: int = 200,
        random_state: int = 42,
    ) -> None:
        self.n_pca_components = n_pca_components
        self.n_clusters = n_clusters
        self.n_neighbors = n_neighbors
        self.iforest_estimators = iforest_estimators
        self.random_state = random_state

    @staticmethod
    def _to_array(X: pd.DataFrame | np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        return np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)

    @staticmethod
    def _clean_scaled(X_scaled: np.ndarray) -> np.ndarray:
        return np.clip(np.nan_to_num(X_scaled, nan=0.0, posinf=15.0, neginf=-15.0), -15.0, 15.0)

    def fit(self, X: pd.DataFrame | np.ndarray, y=None) -> "UnsupervisedGridFeaturizer":
        del y
        X_arr = self._to_array(X)
        if len(X_arr) == 0:
            raise ValueError("Cannot fit UnsupervisedGridFeaturizer on an empty dataset.")

        self.n_features_in_ = X_arr.shape[1]
        self.scaler_ = PowerTransformer()
        X_scaled = self._clean_scaled(self.scaler_.fit_transform(X_arr))

        max_samples = min(256, len(X_scaled))
        self.iforest_ = IsolationForest(
            n_estimators=self.iforest_estimators,
            max_samples=max_samples,
            random_state=self.random_state,
            n_jobs=1,
        )
        self.iforest_.fit(X_scaled)
        ref_scores = -self.iforest_.decision_function(X_scaled)
        self.iforest_ref_scores_ = np.sort(ref_scores.astype(np.float32))

        n_comp = max(1, min(self.n_pca_components, X_scaled.shape[1], X_scaled.shape[0]))
        self.pca_ = PCA(n_components=n_comp, random_state=self.random_state)
        self.pca_.fit(X_scaled)

        n_clust = max(1, min(self.n_clusters, len(X_scaled)))
        self.kmeans_ = MiniBatchKMeans(
            n_clusters=n_clust,
            random_state=self.random_state,
            n_init=10,
        )
        self.kmeans_.fit(X_scaled)

        k_eff = max(1, min(self.n_neighbors, len(X_scaled)))
        self.nn_ = NearestNeighbors(n_neighbors=k_eff, n_jobs=1)
        self.nn_.fit(X_scaled)
        self._k_eff = k_eff
        return self

    def _scale(self, X_arr: np.ndarray) -> np.ndarray:
        return self._clean_scaled(self.scaler_.transform(X_arr))

    def iforest_score(self, X: pd.DataFrame | np.ndarray) -> np.ndarray:
        """Raw Isolation Forest anomaly score (higher = more anomalous)."""
        X_arr = self._to_array(X)
        if len(X_arr) == 0:
            return np.empty(0, dtype=np.float64)
        X_scaled = self._scale(X_arr)
        return -self.iforest_.decision_function(X_scaled)

    def iforest_percentile(self, X: pd.DataFrame | np.ndarray) -> np.ndarray:
        """Percentile rank in [0, 1] against the unlabelled reference grid distribution."""
        scores = self.iforest_score(X)
        if len(scores) == 0:
            return scores
        ranks = np.searchsorted(self.iforest_ref_scores_, scores.astype(np.float32), side="right")
        return np.clip(ranks / max(len(self.iforest_ref_scores_), 1), 0.0, 1.0)

    def transform_unsup_only(self, X: pd.DataFrame | np.ndarray) -> np.ndarray:
        """Compute only the 9 unsupervised features for X."""
        X_arr = self._to_array(X)
        n_rows = len(X_arr)
        if n_rows == 0:
            return np.empty((0, len(UNSUP_FEATURE_COLUMNS)), dtype=np.float64)

        X_scaled = self._scale(X_arr)

        iforest_scores = -self.iforest_.decision_function(X_scaled)

        z_pca = self.pca_.transform(X_scaled)
        x_rec = self.pca_.inverse_transform(z_pca)
        recon_err = np.linalg.norm(X_scaled - x_rec, axis=1)

        pca_top4 = np.zeros((n_rows, 4), dtype=np.float64)
        cols = min(4, z_pca.shape[1])
        pca_top4[:, :cols] = z_pca[:, :cols]

        km_dists = np.sort(self.kmeans_.transform(X_scaled), axis=1)
        km_min = km_dists[:, 0]
        km_second = km_dists[:, 1] if km_dists.shape[1] > 1 else km_min
        km_ratio = km_min / (km_second + 1e-6)

        nn_dists, _ = self.nn_.kneighbors(X_scaled, n_neighbors=self._k_eff)
        knn_dist = nn_dists.mean(axis=1)

        out = np.column_stack([
            iforest_scores,
            recon_err,
            pca_top4[:, 0],
            pca_top4[:, 1],
            pca_top4[:, 2],
            pca_top4[:, 3],
            km_min,
            km_ratio,
            knn_dist,
        ])
        return np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)

    def transform(self, X: pd.DataFrame | np.ndarray) -> np.ndarray:
        """Append 9 unsupervised features to the 36 base features (shape -> (n, 45))."""
        X_arr = self._to_array(X)
        if len(X_arr) == 0:
            return np.empty((0, X_arr.shape[1] + len(UNSUP_FEATURE_COLUMNS)), dtype=np.float64)
        unsup = self.transform_unsup_only(X_arr)
        return np.hstack([X_arr, unsup])

    def transform_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """DataFrame convenience wrapper preserving index and naming all 45 columns."""
        if len(df) == 0:
            return pd.DataFrame(index=df.index, columns=list(ALL_V2_FEATURE_COLUMNS), dtype="float64")
        base = df[list(FEATURE_V2_COLUMNS)] if all(c in df.columns for c in FEATURE_V2_COLUMNS) else df
        arr = self.transform(base.to_numpy(dtype=np.float64))
        return pd.DataFrame(arr, index=df.index, columns=list(ALL_V2_FEATURE_COLUMNS), dtype="float64")

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        base = list(FEATURE_V2_COLUMNS) if input_features is None else list(input_features)
        return np.asarray(base + list(UNSUP_FEATURE_COLUMNS), dtype=object)
