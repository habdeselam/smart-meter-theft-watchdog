from __future__ import annotations

import pandas as pd


# Owner: whoever's model wins on Day 8 · due Day 8 · used by: both app pages.
def predict(df: pd.DataFrame) -> pd.Series:
    """Theft probability for each meter, using the winning model.

    Input:
        Raw readings in data.csv format (`CONS_NO`, optional `FLAG`, one
        column per day): one uploaded meter, or many.

    Output:
        A Series indexed by `CONS_NO`: probability of theft, from 0 to 1.
        `FLAG` is ignored even if present.

    Steps: clean() -> build_features() -> the saved model's predict_proba.
    Save the scaler TOGETHER with the model (one scikit-learn Pipeline), so
    new meters get exactly the same scaling as the training data. kNN and
    Label Spreading give wrong results without it.

    Both app pages call only this function, so it doesn't matter whose model
    won: the pages never change.
    """
    raise NotImplementedError("Day 8 winner: write predict()")
