"""Production inference for the validated winning theft-detection model."""
from __future__ import annotations

import functools
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer

from src.features import FEATURE_COLUMNS, build_features
from src.preprocessing import clean

_ROOT = Path(__file__).resolve().parent.parent
_MODELS_DIR = _ROOT / "models"
_JOBLIB_PATH = _MODELS_DIR / "winning_model.joblib"
_NPZ_PATH = _MODELS_DIR / "winning_model_data.npz"
_META_PATH = _MODELS_DIR / "winning_model_meta.json"


@functools.lru_cache(maxsize=1)
def _load_model():
    """Load the saved sklearn Pipeline, or deterministically refit across sklearn versions."""
    if _META_PATH.exists() and _JOBLIB_PATH.exists():
        meta = json.loads(_META_PATH.read_text(encoding="utf-8"))
        if meta.get("sklearn_version") == sklearn.__version__:
            return joblib.load(_JOBLIB_PATH)

    if not _NPZ_PATH.exists():
        if _JOBLIB_PATH.exists():
            return joblib.load(_JOBLIB_PATH)
        raise FileNotFoundError(
            f"Neither {_NPZ_PATH} nor {_JOBLIB_PATH} found. Train and save the winning model first."
        )

    data = np.load(_NPZ_PATH, allow_pickle=False)
    pipe = make_pipeline(
        PowerTransformer(),
        KNeighborsClassifier(n_neighbors=150, weights="distance"),
    )
    pipe.fit(data["X_train"], data["y_train"])
    return pipe


def predict(df: pd.DataFrame) -> pd.Series:
    """Theft probability for each meter, using the winning model.

    Input: Raw readings in data.csv format (`CONS_NO`, optional `FLAG`, one column per day).
    Output: A Series indexed by `CONS_NO`: probability of theft, from 0 to 1. `FLAG` is ignored even if present.
    """
    if df is None or len(df) == 0:
        return pd.Series(dtype=float, name="theft_probability")

    raw = df.copy()
    if "FLAG" in raw.columns:
        raw = raw.drop(columns=["FLAG"])

    cleaned = clean(raw)
    if len(cleaned) == 0:
        return pd.Series(dtype=float, index=cleaned.index, name="theft_probability")

    features = build_features(cleaned)[list(FEATURE_COLUMNS)]
    X = features.to_numpy(dtype=float)

    model = _load_model()
    proba = model.predict_proba(X)[:, 1]
    return pd.Series(proba, index=features.index, name="theft_probability")
