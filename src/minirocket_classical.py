"""Deterministic classical MiniROCKET-style convolutional transform for smart-meter series.

Implements zero-backprop, zero-deep-learning random convolutional kernel evaluation:
  - 84 fixed balanced length-9 kernels (`C(9, 3)` sets of 3 weights = +2, 6 weights = -1)
  - 6 exponential dilations [1, 2, 4, 8, 16, 32] covering 9-day to ~9-month patterns
  - Exact zero-multiply additive identity: `3 * (z[t+i1] + z[t+i2] + z[t+i3]) - sum_9(z[t..])`
  - 2 quantile biases per (dilation, kernel) learned strictly on active training meters
  - Output: 84 * 6 * 2 = 1,008 Proportion-of-Positive-Values (PPV) features (`float32`)

Accelerated via Numba `@njit(parallel=True)` (~0.4s per 1,000 meters, <1ms per single meter)
with a pure-NumPy additive fallback and full joblib pickle compatibility.
"""
from __future__ import annotations

import itertools

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

try:
    from numba import njit, prange
    _HAS_NUMBA = True
except ImportError:
    _HAS_NUMBA = False


def _build_balanced_combo_indices() -> np.ndarray:
    """Return exact `(84, 3)` int32 indices where kernel weight is `+2` (other 6 are `-1`)."""
    return np.asarray(list(itertools.combinations(range(9), 3)), dtype=np.int32)


if _HAS_NUMBA:

    @njit(parallel=True, fastmath=True)
    def _minirocket_ppv_numba(
        z: np.ndarray,
        dilations: np.ndarray,
        combos: np.ndarray,
        biases: np.ndarray,
    ) -> np.ndarray:
        n_rows, n_days = z.shape
        n_dil = dilations.shape[0]
        n_kern = combos.shape[0]
        out = np.empty((n_rows, n_dil * n_kern * 2), dtype=np.float32)

        for row in prange(n_rows):
            zr = z[row]
            for d_idx in range(n_dil):
                d = dilations[d_idx]
                span = 1 + 8 * d
                t_out = n_days - span + 1
                inv_t = np.float32(1.0 / t_out)

                s9 = np.empty(t_out, dtype=np.float32)
                for t in range(t_out):
                    acc = np.float32(0.0)
                    for k in range(9):
                        acc += zr[t + k * d]
                    s9[t] = acc

                base_col = d_idx * n_kern * 2
                for ki in range(n_kern):
                    i1 = combos[ki, 0] * d
                    i2 = combos[ki, 1] * d
                    i3 = combos[ki, 2] * d
                    b0 = biases[d_idx, ki, 0]
                    b1 = biases[d_idx, ki, 1]
                    c0 = 0
                    c1 = 0
                    for t in range(t_out):
                        val = np.float32(3.0) * (zr[t + i1] + zr[t + i2] + zr[t + i3]) - s9[t]
                        if val > b0:
                            c0 += 1
                        if val > b1:
                            c1 += 1
                    out[row, base_col + 2 * ki] = c0 * inv_t
                    out[row, base_col + 2 * ki + 1] = c1 * inv_t
        return out

    @njit(parallel=True, fastmath=True)
    def _minirocket_conv_block_numba(
        z: np.ndarray,
        dilation: int,
        combos_slice: np.ndarray,
    ) -> np.ndarray:
        """Compute raw activation `(n_rows * t_out, k_slice)` for bias quantile calibration."""
        n_rows, n_days = z.shape
        k_slice = combos_slice.shape[0]
        span = 1 + 8 * dilation
        t_out = n_days - span + 1
        conv = np.empty((n_rows * t_out, k_slice), dtype=np.float32)

        for row in prange(n_rows):
            zr = z[row]
            s9 = np.empty(t_out, dtype=np.float32)
            for t in range(t_out):
                acc = np.float32(0.0)
                for k in range(9):
                    acc += zr[t + k * dilation]
                s9[t] = acc

            row_off = row * t_out
            for ki in range(k_slice):
                i1 = combos_slice[ki, 0] * dilation
                i2 = combos_slice[ki, 1] * dilation
                i3 = combos_slice[ki, 2] * dilation
                for t in range(t_out):
                    conv[row_off + t, ki] = (
                        np.float32(3.0) * (zr[t + i1] + zr[t + i2] + zr[t + i3]) - s9[t]
                    )
        return conv

