from __future__ import annotations

import pandas as pd

CHUNK_SIZE = 5000


# Owner: Student A · due Day 3 · used by: everyone, and by the app on ONE uploaded meter.
def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Turn raw readings (data.csv format) into a clean daily matrix.

    Input:
        Raw DataFrame with `CONS_NO`, optionally `FLAG` (app uploads may not
        have it), then one column per day named like "2014/1/1".

    Output:
        - Index: `CONS_NO`, same customers as the input.
        - Columns: ONLY the daily readings, renamed to dates and sorted
          oldest -> newest. In data.csv they are sorted as text
          ("2014/1/1", "2014/1/10", ...), which breaks every time-based feature.
        - No missing values (25.6% of the raw readings are missing).
        - Negative readings and extreme spikes handled.
        - `FLAG` is dropped on purpose, so no feature can accidentally see the
          label. Get labels with: df.set_index("CONS_NO")["FLAG"].

    Rule: anything computed from the data (spike caps, scaling) must use each
    customer's OWN readings only, never statistics across all customers. Two
    reasons: cross-customer statistics leak test data into training, and the
    app calls clean() on a single meter, where they don't exist.

    Steps (decided in notebooks/01_eda_and_cleaning.ipynb, Part 8):
        1. Dates as columns, sorted, reindexed to the full calendar
           (2016-09-18 is absent from data.csv and becomes a gap).
        2. Negative readings become gaps.
        3. Each customer is capped at their robust mean + 3 std, where the mean
           and std ignore their top 1% readings.
        4. Gaps between two real readings are linearly interpolated.
        5. Gaps with no reading on one side (late starts, trailing gaps) get
           the customer's median.
        6. A customer with no reading at all gets 0 everywhere.
        Zeros are real readings and are kept. No scaling.
    """
    days = df.set_index("CONS_NO").drop(columns="FLAG", errors="ignore")
    days.columns = pd.to_datetime(days.columns, format="%Y/%m/%d")
    days = days.sort_index(axis=1)
    calendar = pd.date_range(days.columns.min(), days.columns.max(), freq="D")
    days = days.reindex(columns=calendar).astype("float64")

    for start in range(0, len(days), CHUNK_SIZE):
        chunk = days.iloc[start:start + CHUNK_SIZE]
        days.iloc[start:start + CHUNK_SIZE] = _clean_chunk(chunk).to_numpy()
    return days


# Owner: Student A · used by: both students' training notebooks, and the app's all-zero rule.
def is_active(days: pd.DataFrame) -> pd.Series:
    """True for customers with at least one reading above 0 after clean().

    Input:
        The output of clean().

    Output:
        A boolean Series with the same index.

    The 2,759 inactive customers are rows of zeros after clean(): identical,
    so no model can separate their thieves from their honest customers (1.74%
    thieves). Both students train and evaluate only on active customers, so
    every score is computed on the same population. make_split() is left
    unchanged: filter its parts with this mask.
    """
    return days.gt(0).any(axis=1)


def _clean_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    chunk = chunk.where(chunk >= 0)

    p99 = chunk.quantile(0.99, axis=1)
    trimmed = chunk.where(chunk.le(p99, axis=0))
    cap = trimmed.mean(axis=1) + 3 * trimmed.std(axis=1)
    chunk = chunk.clip(upper=cap, axis=0)

    median = chunk.median(axis=1)
    chunk = chunk.interpolate(axis=1, limit_area="inside")
    chunk = chunk.mask(chunk.isna(), median, axis=0)
    return chunk.fillna(0)
