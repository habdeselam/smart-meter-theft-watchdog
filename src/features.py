from __future__ import annotations

import pandas as pd


# Owner: both students, together · due Day 5 · used by: all models and predict().
def build_features(days: pd.DataFrame) -> pd.DataFrame:
    """The full feature table: Student A's and Student B's features side by side.

    Input:
        The output of clean(): index `CONS_NO`, one column per day, sorted.

    Output:
        One row per customer (same index), with all "lvl_" columns from
        features_level() followed by all "drop_" columns from features_consumption_drop().
        No missing values: if a feature can't be computed for a customer,
        decide together how to fill it.

    This is the only feature function the models and the app call, so both
    of us always train and predict on exactly the same columns.
    """
    raise NotImplementedError("Together: write build_features() on Day 5")
