"""Grid-adjusted peer residual behavioral feature extractor (v4) for Smart Meter Watchdog.

Extends `src.features_v3.build_features_v3()` (54 strictly per-customer features) with
14 peer/grid-normalized features (`V4_GRID_COLUMNS`, total 68 base features) computed
relative to a frozen reference daily consumption curve (`grid_daily_median`) learned
ONLY from the training active pool (`labelled + unlabelled`, zero val/test leakage):
  - Grid tracking correlation overall, 1st half, 2nd half & decoupling shift
  - Relative load level, spread, CV & step-down/last-180d ratios
  - Grid-normalized CUSUM max drawdown, low-days share & longest low streak
  - Summer peer gap & heatwave decoupling ratio
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features_v2 import CHUNK_SIZE, _align_raw_days, _longest_true_run_per_row, align_and_clean_v2
from .features_v3 import FEATURE_V3_COLUMNS, FEATURE_V3_LABELS, build_features_v3
from .unsupervised_features import UNSUP_FEATURE_COLUMNS

V4_GRID_COLUMNS: tuple[str, ...] = (
    "v4_grid_corr",
    "v4_grid_corr_first_half",
    "v4_grid_corr_second_half",
    "v4_grid_corr_shift",
    "v4_rel_load_mean",
    "v4_rel_load_std",
    "v4_rel_load_cv",
    "v4_rel_drop_ratio",
    "v4_rel_last180_vs_first180",
    "v4_rel_cusum_min",
    "v4_rel_low_days_share",
    "v4_rel_longest_low_run",
    "v4_summer_peer_gap",
    "v4_heatwave_decouple",
)

FEATURE_V4_COLUMNS: tuple[str, ...] = FEATURE_V3_COLUMNS + V4_GRID_COLUMNS
ALL_V4_FEATURE_COLUMNS: tuple[str, ...] = FEATURE_V4_COLUMNS + UNSUP_FEATURE_COLUMNS

V4_GRID_LABELS: dict[str, str] = {
    "v4_grid_corr": "Correlation with grid daily median",
    "v4_grid_corr_first_half": "Grid correlation (1st half)",
    "v4_grid_corr_second_half": "Grid correlation (2nd half)",
    "v4_grid_corr_shift": "Grid tracking shift (2nd vs 1st half)",
    "v4_rel_load_mean": "Mean load vs grid median ratio",
    "v4_rel_load_std": "Spread of grid-relative load",
    "v4_rel_load_cv": "Grid-adjusted volatility (CV)",
    "v4_rel_drop_ratio": "Grid-relative half-to-half ratio",
    "v4_rel_last180_vs_first180": "Grid-relative last 180d vs first 180d",
    "v4_rel_cusum_min": "Grid-relative step-down CUSUM magnitude",
    "v4_rel_low_days_share": "Share of low peer-relative days",
    "v4_rel_longest_low_run": "Longest peer-relative low streak (days)",
    "v4_summer_peer_gap": "Summer/winter surge gap vs peers",
    "v4_heatwave_decouple": "Heatwave-day load response vs grid peers",
}

FEATURE_V4_LABELS: dict[str, str] = {
    **FEATURE_V3_LABELS,
    **V4_GRID_LABELS,
}


def fit_grid_reference(
    raw_train_active_df: pd.DataFrame | None = None,
    cleaned_train_active_df: pd.DataFrame | None = None,
) -> dict[str, object]:
    """Compute frozen calendar-aligned grid median curve strictly from active training meters."""
    if cleaned_train_active_df is None:
        if raw_train_active_df is None or len(raw_train_active_df) == 0:
            raise ValueError("Must supply non-empty training active meters to fit_grid_reference.")
        _, cleaned_train_active_df = align_and_clean_v2(raw_train_active_df)
    elif len(cleaned_train_active_df) == 0:
        raise ValueError("cleaned_train_active_df must not be empty.")

    dates = pd.DatetimeIndex(cleaned_train_active_df.columns)
    mat = cleaned_train_active_df.to_numpy(dtype=np.float64)
    grid_median = np.nanmedian(mat, axis=0)
    fallback = float(np.nanmedian(grid_median)) if np.isfinite(grid_median).any() else 5.0
    grid_median = np.where(np.isfinite(grid_median) & (grid_median > 0.0), grid_median, max(fallback, 0.5))

    months = dates.month.to_numpy()
    summer_mask = np.isin(months, [6, 7, 8])
    winter_mask = np.isin(months, [12, 1, 2])
    summer_mean = float(grid_median[summer_mask].mean()) if summer_mask.any() else float(grid_median.mean())
    winter_mean = float(grid_median[winter_mask].mean()) if winter_mask.any() else float(grid_median.mean())
    summer_winter_ratio = float(np.clip(summer_mean / max(winter_mean, 0.25), 0.1, 10.0))

    p90 = float(np.percentile(grid_median, 90))
    hw_mask = grid_median >= p90
    hw_mean = float(grid_median[hw_mask].mean()) if hw_mask.any() else float(grid_median.mean())
    non_hw_mean = float(grid_median[~hw_mask].mean()) if (~hw_mask).any() else float(grid_median.mean())
    hw_boost = float(np.clip(hw_mean / max(non_hw_mean, 0.25), 0.5, 5.0))

    return {
        "dates": [d.strftime("%Y-%m-%d") for d in dates],
        "grid_daily_median": [round(float(v), 5) for v in grid_median],
        "grid_summer_winter_ratio": round(summer_winter_ratio, 5),
        "heatwave_threshold_p90": round(p90, 5),
        "heatwave_grid_boost": round(hw_boost, 5),
        "global_median": round(float(np.median(grid_median)), 5),
        "n_reference_meters": int(len(cleaned_train_active_df)),
    }


def align_grid_vector(dates: pd.DatetimeIndex, grid_ref: dict[str, object]) -> np.ndarray:
    """Align frozen grid reference curve to `dates`, gracefully filling outside dates."""
    ref_dates = pd.DatetimeIndex(grid_ref["dates"])
    ref_vals = np.asarray(grid_ref["grid_daily_median"], dtype=np.float64)
    if len(dates) == len(ref_dates) and (dates == ref_dates).all():
        return ref_vals

    grid_s = pd.Series(ref_vals, index=ref_dates)
    aligned = grid_s.reindex(dates)
    if aligned.isna().any():
        # Match by day-of-year median if date range differs (e.g., synthetic uploaded span)
        doy_medians = grid_s.groupby(ref_dates.dayofyear).median()
        for dt in aligned.index[aligned.isna()]:
            doy = int(dt.dayofyear)
            if doy in doy_medians.index:
                aligned.loc[dt] = float(doy_medians.loc[doy])
        aligned = aligned.interpolate(limit_area="inside").bfill().ffill()
        aligned = aligned.fillna(float(grid_ref.get("global_median", 5.0)))
    return aligned.to_numpy(dtype=np.float64)


def _row_corr_with_vector(mat: np.ndarray, vec: np.ndarray) -> np.ndarray:
    """Vectorized Pearson correlation between every row of `mat` and 1D `vec`."""
    n_rows, n_cols = mat.shape
    if n_cols < 3:
        return np.zeros(n_rows, dtype=np.float64)
    vc = vec - float(vec.mean())
    v_ss = float(np.dot(vc, vc))
    if v_ss <= 1e-12:
        return np.zeros(n_rows, dtype=np.float64)
    mc = mat - mat.mean(axis=1, keepdims=True)
    m_ss = (mc * mc).sum(axis=1)
    denom = np.sqrt(m_ss * v_ss)
    num = mc @ vc
    corr = np.divide(num, denom, out=np.zeros(n_rows, dtype=np.float64), where=denom > 1e-12)
    return np.clip(corr, -1.0, 1.0)


def _compute_v4_grid_chunk(
    clean_mat: np.ndarray,
    dates: pd.DatetimeIndex,
    grid_vec: np.ndarray,
    grid_ref: dict[str, object],
) -> dict[str, np.ndarray]:
    """Compute the 14 peer/grid-adjusted residual features for one customer chunk."""
    n_rows, n_days = clean_mat.shape
    safe_grid = np.maximum(grid_vec, 0.25)
    rel = clean_mat / safe_grid[None, :]
    rel_mean = rel.mean(axis=1)
    rel_std = rel.std(axis=1, ddof=0)
    rel_cv = np.clip(np.divide(rel_std, rel_mean + 0.05, out=np.zeros(n_rows), where=(rel_mean + 0.05) > 0), 0.0, 10.0)

    mid = max(1, n_days // 2)
    corr_all = _row_corr_with_vector(clean_mat, grid_vec)
    corr_first = _row_corr_with_vector(clean_mat[:, :mid], grid_vec[:mid])
    corr_second = _row_corr_with_vector(clean_mat[:, mid:], grid_vec[mid:])
    corr_shift = np.clip(corr_second - corr_first, -2.0, 2.0)

    first_half_rel = rel[:, :mid].mean(axis=1)
    second_half_rel = rel[:, mid:].mean(axis=1)
    rel_drop_ratio = np.clip(second_half_rel / (first_half_rel + 0.05), 0.0, 5.0)

    w180 = min(180, n_days)
    rel_last180_vs_first180 = np.clip(
        rel[:, -w180:].mean(axis=1) / (rel[:, :w180].mean(axis=1) + 0.05),
        0.0,
        5.0,
    )

    # Max CUSUM step-down deficit magnitude on normalized peer-relative curve
    rel_centered = rel - rel_mean[:, None]
    cusum = np.cumsum(rel_centered, axis=1)
    run_max = np.maximum.accumulate(np.pad(cusum, ((0, 0), (1, 0))), axis=1)[:, :-1]
    drawdown = (run_max - cusum).max(axis=1)
    rel_cusum_min = np.clip(drawdown / (max(n_days, 1) * (rel_mean + 0.05)), 0.0, 2.0)

    # Low peer-relative days (< 25% of customer's P75 peer ratio)
    rel_p75 = np.percentile(rel, 75, axis=1)
    active_rel = rel_p75 >= 0.10
    rel_low_mask = (rel < (0.25 * rel_p75[:, None])) & active_rel[:, None]
    rel_low_days_share = rel_low_mask.mean(axis=1)
    rel_longest_low_run = _longest_true_run_per_row(rel_low_mask)

    # Summer peer gap & heatwave decoupling
    months = dates.month.to_numpy()
    summer_mask = np.isin(months, [6, 7, 8])
    winter_mask = np.isin(months, [12, 1, 2])
    if summer_mask.any() and winter_mask.any():
        cust_sw = np.clip(
            clean_mat[:, summer_mask].mean(axis=1) / (clean_mat[:, winter_mask].mean(axis=1) + 0.25),
            0.05,
            10.0,
        )
    else:
        cust_sw = np.ones(n_rows, dtype=np.float64)
    grid_sw = float(grid_ref.get("grid_summer_winter_ratio", 1.0))
    summer_peer_gap = np.clip(cust_sw - grid_sw, -8.0, 8.0)

    hw_thr = float(grid_ref.get("heatwave_threshold_p90", np.percentile(safe_grid, 90)))
    hw_mask = grid_vec >= hw_thr
    grid_hw_boost = max(float(grid_ref.get("heatwave_grid_boost", 1.0)), 0.25)
    if hw_mask.any() and (~hw_mask).any():
        cust_hw = clean_mat[:, hw_mask].mean(axis=1)
        cust_non_hw = clean_mat[:, ~hw_mask].mean(axis=1)
        cust_hw_ratio = cust_hw / (cust_non_hw + 0.25)
        heatwave_decouple = np.clip(cust_hw_ratio / grid_hw_boost, 0.0, 3.0)
    else:
        heatwave_decouple = np.ones(n_rows, dtype=np.float64)

    return {
        "v4_grid_corr": corr_all,
        "v4_grid_corr_first_half": corr_first,
        "v4_grid_corr_second_half": corr_second,
        "v4_grid_corr_shift": corr_shift,
        "v4_rel_load_mean": np.clip(rel_mean, 0.0, 200.0),
        "v4_rel_load_std": np.clip(rel_std, 0.0, 200.0),
        "v4_rel_load_cv": rel_cv,
        "v4_rel_drop_ratio": rel_drop_ratio,
        "v4_rel_last180_vs_first180": rel_last180_vs_first180,
        "v4_rel_cusum_min": rel_cusum_min,
        "v4_rel_low_days_share": rel_low_days_share,
        "v4_rel_longest_low_run": rel_longest_low_run,
        "v4_summer_peer_gap": summer_peer_gap,
        "v4_heatwave_decouple": heatwave_decouple,
    }


def build_features_v4(
    raw_df: pd.DataFrame,
    grid_ref: dict[str, object],
    cleaned_df: pd.DataFrame | None = None,
    raw_days: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Extract all 68 v4 features (54 v3 behavioral + 14 frozen peer/grid-adjusted features)."""
    if raw_df is None or len(raw_df) == 0:
        idx = (
            pd.Index([], name="CONS_NO")
            if raw_df is None
            else (pd.Index(raw_df["CONS_NO"], name="CONS_NO") if "CONS_NO" in raw_df.columns else raw_df.index)
        )
        return pd.DataFrame(index=idx, columns=list(FEATURE_V4_COLUMNS), dtype="float64")

    if cleaned_df is None:
        raw_days_df, clean_days = align_and_clean_v2(raw_df)
    else:
        raw_days_df = raw_days if raw_days is not None else _align_raw_days(raw_df)
        clean_days = cleaned_df

    v3_df = build_features_v3(raw_df, cleaned_df=clean_days, raw_days=raw_days_df)
    dates = pd.DatetimeIndex(clean_days.columns)
    grid_vec = align_grid_vector(dates, grid_ref)

    v4_parts: list[pd.DataFrame] = []
    for start in range(0, len(clean_days), CHUNK_SIZE):
        end = start + CHUNK_SIZE
        clean_chunk = clean_days.iloc[start:end].to_numpy(dtype=np.float64)
        v4_feats = _compute_v4_grid_chunk(clean_chunk, dates, grid_vec, grid_ref)
        v4_parts.append(pd.DataFrame(v4_feats, index=clean_days.index[start:end]))

    v4_extra_df = pd.concat(v4_parts, axis=0)
    full_df = pd.concat([v3_df, v4_extra_df], axis=1)[list(FEATURE_V4_COLUMNS)].astype("float64")
    return full_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)
