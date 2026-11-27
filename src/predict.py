from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.features import build_features
from src.preprocessing import clean

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "random_forest.joblib"


@lru_cache(maxsize=1)
def load_model() -> dict:
    """The saved model bundle: the model, its feature order, its F1 threshold and risk cut-offs."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} not found: run notebooks/10_final_model.ipynb once to train and save it.")
    return joblib.load(MODEL_PATH)


# Owner: Nefsi Abdelouahab (draft: kept only if the tuned Random Forest wins on Day 8) · used by: the app pages.
def predict(df: pd.DataFrame) -> pd.Series:
    """Theft probability for each meter, using the winning model.

    Input:
        Raw readings in data.csv format (`CONS_NO`, optional `FLAG`, one
        column per day): one uploaded meter, or many.

    Output:
        A Series indexed by `CONS_NO`: probability of theft, from 0 to 1.
        `FLAG` is ignored even if present.

    Steps: clean() -> build_features() -> the saved model's predict_proba.
    The model is the tuned Random Forest of notebook 04, trained and saved by
    notebooks/10_final_model.ipynb. A Random Forest needs no scaling, so
    nothing else is saved with it. Meters that are all zeros after clean()
    still get a probability, but no model can tell them apart: check
    is_active() before trusting their score.

    Every app page calls only this function, so it doesn't matter whose model
    won: the pages never change.
    """
    bundle = load_model()
    features = build_features(clean(df))[bundle["features"]]
    probability = bundle["model"].predict_proba(features)[:, 1]
    return pd.Series(probability, index=features.index, name="theft_probability")
