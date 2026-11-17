from __future__ import annotations

import pandas as pd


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
    """
    raise NotImplementedError("Student A: write clean() by Day 3")
