"""Rich per-customer classical ML feature extractor (v2) for Smart Meter Watchdog.

Computes 36 strictly per-customer features (zero cross-customer leakage, exact
single-meter vs. batch parity):
  - 13 v1 base features (`src.features.build_features`: 7 `lvl_` + 6 `drop_`)
  - 6 raw data-quality features (`raw_*`) measured before `clean()` fills gaps/caps
  - 17 temporal, spectral, distribution & step-change features (`tmp_*`) on `clean()` output
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features import FEATURE_COLUMNS, build_features

CHUNK_SIZE = 5000

RAW_QUALITY_COLUMNS: tuple[str, ...] = (
    "raw_missing_ratio",
    "raw_longest_gap",
    "raw_late_start_ratio",
    "raw_spike_ratio",
    "raw_zero_ratio",
    "raw_missing_trend",
)

TEMPORAL_COLUMNS: tuple[str, ...] = (
    "tmp_weekend_weekday_ratio",
    "tmp_autocorr_lag1",
    "tmp_autocorr_lag7",
    "tmp_fft_weekly_ratio",
    "tmp_flatline_ratio",
    "tmp_skewness",
    "tmp_kurtosis",
    "tmp_p90_p50_ratio",
    "tmp_max_drop_cusum",
    "tmp_max_drop_pos",
    "tmp_post_drop_ratio",
    "tmp_yoy_max_drop",
    "tmp_yoy_mean_change",
    "tmp_trend_slope_norm",
    "tmp_monthly_cv",
    "tmp_recent_vs_hist_ratio",
    "tmp_half_vol_shift",
)

FEATURE_V2_COLUMNS: tuple[str, ...] = (
    FEATURE_COLUMNS + RAW_QUALITY_COLUMNS + TEMPORAL_COLUMNS
)

FEATURE_V2_LABELS: dict[str, str] = {
    # 13 v1 features
    "lvl_mean": "Mean daily kWh",
    "lvl_median": "Median daily kWh",
    "lvl_std": "Spread of daily readings",
    "lvl_iqr": "Interquartile spread (IQR)",
    "lvl_cv": "Volatility relative to mean (CV)",
    "lvl_vol_7d": "Short-term jitter (7-day std)",
    "lvl_vol_30d": "Long-term swings (30-day std)",
    "drop_longest_low_run": "Longest low-use streak (days)",
    "drop_recovery_index": "Post-drop recovery ratio",
    "drop_low_day_ratio": "Share of low-use days",
    "drop_zero_ratio": "Share of near-zero days",
    "drop_summer_winter_ratio": "Summer / winter usage ratio",
    "drop_regime_shift": "Half-to-half level shift",
    # 6 raw quality features
    "raw_missing_ratio": "Missing or negative reading share",
    "raw_longest_gap": "Longest reporting gap (share of span)",
    "raw_late_start_ratio": "Late reporting start (share of span)",
    "raw_spike_ratio": "Capped spike frequency",
    "raw_zero_ratio": "Raw exact-zero reading share",
    "raw_missing_trend": "Missingness trend (2nd vs 1st half)",
    # 17 temporal features
    "tmp_weekend_weekday_ratio": "Weekend / weekday usage ratio",
    "tmp_autocorr_lag1": "Day-to-day autocorrelation (lag 1)",
    "tmp_autocorr_lag7": "Weekly rhythm autocorrelation (lag 7)",
    "tmp_fft_weekly_ratio": "Weekly cycle spectral share (FFT)",
    "tmp_flatline_ratio": "Repeated/frozen reading share",
    "tmp_skewness": "Daily usage skewness",
    "tmp_kurtosis": "Daily usage excess kurtosis",
    "tmp_p90_p50_ratio": "Peak-to-median ratio (P90 / P50)",
    "tmp_max_drop_cusum": "Strongest step-down magnitude (CUSUM)",
    "tmp_max_drop_pos": "Timing of strongest step-down",
    "tmp_post_drop_ratio": "Post-step-down / pre-step-down ratio",
    "tmp_yoy_max_drop": "Worst year-over-year month drop",
    "tmp_yoy_mean_change": "Mean year-over-year log change",
    "tmp_trend_slope_norm": "Normalized long-term slope",
    "tmp_monthly_cv": "Month-to-month variability (CV)",
    "tmp_recent_vs_hist_ratio": "Recent 90d vs historical ratio",
    "tmp_half_vol_shift": "Volatility shift (2nd vs 1st half)",
    # 9 unsupervised 90%-pool features
    "unsup_iforest_score": "Isolation Forest anomaly score",
    "unsup_pca_recon_err": "PCA reconstruction error",
    "unsup_pca_1": "Grid peer component 1 (PCA)",
    "unsup_pca_2": "Grid peer component 2 (PCA)",
    "unsup_pca_3": "Grid peer component 3 (PCA)",
    "unsup_pca_4": "Grid peer component 4 (PCA)",
    "unsup_kmeans_min_dist": "Distance to nearest grid cluster",
    "unsup_kmeans_dist_ratio": "Cluster boundary ambiguity ratio",
    "unsup_knn30_dist": "Distance to 30 unlabelled grid peers",
}


def _align_raw_days(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Parse raw data.csv-style input into sorted calendar-aligned daily columns."""
    if "CONS_NO" in raw_df.columns:
        idx = pd.Index(raw_df["CONS_NO"], name="CONS_NO")
        day_cols = raw_df.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    else:
        idx = pd.Index(raw_df.index, name="CONS_NO")
        day_cols = raw_df.columns.drop(["FLAG"], errors="ignore")

    if len(day_cols) == 0:
        raise ValueError("raw_df must contain at least one daily reading column.")

    raw_vals = raw_df[day_cols].to_numpy(dtype=np.float64)
    dates = day_cols if isinstance(day_cols, pd.DatetimeIndex) else pd.to_datetime(day_cols, format="%Y/%m/%d")
    calendar = pd.date_range(dates.min(), dates.max(), freq="D")

    if len(calendar) == len(dates) and dates.is_monotonic_increasing and dates.is_unique:
        mat = raw_vals.copy()
    else:
        mat = np.full((len(idx), len(calendar)), np.nan, dtype=np.float64)
        offsets = (dates - calendar[0]).days.to_numpy()
        mat[:, offsets] = raw_vals
    return pd.DataFrame(mat, index=idx, columns=calendar)


