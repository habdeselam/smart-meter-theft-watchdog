from __future__ import annotations

import pandas as pd


# Owner: Student B · due Day 5 · combined with features_level() in build_features().
def features_drop(days: pd.DataFrame) -> pd.DataFrame:
    """Drop, recovery and seasonality features: the "vacation filter".

    The goal is to tell a bypass (consumption drops and stays low for months)
    from a vacation (a short dip that comes back to normal).

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted.

    Output:
        One row per customer (same index), about 5 columns, for example: drop
        persistence, longest low-consumption run, recovery index, zero-day
        ratio, summer/winter ratio.

    Name every column with the prefix "drop_" (e.g. "drop_recovery_index") so
    it never clashes with Student A's "lvl_" columns when the tables are joined.
    Must work the same on one customer as on 42,372.
    """
    raise NotImplementedError("Student B: write features_drop() by Day 5")