else:
    _minirocket_ppv_numba = None
    _minirocket_conv_block_numba = None


def _minirocket_ppv_numpy(
    z: np.ndarray,
    dilations: np.ndarray,
    combos: np.ndarray,
    biases: np.ndarray,
) -> np.ndarray:
    """Pure-NumPy zero-multiply additive fallback when Numba is unavailable."""
    n_rows, n_days = z.shape
    n_kern = combos.shape[0]
    out = np.empty((n_rows, len(dilations) * n_kern * 2), dtype=np.float32)
    for d_idx, d in enumerate(dilations):
        d_int = int(d)
        span = 1 + 8 * d_int
        t_out = n_days - span + 1
        s9 = z[:, :t_out].copy()
        for k in range(1, 9):
            s9 += z[:, k * d_int : k * d_int + t_out]
        base_col = d_idx * n_kern * 2
        buf = np.empty_like(s9)
        for ki, (k1, k2, k3) in enumerate(combos):
            np.add(z[:, k1 * d_int : k1 * d_int + t_out], z[:, k2 * d_int : k2 * d_int + t_out], out=buf)
            buf += z[:, k3 * d_int : k3 * d_int + t_out]
            buf *= 3.0
            buf -= s9
            out[:, base_col + 2 * ki] = (buf > biases[d_idx, ki, 0]).mean(axis=1, dtype=np.float32)
            out[:, base_col + 2 * ki + 1] = (buf > biases[d_idx, ki, 1]).mean(axis=1, dtype=np.float32)
    return out


