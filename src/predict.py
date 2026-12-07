"""Production inference for the validated theft-detection model (v2 with v1 fallback)."""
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
from src.features_v2 import FEATURE_V2_COLUMNS, build_features_v2
from src.preprocessing import clean

_ROOT = Path(__file__).resolve().parent.parent
_MODELS_DIR = _ROOT / "models"
_V2_BUNDLE_PATH = _MODELS_DIR / "model_v2_bundle.joblib"
_V2_META_PATH = _MODELS_DIR / "model_v2_meta.json"
_JOBLIB_PATH = _MODELS_DIR / "winning_model.joblib"
_NPZ_PATH = _MODELS_DIR / "winning_model_data.npz"
_META_PATH = _MODELS_DIR / "winning_model_meta.json"


@functools.lru_cache(maxsize=1)
def _load_v2_bundle() -> dict[str, object] | None:
    """Load the v2 classical-ML bundle if present."""
    if _V2_BUNDLE_PATH.exists():
        return joblib.load(_V2_BUNDLE_PATH)
    return None


@functools.lru_cache(maxsize=1)
def _load_v1_model():
    """Load the archived v1 sklearn Pipeline, or deterministically refit across sklearn versions."""
    if _META_PATH.exists() and _JOBLIB_PATH.exists():
        meta = json.loads(_META_PATH.read_text(encoding="utf-8"))
        if meta.get("sklearn_version") == sklearn.__version__:
            return joblib.load(_JOBLIB_PATH)

    if not _NPZ_PATH.exists():
        if _JOBLIB_PATH.exists():
            return joblib.load(_JOBLIB_PATH)
        raise FileNotFoundError(
            f"No model artifacts found in {_MODELS_DIR}. Train and save a model first."
        )

    data = np.load(_NPZ_PATH, allow_pickle=False)
    pipe = make_pipeline(
        PowerTransformer(),
        KNeighborsClassifier(n_neighbors=150, weights="distance"),
    )
    pipe.fit(data["X_train"], data["y_train"])
    return pipe


def get_model_metadata() -> dict[str, object]:
    """Return active production model metadata (prefers v2, falls back cleanly to v1)."""
    if _V2_META_PATH.exists():
        return json.loads(_V2_META_PATH.read_text(encoding="utf-8"))
    if _META_PATH.exists():
        meta = json.loads(_META_PATH.read_text(encoding="utf-8"))
        meta.setdefault("version", "1.0")
        return meta
    return {
        "version": "1.0",
        "model_name": "k-NN, tuned",
        "settings": "PowerTransformer, k=150, weights=distance",
        "risk_cutoffs": {"High": 0.1724, "Watchlist": 0.1448},
    }


def predict_from_features_v2(features_36: pd.DataFrame) -> pd.Series:
    """Fast-path inference directly from precomputed 36-column `build_features_v2()` output."""
    if features_36 is None or len(features_36) == 0:
        idx = pd.Index([], name="CONS_NO") if features_36 is None else features_36.index
        return pd.Series(dtype=float, index=idx, name="theft_probability")

    bundle = _load_v2_bundle()
    if bundle is None:
        v1_model = _load_v1_model()
        X_13 = features_36[list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)
        proba = v1_model.predict_proba(X_13)[:, 1]
        return pd.Series(np.clip(proba, 0.0, 1.0), index=features_36.index, name="theft_probability")

    X_36 = np.nan_to_num(
        features_36[list(FEATURE_V2_COLUMNS)].to_numpy(dtype=np.float64),
        nan=0.0,
        posinf=0.0,
        neginf=0.0,
    )
    n_cols = int(bundle["n_model_features"])
    if n_cols <= len(FEATURE_V2_COLUMNS):
        X_in = X_36[:, :n_cols]
    else:
        X_45 = bundle["unsup_featurizer"].transform(X_36)
        X_in = X_45[:, :n_cols]

    proba = bundle["model"].predict_proba(X_in)[:, 1]
    proba = np.clip(np.nan_to_num(proba, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    return pd.Series(proba, index=features_36.index, name="theft_probability")


def predict(df: pd.DataFrame) -> pd.Series:
    """Theft probability for each meter, using the active winning model (v2 when present).

    Input: Raw readings in data.csv format (`CONS_NO`, optional `FLAG`, one column per day).
    Output: A Series indexed by `CONS_NO`: probability of theft, from 0 to 1. `FLAG` is ignored even if present.
    """
    if df is None or len(df) == 0:
        return pd.Series(dtype=float, name="theft_probability")

    raw = df.copy()
    if "FLAG" in raw.columns:
        raw = raw.drop(columns=["FLAG"])

    bundle = _load_v2_bundle()
    if bundle is not None:
        features_36 = build_features_v2(raw)
        return predict_from_features_v2(features_36)

    cleaned = clean(raw)
    if len(cleaned) == 0:
        return pd.Series(dtype=float, index=cleaned.index, name="theft_probability")

    features = build_features(cleaned)[list(FEATURE_COLUMNS)]
    X = features.to_numpy(dtype=float)

    model = _load_v1_model()
    proba = model.predict_proba(X)[:, 1]
    return pd.Series(np.clip(proba, 0.0, 1.0), index=features.index, name="theft_probability")
