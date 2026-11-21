from __future__ import annotations

import pandas as pd


# Owner: Student A · due Day 5 · combined with features_consumption_drop() in build_features().
def features_level(days: pd.DataFrame) -> pd.DataFrame:
    """Level and volatility features: how much a customer uses, and how steadily.

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted.

    Output:
        One row per customer (same index), about 5 columns, for example: mean,
        median, standard deviation, IQR, 7- and 30-day rolling volatility.

    Name every column with the prefix "lvl_" (e.g. "lvl_mean") so it never
    clashes with Student B's "drop_" columns when the two tables are joined.
    Must work the same on one customer as on 42,372.
    """
    raise NotImplementedError("Student A: write features_level() by Day 5")
