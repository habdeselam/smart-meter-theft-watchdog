from __future__ import annotations

import numpy as np
import pandas as pd

CHUNK_SIZE = 5000


# Owner: Student A · due Day 5 · combined with features_consumption_drop() in build_features().
def features_level(days: pd.DataFrame) -> pd.DataFrame:
    """Level and volatility features: how much a customer uses, and how steadily.

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted.

    Output:
        One row per customer (same index), 7 columns:
            lvl_mean     average daily consumption (kWh)
            lvl_median   typical daily consumption, not moved by rare high days (kWh)
            lvl_std      spread of the daily readings (kWh)
            lvl_iqr      spread of the middle 50% of days, 75th - 25th percentile (kWh)
            lvl_cv       lvl_std / lvl_mean: volatility relative to the customer's own level
            lvl_vol_7d   short-term jitter: average standard deviation inside 7-day windows (kWh)
            lvl_vol_30d  long-term swings: standard deviation of the 30-day moving average (kWh)
        A customer with zero consumption everywhere gets 0 in every column.
        On an upload shorter than a window, the window shrinks to the upload
        length, and a spread that needs at least 2 values is 0.

    Name every column with the prefix "lvl_" (e.g. "lvl_mean") so it never
    clashes with Student B's "drop_" columns when the two tables are joined.
    Must work the same on one customer as on 42,372.
    """
    parts = [
        _level_chunk(days.iloc[start:start + CHUNK_SIZE])
        for start in range(0, len(days), CHUNK_SIZE)
    ]
    return pd.concat(parts)


def _level_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    x = chunk.to_numpy(dtype="float64")
    n_days = x.shape[1]
    mean = x.mean(axis=1)
    std = _std(x)
    p25, median, p75 = np.percentile(x, [25, 50, 75], axis=1)
    cv = np.divide(std, mean, out=np.zeros_like(std), where=mean > 0)
    return pd.DataFrame(
        {
            "lvl_mean": mean,
            "lvl_median": median,
            "lvl_std": std,
            "lvl_iqr": p75 - p25,
            "lvl_cv": cv,
            "lvl_vol_7d": _rolling_std(x, min(7, n_days)).mean(axis=1),
            "lvl_vol_30d": _std(_rolling_mean(x, min(30, n_days))),
        },
        index=chunk.index,
    )


def _std(x: np.ndarray) -> np.ndarray:
    if x.shape[1] < 2:
        return np.zeros(x.shape[0])
    return x.std(axis=1, ddof=1)


def _window_sums(x: np.ndarray, window: int) -> np.ndarray:
    total = np.cumsum(np.pad(x, ((0, 0), (1, 0))), axis=1)
    return total[:, window:] - total[:, :-window]


def _rolling_mean(x: np.ndarray, window: int) -> np.ndarray:
    return _window_sums(x, window) / window


def _rolling_std(x: np.ndarray, window: int) -> np.ndarray:
    if window < 2:
        return np.zeros_like(x)
    sums = _window_sums(x, window)
    squares = _window_sums(x ** 2, window)
    variance = (squares - sums ** 2 / window) / (window - 1)
    return np.sqrt(np.clip(variance, 0, None))
