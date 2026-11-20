from __future__ import annotations

import numpy as np
import pandas as pd


# Owner: Student B · due Day 5 · combined with features_level() in build_features().
def features_consumption_drop(days: pd.DataFrame) -> pd.DataFrame:
    """Drop, recovery and seasonality features: the "vacation filter".

    The goal is to distinguish a bypass (consumption drops and stays low for months)
    from a vacation (a short dip that recovers back to normal baseline).

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted chronologically.

    Output:
        DataFrame with index `CONS_NO` and 6 columns prefixed with "drop_":
            1. drop_longest_low_run: Maximum consecutive streak (in days) of low usage.
            2. drop_recovery_index: Ratio of post-drop usage to pre-drop usage (~1.0 for vacations, <0.35 for bypasses).
            3. drop_low_day_ratio: Fraction of days with abnormally low usage (<25% of baseline).
            4. drop_zero_ratio: Fraction of days with reading <= 0.05 kWh.
            5. drop_summer_winter_ratio: Ratio of summer mean to winter mean (seasonal tampering).
            6. drop_regime_shift: Absolute log2 ratio between 2nd-half and 1st-half usage (mid-series tampering).

    Name every column with the prefix "drop_" so it never clashes with Student A's
    "lvl_" columns when joined. Must work the same on one customer as on 42,372.
    """
    n_customers, n_days = days.shape
    X = days.to_numpy(dtype=np.float32)

    # 1. Parse date columns for seasonality (summer vs winter)
    try:
        dates = pd.to_datetime(days.columns)
        months = dates.month
        summer_mask = np.isin(months, [6, 7, 8])
        winter_mask = np.isin(months, [12, 1, 2])
        has_seasons = summer_mask.any() and winter_mask.any()
    except Exception:
        has_seasons = False

    # 2. Baseline calculation per customer: 75th percentile
    # Active meters consume at least 1.0 kWh/day at peak; inactive/vacant meters stay near 0
    p75 = np.percentile(X, 75, axis=1)
    active_mask = p75 >= 1.0

    # Low days: < 25% of the customer's typical level (active meters only to avoid vacant-house trap)
    low_mask = (X < (0.25 * p75[:, None])) & active_mask[:, None]

    # Feature 1: drop_low_day_ratio
    drop_low_day_ratio = low_mask.mean(axis=1).astype(np.float32)

    # Features 2 & 3: drop_longest_low_run and drop_recovery_index (The Core Vacation Filter)
    longest_len = np.zeros(n_customers, dtype=np.float32)
    recovery_index = np.ones(n_customers, dtype=np.float32)  # Default 1.0 (steady, no drop)

    for i in range(n_customers):
        row = low_mask[i]
        if not row.any():
            continue
        padded = np.concatenate(([False], row, [False]))
        starts = np.where(~padded[:-1] & padded[1:])[0]
        ends = np.where(padded[:-1] & ~padded[1:])[0]
        lens = ends - starts
        best = int(np.argmax(lens))
        s, e, run_len = int(starts[best]), int(ends[best]), int(lens[best])
        longest_len[i] = float(run_len)

        # Calculate recovery index: compare 60 days post-drop with 60 days pre-drop
        if run_len >= 7 and s >= 15:
            pre = float(X[i, max(0, s - 60):s].mean())
            if e < n_days - 15:
                post = float(X[i, e:min(n_days, e + 60)].mean())
            else:
                post = float(X[i, max(s, n_days - 60):].mean())

            if pre > 0.5:
                rec = post / (pre + 1e-4)
                recovery_index[i] = float(np.clip(rec, 0.0, 5.0))

    # Feature 4: drop_zero_ratio (stopped meter / complete bypass detection)
    drop_zero_ratio = (X <= 0.05).mean(axis=1).astype(np.float32)

    # Feature 5: drop_summer_winter_ratio (summer AC tampering vs winter)
    if has_seasons:
        summer_mean = X[:, summer_mask].mean(axis=1)
        winter_mean = X[:, winter_mask].mean(axis=1)
        drop_summer_winter_ratio = (summer_mean + 0.1) / (winter_mean + 0.1)
        drop_summer_winter_ratio = np.clip(drop_summer_winter_ratio, 0.05, 20.0).astype(np.float32)
    else:
        drop_summer_winter_ratio = np.ones(n_customers, dtype=np.float32)

    # Feature 6: drop_regime_shift (mid-series permanent bypass onset)
    mid = n_days // 2
    if mid > 0:
        half1_mean = X[:, :mid].mean(axis=1)
        half2_mean = X[:, mid:].mean(axis=1)
        half_ratio = (half2_mean + 0.1) / (half1_mean + 0.1)
        drop_regime_shift = np.abs(np.log2(np.clip(half_ratio, 0.05, 20.0))).astype(np.float32)
    else:
        drop_regime_shift = np.zeros(n_customers, dtype=np.float32)

    features_df = pd.DataFrame(
        {
            "drop_longest_low_run": longest_len,
            "drop_recovery_index": recovery_index,
            "drop_low_day_ratio": drop_low_day_ratio,
            "drop_zero_ratio": drop_zero_ratio,
            "drop_summer_winter_ratio": drop_summer_winter_ratio,
            "drop_regime_shift": drop_regime_shift,
        },
        index=days.index,
    )

    return features_df


# Backward-compatibility alias
features_drop = features_consumption_drop
