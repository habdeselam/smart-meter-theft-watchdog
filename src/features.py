from __future__ import annotations

import numpy as np
import pandas as pd

from .features_consumption_drop import features_consumption_drop
from .features_level import features_level

FEATURE_COLUMNS: tuple[str, ...] = (
    "lvl_mean",
    "lvl_median",
    "lvl_std",
    "lvl_iqr",
    "lvl_cv",
    "lvl_vol_7d",
    "lvl_vol_30d",
    "drop_longest_low_run",
    "drop_recovery_index",
    "drop_low_day_ratio",
    "drop_zero_ratio",
    "drop_summer_winter_ratio",
    "drop_regime_shift",
)


# Owner: both students, together · due Day 5 · used by: all models and predict().
def build_features(days: pd.DataFrame) -> pd.DataFrame:
    """The full feature table: Student A's and Student B's features side by side.

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted.

    Output:
        One row per customer (same index), with 13 `float64` columns:
        7 `lvl_` columns from `features_level()` followed by 6 `drop_` columns
        from `features_consumption_drop()` (see `FEATURE_COLUMNS`).
        Any uncomputable NaN or +/-Inf values are replaced with 0.0 per row
        so single-meter inference remains identical to batch processing.

    This is the only feature function the models and the app call, so both
    of us always train and predict on exactly the same columns.
    """
    if len(days) == 0:
        return pd.DataFrame(index=days.index, columns=list(FEATURE_COLUMNS), dtype="float64")

    if days.shape[1] == 0:
        raise ValueError("days must contain at least one daily reading column.")

    lvl = features_level(days)
    drop = features_consumption_drop(days)

    if not lvl.index.equals(days.index) or not drop.index.equals(days.index):
        raise ValueError("Feature extractor index does not match input days.index.")

    overlap = set(lvl.columns).intersection(drop.columns)
    if overlap:
        raise ValueError(f"Overlapping feature column names detected: {sorted(overlap)}")

    features = pd.concat([lvl, drop], axis=1).astype("float64")
    features = features.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return features
