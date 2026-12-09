"""Production inference for the validated Semi-Supervised theft-detection model (`model_v3_bundle.joblib`)."""
from __future__ import annotations

import functools
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.features_v3 import FEATURE_V3_COLUMNS, build_features_v3

_ROOT = Path(__file__).resolve().parent.parent
_MODELS_DIR = _ROOT / "models"
_V3_BUNDLE_PATH = _MODELS_DIR / "model_v3_bundle.joblib"
_V3_META_PATH = _MODELS_DIR / "model_v3_meta.json"


@functools.lru_cache(maxsize=1)
def _load_v3_bundle() -> dict[str, object]:
    if not _V3_BUNDLE_PATH.exists():
        raise FileNotFoundError(
            f"SSL production bundle not found at {_V3_BUNDLE_PATH}. Run `python -m src.train_v3` first."
        )
    return joblib.load(_V3_BUNDLE_PATH)


def get_model_metadata() -> dict[str, object]:
    """Return active Semi-Supervised production model metadata."""
    if _V3_META_PATH.exists():
        return json.loads(_V3_META_PATH.read_text(encoding="utf-8"))
    bundle = _load_v3_bundle()
    return {
        "version": bundle.get("version", "3.0-ssl"),
        "paradigm": bundle.get("paradigm", "Semi-Supervised Learning"),
        "model_name": bundle.get("model_name", "v3_conformal_ssl_stack_63feat"),
        "settings": bundle.get("settings", ""),
        "n_base_features": len(FEATURE_V3_COLUMNS),
        "n_model_features": int(bundle.get("n_model_features", 63)),
        "risk_cutoffs": bundle["risk_cutoffs"],
        "val_metrics": bundle.get("val_metrics", {}),
        "test_metrics": bundle.get("test_metrics", {}),
    }


def _predict_from_bundle(features_df: pd.DataFrame, bundle: dict[str, object], base_cols: tuple[str, ...]) -> pd.Series:
    X_base = np.nan_to_num(
        features_df[list(base_cols)].to_numpy(dtype=np.float64),
        nan=0.0,
        posinf=0.0,
        neginf=0.0,
    )
    n_cols = int(bundle["n_model_features"])
    if n_cols <= len(base_cols):
        X_in = X_base[:, :n_cols]
    else:
        X_ext = bundle["unsup_featurizer"].transform(X_base)
        X_in = X_ext[:, :n_cols]

    proba = bundle["model"].predict_proba(X_in)[:, 1]
    proba = np.clip(np.nan_to_num(proba, nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    return pd.Series(proba, index=features_df.index, name="theft_probability")


def predict_from_features_v3(features_54: pd.DataFrame) -> pd.Series:
    """Fast-path SSL inference directly from precomputed 54-column `build_features_v3()` output."""
    if features_54 is None or len(features_54) == 0:
        idx = pd.Index([], name="CONS_NO") if features_54 is None else features_54.index
        return pd.Series(dtype=float, index=idx, name="theft_probability")

    bundle_v3 = _load_v3_bundle()
    return _predict_from_bundle(features_54, bundle_v3, FEATURE_V3_COLUMNS)


def predict(df: pd.DataFrame) -> pd.Series:
    """Theft probability for each meter using the deployed Semi-Supervised model.

    Input: Raw readings in data.csv format (`CONS_NO`, optional `FLAG`, one column per day).
    Output: A Series indexed by `CONS_NO`: probability of theft, from 0 to 1. `FLAG` is ignored even if present.
    """
    if df is None or len(df) == 0:
        return pd.Series(dtype=float, name="theft_probability")

    raw = df.copy()
    if "FLAG" in raw.columns:
        raw = raw.drop(columns=["FLAG"])

    features_54 = build_features_v3(raw)
    return predict_from_features_v3(features_54)
