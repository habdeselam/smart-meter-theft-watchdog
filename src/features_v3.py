"""Deep per-customer behavioral feature extractor (v3) for Smart Meter Watchdog.

Extends `src.features_v2.build_features_v2()` (36 features) with 18 vectorized,
strictly per-customer features (`V3_EXTRA_COLUMNS`, total 54 base features):
  - Multi-episode drop & zero-run counters (`v3_n_drop_episodes`, etc.)
  - Month-over-month crash/jump & calendar quarter shares (`v3_q1..q4_share`)
  - Tail/spread quantiles (`p05/p50`, `p95/p50`, `p75/p25`), partial bypass (`< 50% p75`)
  - Rolling 30-day drop velocity, weekend-shift, and normalized day-to-day churn
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features_v2 import (
    CHUNK_SIZE,
    FEATURE_V2_COLUMNS,
    FEATURE_V2_LABELS,
    _align_raw_days,
    _monthly_matrix,
    align_and_clean_v2,
    build_features_v2,
)
from .unsupervised_features import UNSUP_FEATURE_COLUMNS

V3_EXTRA_COLUMNS: tuple[str, ...] = (
    "v3_n_drop_episodes",
    "v3_mean_drop_episode_len",
    "v3_zero_run_max",
    "v3_n_zero_episodes",
    "v3_worst_month_drop",
    "v3_best_month_jump",
    "v3_q1_share",
    "v3_q2_share",
    "v3_q3_share",
    "v3_q4_share",
    "v3_p05_p50_ratio",
    "v3_p95_p50_ratio",
    "v3_p75_p25_ratio",
    "v3_weekend_shift",
    "v3_rolling30_min_ratio",
    "v3_rolling30_max_drop",
    "v3_below_half_ratio",
    "v3_day_diff_abs_mean_norm",
)

FEATURE_V3_COLUMNS: tuple[str, ...] = FEATURE_V2_COLUMNS + V3_EXTRA_COLUMNS
ALL_V3_FEATURE_COLUMNS: tuple[str, ...] = FEATURE_V3_COLUMNS + UNSUP_FEATURE_COLUMNS

V3_EXTRA_LABELS: dict[str, str] = {
    "v3_n_drop_episodes": "Count of low-use episodes (>=5d)",
    "v3_mean_drop_episode_len": "Mean length of low-use episodes (d)",
    "v3_zero_run_max": "Longest near-zero streak (share of span)",
    "v3_n_zero_episodes": "Count of near-zero episodes (>=3d)",
    "v3_worst_month_drop": "Worst consecutive month-to-month drop",
    "v3_best_month_jump": "Largest consecutive month-to-month jump",
    "v3_q1_share": "Q1 (Jan–Mar) consumption share",
    "v3_q2_share": "Q2 (Apr–Jun) consumption share",
    "v3_q3_share": "Q3 (Jul–Sep) consumption share",
    "v3_q4_share": "Q4 (Oct–Dec) consumption share",
    "v3_p05_p50_ratio": "Low-tail ratio (P05 / P50)",
    "v3_p95_p50_ratio": "Peak-tail ratio (P95 / P50)",
    "v3_p75_p25_ratio": "Quartile ratio (P75 / P25)",
    "v3_weekend_shift": "Weekend/weekday shift (2nd vs 1st half)",
    "v3_rolling30_min_ratio": "Minimum 30-day average vs P75",
    "v3_rolling30_max_drop": "Steepest 30-day rolling drop",
    "v3_below_half_ratio": "Share of days below 50% of P75",
    "v3_day_diff_abs_mean_norm": "Normalized mean daily change",
}

FEATURE_V3_LABELS: dict[str, str] = {
    **FEATURE_V2_LABELS,
    **V3_EXTRA_LABELS,
}


def _episode_stats(mask: np.ndarray, min_len: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized (count, mean_length, max_length) of True streaks >= min_len per row."""
    n_rows, n_days = mask.shape
    if n_days == 0:
        zeros = np.zeros(n_rows, dtype=np.float64)
        return zeros, zeros.copy(), zeros.copy()

    m = mask.astype(np.int32)
    cumsum = np.cumsum(m, axis=1)
    reset = np.maximum.accumulate(np.where(m == 0, cumsum, 0), axis=1)
    run_len = cumsum - reset
    max_len = run_len.max(axis=1).astype(np.float64)

    is_end = mask & np.concatenate([~mask[:, 1:], np.ones((n_rows, 1), dtype=bool)], axis=1)
    qualifying = is_end & (run_len >= int(min_len))
    counts = qualifying.sum(axis=1).astype(np.float64)
    total_len = np.where(qualifying, run_len, 0).sum(axis=1).astype(np.float64)
    mean_len = np.divide(total_len, counts, out=np.zeros(n_rows, dtype=np.float64), where=counts > 0)
    return counts, mean_len, max_len