def _fast_clean_matrix(raw_mat: np.ndarray) -> np.ndarray:
    """Pure NumPy parity implementation of `src.preprocessing._clean_chunk`."""
    out = np.array(raw_mat, dtype=np.float64, copy=True)
    out[out < 0.0] = np.nan
    for i in range(out.shape[0]):
        row = out[i]
        finite_mask = np.isfinite(row)
        if not finite_mask.any():
            row.fill(0.0)
            continue
        vals = row[finite_mask]
        p99 = float(np.percentile(vals, 99))
        trimmed = vals[vals <= p99]
        if len(trimmed) >= 2:
            cap = float(trimmed.mean() + 3.0 * trimmed.std(ddof=1))
            if np.isfinite(cap):
                over = finite_mask & (row > cap)
                if over.any():
                    row[over] = cap
        med = float(np.nanmedian(row))
        valid_idx = np.flatnonzero(np.isfinite(row))
        if len(valid_idx) >= 2:
            s, e = int(valid_idx[0]), int(valid_idx[-1])
            interior_missing = np.flatnonzero(~np.isfinite(row[s : e + 1])) + s
            if len(interior_missing) > 0:
                row[interior_missing] = np.interp(interior_missing, valid_idx, row[valid_idx])
        still_missing = ~np.isfinite(row)
        if still_missing.any():
            row[still_missing] = med if np.isfinite(med) else 0.0
    return out