class ClassicalMiniRocketTransformer(BaseEstimator, TransformerMixin):
    """Picklable deterministic MiniROCKET PPV extractor on grid-normalized z-series."""

    def __init__(
        self,
        dilations: tuple[int, ...] = (1, 2, 4, 8, 16, 32),
        quantiles: tuple[float, float] = (0.33, 0.67),
        fit_sample_size: int = 600,
        chunk_size: int = 500,
        random_state: int = 42,
    ) -> None:
        self.dilations = tuple(int(d) for d in dilations)
        self.quantiles = (float(quantiles[0]), float(quantiles[1]))
        self.fit_sample_size = int(fit_sample_size)
        self.chunk_size = int(chunk_size)
        self.random_state = int(random_state)

    @property
    def n_output_features(self) -> int:
        return 84 * len(self.dilations) * 2

    def _prepare_series(self, clean_mat: np.ndarray, grid_vec: np.ndarray | None = None) -> np.ndarray:
        """Convert daily kWh matrix (N, T) to grid-relative per-meter z-scored float32 series."""
        arr = np.asarray(clean_mat, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        if grid_vec is not None:
            safe_g = np.maximum(np.asarray(grid_vec, dtype=np.float32), 0.25)
            arr = arr / safe_g[None, :]
        mean = arr.mean(axis=1, keepdims=True)
        std = np.maximum(arr.std(axis=1, keepdims=True), np.float32(1e-3))
        z = (arr - mean) / std
        z = np.nan_to_num(z, nan=0.0, posinf=10.0, neginf=-10.0).astype(np.float32)

        max_span = 1 + 8 * max(self.dilations)
        if z.shape[1] < max_span:
            pad_total = max_span - z.shape[1]
            pad_left = pad_total // 2
            pad_right = pad_total - pad_left
            z = np.pad(z, ((0, 0), (pad_left, pad_right)), mode="edge")
        return np.ascontiguousarray(z, dtype=np.float32)

    def fit(self, clean_mat: np.ndarray, grid_vec: np.ndarray | None = None) -> "ClassicalMiniRocketTransformer":
        """Fit per-(dilation, kernel) quantile biases strictly on active training meters."""
        self.combos_ = _build_balanced_combo_indices()
        self.dilations_arr_ = np.asarray(self.dilations, dtype=np.int32)
        z_all = self._prepare_series(clean_mat, grid_vec=grid_vec)
        n_rows = len(z_all)
        if n_rows == 0:
            raise ValueError("Cannot fit ClassicalMiniRocketTransformer on empty training series.")

        rng = np.random.default_rng(self.random_state)
        if n_rows > self.fit_sample_size:
            idx = np.sort(rng.choice(n_rows, size=self.fit_sample_size, replace=False))
            z_sample = np.ascontiguousarray(z_all[idx], dtype=np.float32)
        else:
            z_sample = z_all

        n_dil = len(self.dilations)
        n_kern = self.combos_.shape[0]
        biases = np.empty((n_dil, n_kern, 2), dtype=np.float32)
        q_low, q_high = self.quantiles

        for d_idx, d in enumerate(self.dilations):
            if _HAS_NUMBA:
                for start in range(0, n_kern, 28):
                    end = min(start + 28, n_kern)
                    conv_block = _minirocket_conv_block_numba(z_sample, int(d), self.combos_[start:end])
                    q = np.quantile(conv_block, [q_low, q_high], axis=0)
                    biases[d_idx, start:end, :] = q.T.astype(np.float32)
            else:
                span = 1 + 8 * int(d)
                t_out = z_sample.shape[1] - span + 1
                s9 = z_sample[:, :t_out].copy()
                for k in range(1, 9):
                    s9 += z_sample[:, k * int(d) : k * int(d) + t_out]
                for ki, (k1, k2, k3) in enumerate(self.combos_):
                    act = (
                        3.0
                        * (
                            z_sample[:, k1 * int(d) : k1 * int(d) + t_out]
                            + z_sample[:, k2 * int(d) : k2 * int(d) + t_out]
                            + z_sample[:, k3 * int(d) : k3 * int(d) + t_out]
                        )
                        - s9
                    )
                    biases[d_idx, ki, :] = np.quantile(act, [q_low, q_high]).astype(np.float32)

        self.biases_ = biases
        return self

    def transform(self, clean_mat: np.ndarray, grid_vec: np.ndarray | None = None) -> np.ndarray:
        """Transform `(N, T)` cleaned daily series into `(N, 1008)` float32 PPV matrix."""
        if not hasattr(self, "biases_"):
            raise RuntimeError("ClassicalMiniRocketTransformer must be fitted before transform().")
        if not hasattr(self, "combos_"):
            self.combos_ = _build_balanced_combo_indices()
        if not hasattr(self, "dilations_arr_"):
            self.dilations_arr_ = np.asarray(self.dilations, dtype=np.int32)
        z_all = self._prepare_series(clean_mat, grid_vec=grid_vec)
        n_rows = len(z_all)
        if n_rows == 0:
            return np.empty((0, self.n_output_features), dtype=np.float32)

        fn = _minirocket_ppv_numba if _HAS_NUMBA else _minirocket_ppv_numpy
        out = np.empty((n_rows, self.n_output_features), dtype=np.float32)
        for start in range(0, n_rows, self.chunk_size):
            end = min(start + self.chunk_size, n_rows)
            z_chunk = np.ascontiguousarray(z_all[start:end], dtype=np.float32)
            out[start:end] = fn(z_chunk, self.dilations_arr_, self.combos_, self.biases_)
        return out

    def transform_single(self, clean_series_1d: np.ndarray, grid_vec: np.ndarray | None = None) -> np.ndarray:
        """Transform one cleaned daily series (T,) into (1008,) float32 features."""
        row = np.asarray(clean_series_1d, dtype=np.float32).reshape(1, -1)
        return self.transform(row, grid_vec=grid_vec)[0]