def _compute_v3_chunk(clean_mat: np.ndarray, dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Compute the 18 v3 behavioral features for one chunk of cleaned readings."""
    n_rows, n_days = clean_mat.shape
    mean = clean_mat.mean(axis=1)
    p05, p25, p50, p75, p95 = np.percentile(clean_mat, [5, 25, 50, 75, 95], axis=1)
    active_p75 = p75 >= 1.0

    # 1 & 2. Low-use episodes (< 25% of P75, active only, streak >= 5 days)
    low_mask = (clean_mat < (0.25 * p75[:, None])) & active_p75[:, None]
    n_drop_ep, mean_drop_len, _ = _episode_stats(low_mask, min_len=5)

    # 3 & 4. Near-zero streaks (<= 0.05 kWh, streak >= 3 days)
    zero_mask = clean_mat <= 0.05
    n_zero_ep, _, zero_max_run = _episode_stats(zero_mask, min_len=3)
    zero_run_max = zero_max_run / max(n_days, 1)

    # 5 & 6. Consecutive month-over-month crash & jump
    m_mat, _ = _monthly_matrix(clean_mat, dates)
    if m_mat.shape[1] >= 2:
        mom = (m_mat[:, 1:] - m_mat[:, :-1]) / (m_mat[:, :-1] + 0.1)
        worst_month_drop = np.clip(mom.min(axis=1), -1.0, 5.0)
        best_month_jump = np.clip(mom.max(axis=1), -1.0, 10.0)
    else:
        worst_month_drop = np.zeros(n_rows, dtype=np.float64)
        best_month_jump = np.zeros(n_rows, dtype=np.float64)

    # 7-10. Calendar quarter shares Q1-Q4 (default 0.25 if any quarter missing or all zero)
    quarters = dates.quarter.to_numpy()
    q_masks = [quarters == q for q in (1, 2, 3, 4)]
    if all(qm.any() for qm in q_masks):
        q_means = np.column_stack([clean_mat[:, qm].mean(axis=1) for qm in q_masks])
        q_sum = q_means.sum(axis=1, keepdims=True)
        q_shares = np.divide(
            q_means,
            q_sum,
            out=np.full((n_rows, 4), 0.25, dtype=np.float64),
            where=q_sum > 1e-9,
        )
    else:
        q_shares = np.full((n_rows, 4), 0.25, dtype=np.float64)

    # 11-13. Distribution tail & quartile ratios
    p05_p50 = np.clip((p05 + 0.1) / (p50 + 0.1), 0.0, 2.0)
    p95_p50 = np.clip((p95 + 0.1) / (p50 + 0.1), 0.5, 40.0)
    p75_p25 = np.clip((p75 + 0.1) / (p25 + 0.1), 0.5, 30.0)

    # 14. Weekend/weekday shift between halves
    dow = dates.dayofweek.to_numpy()
    mid = n_days // 2
    if mid >= 14 and (n_days - mid) >= 14:
        we1, wd1 = dow[:mid] >= 5, dow[:mid] < 5
        we2, wd2 = dow[mid:] >= 5, dow[mid:] < 5
        if we1.any() and wd1.any() and we2.any() and wd2.any():
            r1 = np.clip((clean_mat[:, :mid][:, we1].mean(axis=1) + 0.1) / (clean_mat[:, :mid][:, wd1].mean(axis=1) + 0.1), 0.1, 10.0)
            r2 = np.clip((clean_mat[:, mid:][:, we2].mean(axis=1) + 0.1) / (clean_mat[:, mid:][:, wd2].mean(axis=1) + 0.1), 0.1, 10.0)
            weekend_shift = np.clip(r2 - r1, -5.0, 5.0)
        else:
            weekend_shift = np.zeros(n_rows, dtype=np.float64)
    else:
        weekend_shift = np.zeros(n_rows, dtype=np.float64)

    # 15 & 16. Rolling 30-day minimum ratio & steepest 30-day rolling drop
    win = min(30, n_days)
    if win >= 1:
        cs = np.cumsum(np.pad(clean_mat, ((0, 0), (1, 0))), axis=1)
        rm = (cs[:, win:] - cs[:, :-win]) / float(win)
        rolling30_min_ratio = np.clip(rm.min(axis=1) / (p75 + 0.1), 0.0, 2.0)
        if n_days >= 60 and rm.shape[1] > 30:
            rm_drop = (rm[:, :-30] - rm[:, 30:]).max(axis=1) / (mean + 0.1)
            rolling30_max_drop = np.clip(rm_drop, 0.0, 10.0)
        else:
            rolling30_max_drop = np.zeros(n_rows, dtype=np.float64)
    else:
        rolling30_min_ratio = np.zeros(n_rows, dtype=np.float64)
        rolling30_max_drop = np.zeros(n_rows, dtype=np.float64)

    # 17. Partial bypass ratio (< 50% of P75)
    below_half_ratio = ((clean_mat < (0.50 * p75[:, None])) & active_p75[:, None]).mean(axis=1)

    # 18. Normalized mean daily absolute difference
    if n_days >= 2:
        diff_abs = np.abs(np.diff(clean_mat, axis=1)).mean(axis=1)
        day_diff_norm = np.clip(diff_abs / (mean + 0.1), 0.0, 10.0)
    else:
        day_diff_norm = np.zeros(n_rows, dtype=np.float64)

    return {
        "v3_n_drop_episodes": n_drop_ep,
        "v3_mean_drop_episode_len": mean_drop_len,
        "v3_zero_run_max": zero_run_max,
        "v3_n_zero_episodes": n_zero_ep,
        "v3_worst_month_drop": worst_month_drop,
        "v3_best_month_jump": best_month_jump,
        "v3_q1_share": q_shares[:, 0],
        "v3_q2_share": q_shares[:, 1],
        "v3_q3_share": q_shares[:, 2],
        "v3_q4_share": q_shares[:, 3],
        "v3_p05_p50_ratio": p05_p50,
        "v3_p95_p50_ratio": p95_p50,
        "v3_p75_p25_ratio": p75_p25,
        "v3_weekend_shift": weekend_shift,
        "v3_rolling30_min_ratio": rolling30_min_ratio,
        "v3_rolling30_max_drop": rolling30_max_drop,
        "v3_below_half_ratio": below_half_ratio,
        "v3_day_diff_abs_mean_norm": day_diff_norm,
    }


def build_features_v3(
    raw_df: pd.DataFrame,
    cleaned_df: pd.DataFrame | None = None,
    raw_days: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Extract all 54 strictly per-customer v3 features (`float64`) in one clean pass."""
    if raw_df is None or len(raw_df) == 0:
        idx = (
            pd.Index([], name="CONS_NO")
            if raw_df is None
            else (pd.Index(raw_df["CONS_NO"], name="CONS_NO") if "CONS_NO" in raw_df.columns else raw_df.index)
        )
        return pd.DataFrame(index=idx, columns=list(FEATURE_V3_COLUMNS), dtype="float64")

    if cleaned_df is None:
        raw_days_df, clean_days = align_and_clean_v2(raw_df)
    else:
        raw_days_df = raw_days if raw_days is not None else _align_raw_days(raw_df)
        clean_days = cleaned_df

    v2_df = build_features_v2(raw_df, cleaned_df=clean_days, raw_days=raw_days_df)
    dates = pd.DatetimeIndex(clean_days.columns)

    v3_parts: list[pd.DataFrame] = []
    for start in range(0, len(clean_days), CHUNK_SIZE):
        end = start + CHUNK_SIZE
        clean_chunk = clean_days.iloc[start:end].to_numpy(dtype=np.float64)
        v3_feats = _compute_v3_chunk(clean_chunk, dates)
        v3_parts.append(pd.DataFrame(v3_feats, index=clean_days.index[start:end]))

    v3_extra_df = pd.concat(v3_parts, axis=0)
    full_df = pd.concat([v2_df, v3_extra_df], axis=1)[list(FEATURE_V3_COLUMNS)].astype("float64")
    return full_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)