def align_and_clean_v2(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Align raw readings onto full daily calendar and clean them in one fast NumPy pass."""
    raw_days = _align_raw_days(raw_df)
    clean_mat = _fast_clean_matrix(raw_days.to_numpy(dtype=np.float64))
    clean_days = pd.DataFrame(clean_mat, index=raw_days.index, columns=raw_days.columns)
    return raw_days, clean_days


def _longest_true_run_per_row(mask: np.ndarray) -> np.ndarray:
    """Vectorized longest consecutive True streak per row."""
    if mask.shape[1] == 0:
        return np.zeros(mask.shape[0], dtype=np.float64)
    m = mask.astype(np.int32)
    cumsum = np.cumsum(m, axis=1)
    reset_points = np.maximum.accumulate(np.where(m == 0, cumsum, 0), axis=1)
    streaks = cumsum - reset_points
    return streaks.max(axis=1).astype(np.float64)


def _lag_autocorr(x: np.ndarray, lag: int) -> np.ndarray:
    """Row-wise Pearson autocorrelation at fixed lag, guarded against zero variance."""
    n = x.shape[0]
    if x.shape[1] <= lag + 1:
        return np.zeros(n, dtype=np.float64)
    a = x[:, :-lag]
    b = x[:, lag:]
    ac = a - a.mean(axis=1, keepdims=True)
    bc = b - b.mean(axis=1, keepdims=True)
    denom = np.sqrt((ac * ac).sum(axis=1) * (bc * bc).sum(axis=1))
    num = (ac * bc).sum(axis=1)
    corr = np.divide(num, denom, out=np.zeros(n, dtype=np.float64), where=denom > 1e-12)
    return np.clip(corr, -1.0, 1.0)


def _compute_raw_quality_chunk(raw_mat: np.ndarray, clean_mat: np.ndarray) -> dict[str, np.ndarray]:
    """Compute the 6 raw quality features on one chunk."""
    n_rows, n_days = raw_mat.shape
    measured = np.isfinite(raw_mat) & (raw_mat >= 0.0)
    non_measured = ~measured
    n_measured = measured.sum(axis=1)
    has_measured = n_measured > 0

    raw_missing_ratio = non_measured.mean(axis=1)
    raw_longest_gap = _longest_true_run_per_row(non_measured) / max(n_days, 1)

    first_idx = np.argmax(measured, axis=1)
    raw_late_start_ratio = np.where(has_measured, first_idx / max(n_days, 1), 1.0)

    spikes = measured & (clean_mat < (raw_mat - 1e-9))
    raw_spike_ratio = np.divide(
        spikes.sum(axis=1),
        n_measured,
        out=np.zeros(n_rows, dtype=np.float64),
        where=has_measured,
    )

    zeros = measured & (raw_mat == 0.0)
    raw_zero_ratio = np.divide(
        zeros.sum(axis=1),
        n_measured,
        out=np.zeros(n_rows, dtype=np.float64),
        where=has_measured,
    )

    mid = n_days // 2
    if mid > 0:
        raw_missing_trend = non_measured[:, mid:].mean(axis=1) - non_measured[:, :mid].mean(axis=1)
    else:
        raw_missing_trend = np.zeros(n_rows, dtype=np.float64)

    return {
        "raw_missing_ratio": raw_missing_ratio,
        "raw_longest_gap": raw_longest_gap,
        "raw_late_start_ratio": raw_late_start_ratio,
        "raw_spike_ratio": raw_spike_ratio,
        "raw_zero_ratio": raw_zero_ratio,
        "raw_missing_trend": raw_missing_trend,
    }


def _monthly_matrix(x: np.ndarray, dates: pd.DatetimeIndex) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """Aggregate daily matrix (N, T) into chronological monthly means (N, M)."""
    periods = dates.to_period("M")
    unique_periods = list(dict.fromkeys(periods))
    n_rows = x.shape[0]
    n_months = len(unique_periods)
    m_mat = np.empty((n_rows, n_months), dtype=np.float64)
    ym_keys: list[tuple[int, int]] = []
    p_arr = periods.to_numpy()
    for j, p in enumerate(unique_periods):
        mask = p_arr == p
        m_mat[:, j] = x[:, mask].mean(axis=1)
        ym_keys.append((int(p.year), int(p.month)))
    return m_mat, ym_keys


def _compute_temporal_chunk(
    clean_mat: np.ndarray,
    dates: pd.DatetimeIndex,
    calendar_ctx: dict[str, object],
) -> dict[str, np.ndarray]:
    """Compute the 17 temporal, spectral, distribution & step-change features."""
    n_rows, n_days = clean_mat.shape

    # 1. Weekend vs weekday
    weekend_mask = calendar_ctx["weekend_mask"]
    weekday_mask = calendar_ctx["weekday_mask"]
    if weekend_mask.any() and weekday_mask.any():
        w_end = clean_mat[:, weekend_mask].mean(axis=1)
        w_day = clean_mat[:, weekday_mask].mean(axis=1)
        tmp_weekend_weekday_ratio = np.clip((w_end + 0.1) / (w_day + 0.1), 0.1, 10.0)
    else:
        tmp_weekend_weekday_ratio = np.ones(n_rows, dtype=np.float64)

    # 2 & 3. Autocorrelations
    tmp_autocorr_lag1 = _lag_autocorr(clean_mat, 1)
    tmp_autocorr_lag7 = _lag_autocorr(clean_mat, 7)

    # 4. FFT weekly spectral share
    weekly_band = calendar_ctx["weekly_band"]
    if n_days >= 21 and weekly_band.any():
        xc = clean_mat - clean_mat.mean(axis=1, keepdims=True)
        spec = np.abs(np.fft.rfft(xc, axis=1)) ** 2
        total_power = spec[:, 1:].sum(axis=1)
        weekly_power = spec[:, weekly_band].sum(axis=1)
        tmp_fft_weekly_ratio = np.divide(
            weekly_power,
            total_power,
            out=np.zeros(n_rows, dtype=np.float64),
            where=total_power > 1e-12,
        )
    else:
        tmp_fft_weekly_ratio = np.zeros(n_rows, dtype=np.float64)

    # 5. Flatline ratio
    if n_days >= 2:
        diffs = np.abs(np.diff(clean_mat, axis=1))
        tmp_flatline_ratio = ((diffs < 0.01) & (clean_mat[:, 1:] > 0.05)).mean(axis=1)
    else:
        tmp_flatline_ratio = np.zeros(n_rows, dtype=np.float64)

    # 6 & 7. Skewness & excess kurtosis (guarded against zero variance)
    mean = clean_mat.mean(axis=1)
    xc = clean_mat - mean[:, None]
    var = (xc * xc).mean(axis=1)
    std = np.sqrt(var)
    valid_std = std > 1e-9
    m3 = (xc ** 3).mean(axis=1)
    m4 = (xc ** 4).mean(axis=1)
    tmp_skewness = np.divide(m3, var * std, out=np.zeros(n_rows, dtype=np.float64), where=valid_std)
    tmp_skewness = np.clip(tmp_skewness, -10.0, 10.0)
    tmp_kurtosis = np.divide(m4, var * var, out=np.full(n_rows, 3.0, dtype=np.float64), where=valid_std) - 3.0
    tmp_kurtosis = np.clip(tmp_kurtosis, -10.0, 50.0)

    # 8. P90 / P50 ratio
    p50, p90 = np.percentile(clean_mat, [50, 90], axis=1)
    tmp_p90_p50_ratio = np.clip((p90 + 0.1) / (p50 + 0.1), 0.5, 30.0)

    # Monthly matrix for CUSUM step-down, YoY comparison, and monthly CV
    m_mat, ym_keys = _monthly_matrix(clean_mat, dates)
    n_months = m_mat.shape[1]

    # 9, 10, 11. Monthly CUSUM step-down
    if n_months >= 4:
        overall_std = clean_mat.std(axis=1)
        prefix = np.cumsum(m_mat, axis=1)
        total_m = prefix[:, -1]
        splits = np.arange(2, n_months - 1)  # at least 2 months on each side
        scores = np.empty((n_rows, len(splits)), dtype=np.float64)
        mean_before_mat = np.empty_like(scores)
        mean_after_mat = np.empty_like(scores)
        for idx, m in enumerate(splits):
            mb = prefix[:, m - 1] / float(m)
            ma = (total_m - prefix[:, m - 1]) / float(n_months - m)
            mean_before_mat[:, idx] = mb
            mean_after_mat[:, idx] = ma
            scores[:, idx] = (mb - ma) / (overall_std + 0.1)

        best_idx = np.argmax(scores, axis=1)
        row_ar = np.arange(n_rows)
        best_score = scores[row_ar, best_idx]
        best_m = splits[best_idx]
        best_before = mean_before_mat[row_ar, best_idx]
        best_after = mean_after_mat[row_ar, best_idx]

        has_drop = best_score > 0.0
        tmp_max_drop_cusum = np.maximum(best_score, 0.0)
        tmp_max_drop_pos = np.where(has_drop, best_m / float(n_months), 0.5)
        raw_ratio = (best_after + 0.1) / (best_before + 0.1)
        tmp_post_drop_ratio = np.where(has_drop, np.clip(raw_ratio, 0.0, 5.0), 1.0)
    else:
        tmp_max_drop_cusum = np.zeros(n_rows, dtype=np.float64)
        tmp_max_drop_pos = np.full(n_rows, 0.5, dtype=np.float64)
        tmp_post_drop_ratio = np.ones(n_rows, dtype=np.float64)

    # 12 & 13. Same-calendar-month YoY drop and log change
    month_groups: dict[int, list[int]] = {}
    for col_idx, (_, mo) in enumerate(ym_keys):
        month_groups.setdefault(mo, []).append(col_idx)

    pair_indices: list[tuple[int, int]] = []
    consec_indices: list[tuple[int, int]] = []
    for cols in month_groups.values():
        if len(cols) >= 2:
            for a in range(len(cols) - 1):
                consec_indices.append((cols[a], cols[a + 1]))
                for b in range(a + 1, len(cols)):
                    pair_indices.append((cols[a], cols[b]))

    if pair_indices:
        rel_drops = np.empty((n_rows, len(pair_indices)), dtype=np.float64)
        for j, (ca, cb) in enumerate(pair_indices):
            earlier = m_mat[:, ca]
            later = m_mat[:, cb]
            rel_drops[:, j] = (later - earlier) / (earlier + 0.1)
        tmp_yoy_max_drop = np.clip(rel_drops.min(axis=1), -1.0, 1.0)

        log_changes = np.empty((n_rows, len(consec_indices)), dtype=np.float64)
        for j, (ca, cb) in enumerate(consec_indices):
            earlier = m_mat[:, ca]
            later = m_mat[:, cb]
            log_changes[:, j] = np.log2(np.clip((later + 0.1) / (earlier + 0.1), 0.05, 20.0))
        tmp_yoy_mean_change = log_changes.mean(axis=1)
    else:
        tmp_yoy_max_drop = np.zeros(n_rows, dtype=np.float64)
        tmp_yoy_mean_change = np.zeros(n_rows, dtype=np.float64)

    # 14. Normalized linear slope
    if n_days >= 2:
        t = calendar_ctx["centered_t"]
        denom_t = calendar_ctx["centered_t_ss"]
        slope = (clean_mat @ t) / denom_t
        tmp_trend_slope_norm = np.clip(slope * n_days / (mean + 0.1), -5.0, 5.0)
    else:
        tmp_trend_slope_norm = np.zeros(n_rows, dtype=np.float64)

    # 15. Monthly CV
    if n_months >= 2:
        m_mean = m_mat.mean(axis=1)
        m_std = m_mat.std(axis=1, ddof=1)
        tmp_monthly_cv = m_std / (m_mean + 0.1)
    else:
        tmp_monthly_cv = np.zeros(n_rows, dtype=np.float64)

    # 16. Recent 90d vs historical
    if n_days >= 120:
        recent_mean = clean_mat[:, -90:].mean(axis=1)
        prior_mean = clean_mat[:, :-90].mean(axis=1)
        tmp_recent_vs_hist_ratio = np.clip((recent_mean + 0.1) / (prior_mean + 0.1), 0.05, 20.0)
    else:
        tmp_recent_vs_hist_ratio = np.ones(n_rows, dtype=np.float64)

    # 17. Half-to-half volatility shift
    mid = n_days // 2
    if mid >= 2 and (n_days - mid) >= 2:
        s1 = clean_mat[:, :mid].std(axis=1, ddof=1)
        s2 = clean_mat[:, mid:].std(axis=1, ddof=1)
        tmp_half_vol_shift = np.clip(np.log2((s2 + 0.1) / (s1 + 0.1)), -5.0, 5.0)
    else:
        tmp_half_vol_shift = np.zeros(n_rows, dtype=np.float64)

    return {
        "tmp_weekend_weekday_ratio": tmp_weekend_weekday_ratio,
        "tmp_autocorr_lag1": tmp_autocorr_lag1,
        "tmp_autocorr_lag7": tmp_autocorr_lag7,
        "tmp_fft_weekly_ratio": tmp_fft_weekly_ratio,
        "tmp_flatline_ratio": tmp_flatline_ratio,
        "tmp_skewness": tmp_skewness,
        "tmp_kurtosis": tmp_kurtosis,
        "tmp_p90_p50_ratio": tmp_p90_p50_ratio,
        "tmp_max_drop_cusum": tmp_max_drop_cusum,
        "tmp_max_drop_pos": tmp_max_drop_pos,
        "tmp_post_drop_ratio": tmp_post_drop_ratio,
        "tmp_yoy_max_drop": tmp_yoy_max_drop,
        "tmp_yoy_mean_change": tmp_yoy_mean_change,
        "tmp_trend_slope_norm": tmp_trend_slope_norm,
        "tmp_monthly_cv": tmp_monthly_cv,
        "tmp_recent_vs_hist_ratio": tmp_recent_vs_hist_ratio,
        "tmp_half_vol_shift": tmp_half_vol_shift,
    }


def _build_calendar_context(dates: pd.DatetimeIndex) -> dict[str, object]:
    """Precompute calendar masks & FFT frequency mask once per call."""
    n_days = len(dates)
    dow = dates.dayofweek.to_numpy()
    freqs = np.fft.rfftfreq(n_days, d=1.0) if n_days >= 21 else np.array([], dtype=np.float64)
    if len(freqs) > 0:
        weekly_band = (
            ((freqs >= 1.0 / 7.5) & (freqs <= 1.0 / 6.5))
            | ((freqs >= 1.0 / 3.7) & (freqs <= 1.0 / 3.3))
        )
        weekly_band[0] = False
    else:
        weekly_band = np.array([], dtype=bool)
    centered_t = np.arange(n_days, dtype=np.float64) - (n_days - 1) / 2.0
    centered_t_ss = float((centered_t * centered_t).sum()) if n_days >= 2 else 1.0
    return {
        "weekend_mask": dow >= 5,
        "weekday_mask": dow < 5,
        "weekly_band": weekly_band,
        "centered_t": centered_t,
        "centered_t_ss": centered_t_ss,
    }


def build_features_v2(
    raw_df: pd.DataFrame,
    cleaned_df: pd.DataFrame | None = None,
    raw_days: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Extract all 36 strictly per-customer v2 features (`float64`).

    Input:
        raw_df: Raw readings in `data.csv` format (`CONS_NO`, optional `FLAG`,
                daily columns like `"2014/1/1"`), or already indexed by `CONS_NO`.
        cleaned_df: Optional output of `src.preprocessing.clean(raw_df)`. If None,
                    fast parity NumPy cleaning is executed internally in one pass.
        raw_days: Optional pre-aligned calendar raw DataFrame matching `cleaned_df`.

    Output:
        DataFrame indexed by `CONS_NO` with columns `FEATURE_V2_COLUMNS` (36 columns),
        guaranteed free of NaNs/Infs and identical between single-meter and batch calls.
    """
    if raw_df is None or len(raw_df) == 0:
        idx = (
            pd.Index([], name="CONS_NO")
            if raw_df is None
            else (pd.Index(raw_df["CONS_NO"], name="CONS_NO") if "CONS_NO" in raw_df.columns else raw_df.index)
        )
        return pd.DataFrame(index=idx, columns=list(FEATURE_V2_COLUMNS), dtype="float64")

    if cleaned_df is None:
        raw_days_df, clean_days = align_and_clean_v2(raw_df)
    else:
        raw_days_df = raw_days if raw_days is not None else _align_raw_days(raw_df)
        clean_days = cleaned_df

    if not raw_days_df.index.equals(clean_days.index):
        clean_days = clean_days.reindex(raw_days_df.index)
    if not raw_days_df.columns.equals(clean_days.columns):
        clean_days = clean_days.reindex(columns=raw_days_df.columns)

    v1_df = build_features(clean_days)
    dates = pd.DatetimeIndex(clean_days.columns)
    calendar_ctx = _build_calendar_context(dates)

    extra_parts: list[pd.DataFrame] = []
    for start in range(0, len(clean_days), CHUNK_SIZE):
        end = start + CHUNK_SIZE
        raw_chunk = raw_days_df.iloc[start:end].to_numpy(dtype=np.float64)
        clean_chunk = clean_days.iloc[start:end].to_numpy(dtype=np.float64)

        raw_feats = _compute_raw_quality_chunk(raw_chunk, clean_chunk)
        tmp_feats = _compute_temporal_chunk(clean_chunk, dates, calendar_ctx)
        merged = {**raw_feats, **tmp_feats}
        extra_parts.append(pd.DataFrame(merged, index=clean_days.index[start:end]))

    extra_df = pd.concat(extra_parts, axis=0)
    full_df = pd.concat([v1_df, extra_df], axis=1)[list(FEATURE_V2_COLUMNS)].astype("float64")
    full_df = full_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return full_df
