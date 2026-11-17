from __future__ import annotations

import pandas as pd


# Owner: Student B · due Day 3 · used by: both students' training notebooks.
def make_split(
    labels: pd.Series,
    seed: int = 42,
    test_size: float = 0.20,
    val_size: float = 0.10,
    labelled_fraction: float = 0.10,
) -> pd.Series:
    """Decide which customers go to test, validation, and labelled/unlabelled training.

    Input:
        `labels`: the `FLAG` column (0 = honest, 1 = theft), indexed by `CONS_NO`.

    Output:
        A Series with the same index as `labels`, each value one of:
            "test"        20%, labels kept, CLOSED until Day 8, used once
            "val"         10%, labels kept, for tuning and choosing the model
            "labelled"    10% of the remaining training customers, labels kept
            "unlabelled"  90% of the remaining training customers, label hidden

    Requirements:
        - Same theft ratio (about 8.53%) in every part (stratified).
        - Same `seed` -> exactly the same split, so A and B always train and
          score on the same customers.

    For semi-supervised training, unlabelled customers get the label -1
    (scikit-learn's convention for "unknown").
    """
    raise NotImplementedError("Student B: write make_split() by Day 3")
