from __future__ import annotations

import pandas as pd
from sklearn.model_selection import train_test_split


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
    # 1. Stratified split for test set (test_size of total)
    train_val_idx, test_idx = train_test_split(
        labels.index,
        test_size=test_size,
        random_state=seed,
        stratify=labels,
    )

    # 2. Stratified split for validation set (val_size of total)
    relative_val_size = val_size / (1.0 - test_size)
    train_idx, val_idx = train_test_split(
        train_val_idx,
        test_size=relative_val_size,
        random_state=seed,
        stratify=labels.loc[train_val_idx],
    )

    # 3. Stratified split within training: labelled vs unlabelled
    train_unlabelled_idx, train_labelled_idx = train_test_split(
        train_idx,
        test_size=labelled_fraction,
        random_state=seed,
        stratify=labels.loc[train_idx],
    )

    # Build final Series matching input index
    split_series = pd.Series(index=labels.index, dtype="object")
    split_series.loc[test_idx] = "test"
    split_series.loc[val_idx] = "val"
    split_series.loc[train_labelled_idx] = "labelled"
    split_series.loc[train_unlabelled_idx] = "unlabelled"

    return split_series
