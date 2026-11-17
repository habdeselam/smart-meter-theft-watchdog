from __future__ import annotations

import numpy as np
import pandas as pd


# Owner: Student B · due Day 3 · used by: every model, so all results are comparable.
def evaluate(
    y_true: np.ndarray | pd.Series,
    y_proba: np.ndarray | pd.Series,
    threshold: float = 0.5,
) -> dict[str, float]:
    """Score one model's theft probabilities against the true labels.

    Input:
        `y_true`:    true labels, 0 = honest, 1 = theft.
        `y_proba`:   the model's probability of theft for the same customers.
        `threshold`: probability above which a customer counts as "theft".
                     Choose it on the validation set, never on the test set.

    Output, a dict with:
        "pr_auc"      area under the precision-recall curve (MAIN metric)
        "f1"          F1 score at `threshold`
        "roc_auc"     area under the ROC curve
        "top100_hits" share of the 100 highest-probability customers who are
                      real thieves, i.e. the audit hit rate if inspectors
                      visited only those 100

    Never report accuracy: a model that calls everyone honest scores 91.5%.
    Only F1 depends on `threshold`; the other three use the probabilities.
    """
    raise NotImplementedError("Student B: write evaluate() by Day 3")
