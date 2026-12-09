"""Unit and integration tests for the classical Smart Meter Theft Watchdog ML pipeline."""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.utils import build_synthetic_meter_df
from src.conformal import MondrianConformalClassifier
from src.features_v2 import align_and_clean_v2
from src.features_v3 import FEATURE_V3_COLUMNS, build_features_v3
from src.forensics import analyze_meter_full
from src.features_v4 import FEATURE_V4_COLUMNS, align_grid_vector, build_features_v4, fit_grid_reference
from src.minirocket_classical import ClassicalMiniRocketTransformer
from src.monitoring import detect_batch_drift, optimize_audit_roi
from src.predict import get_model_metadata, predict_from_features_v3
from src.preprocessing import clean, is_active


def _shuffled_synthetic_df() -> pd.DataFrame:
    """Create 2 synthetic wide-format meters (1 active, 1 empty/inactive) with lex-sorted date columns."""
    m1 = build_synthetic_meter_df(
        baseline_kwh=18.0,
        summer_boost=1.4,
        drop_days=180,
        recovery_ratio=0.15,
        noise_pct=0.25,
        cons_no="SYNTH_TEST_ACTIVE",
        seed=7,
    )
    # Deliberately inject a negative reading and an extreme spike to verify cleaning invariants
    date_cols = [c for c in m1.columns if c != "CONS_NO"]
    m1.loc[0, date_cols[10]] = -5.0
    m1.loc[0, date_cols[25]] = 9999.0
    m1.loc[0, date_cols[30]] = np.nan

    m2 = m1.copy()
    m2.loc[0, "CONS_NO"] = "SYNTH_TEST_ZERO"
    for c in date_cols:
        m2.loc[0, c] = 0.0

    combined = pd.concat([m1, m2], ignore_index=True)
    # Shuffle column order lexicographically like raw SGCC data.csv
    shuffled_cols = ["CONS_NO"] + sorted(date_cols)
    return combined[shuffled_cols]


def test_preprocessing_and_alignment_invariants() -> None:
    raw = _shuffled_synthetic_df()
    cleaned_v1 = clean(raw)
    raw_days, cleaned_v2 = align_and_clean_v2(raw)

    assert cleaned_v1.shape == cleaned_v2.shape
    assert list(cleaned_v2.columns) == sorted(cleaned_v2.columns)
    assert (cleaned_v2.columns == pd.date_range("2014-01-01", periods=1035, freq="D")).all()
    assert not cleaned_v2.isna().any().any()
    assert (cleaned_v2 >= 0.0).all().all()
    # Extreme 9999 kWh spike should be capped well below 9999
    assert float(cleaned_v2.iloc[0].max()) < 500.0
    assert raw_days.shape == cleaned_v2.shape

    active_flags = is_active(cleaned_v2)
    assert bool(active_flags.loc["SYNTH_TEST_ACTIVE"]) is True
    assert bool(active_flags.loc["SYNTH_TEST_ZERO"]) is False


def test_features_v3_and_predict_invariants() -> None:
    raw = _shuffled_synthetic_df()
    feats = build_features_v3(raw)

    assert list(feats.columns) == list(FEATURE_V3_COLUMNS)
    assert feats.shape == (2, 54)
    assert np.isfinite(feats.to_numpy(dtype=np.float64)).all()

    probs = predict_from_features_v3(feats)
    assert list(probs.index) == ["SYNTH_TEST_ACTIVE", "SYNTH_TEST_ZERO"]
    assert ((probs >= 0.0) & (probs <= 1.0)).all()

    meta = get_model_metadata()
    assert "risk_cutoffs" in meta
    assert float(meta["risk_cutoffs"]["High"]) > float(meta["risk_cutoffs"]["Watchlist"])
    assert meta.get("n_model_features") == 63
    assert meta.get("paradigm") == "Semi-Supervised Learning"


def test_forensics_full_payload_and_inactive_guard() -> None:
    raw = _shuffled_synthetic_df()

    active_res = analyze_meter_full(raw.iloc[[0]])
    required_keys = {
        "cons_no",
        "active",
        "predicted_probability",
        "risk_tier",
        "tamper_impact",
        "explanation",
        "nearest_twins",
        "consensus",
        "archetype",
        "conformal",
        "counterfactual",
    }
    assert required_keys.issubset(active_res.keys())
    assert active_res["active"] is True
    assert 0.0 <= float(active_res["predicted_probability"]) <= 1.0
    assert active_res["risk_tier"] in {"High", "Watchlist", "Low"}
    assert len(active_res["explanation"]["drivers"]) > 0
    assert len(active_res["nearest_twins"]["nearest_thieves"]) > 0
    assert set(active_res["consensus"].keys()) == {
        "primary_ssl",
        "graph_ssl",
        "unsupervised_iforest",
        "novel_anomaly_alert",
        "agreement",
    }
    assert "supervised_v2" not in active_res["consensus"]
    assert "knn_neighbor" not in active_res["consensus"]

    inactive_res = analyze_meter_full(raw.iloc[[1]])
    assert inactive_res["active"] is False
    assert inactive_res["predicted_probability"] is None
    assert inactive_res["risk_tier"] == "Not scorable"


def test_mondrian_conformal_and_monitoring() -> None:
    rng = np.random.default_rng(123)
    y_val = np.array([0] * 180 + [1] * 20)
    p_val = np.concatenate([rng.uniform(0.02, 0.25, size=180), rng.uniform(0.55, 0.95, size=20)])
    conf = MondrianConformalClassifier(default_alpha=0.10).fit(y_val, p_val)

    high_res = conf.predict_one(0.92, alpha=0.10)
    assert "Theft" in high_res["prediction_set"]
    assert 0.0 < float(high_res["p_value_honest"]) <= 1.0
    assert 0.0 < float(high_res["p_value_theft"]) <= 1.0

    roi = optimize_audit_roi(np.sort(p_val)[::-1], max_budget=150)
    assert roi["optimal_k"] >= 1
    assert len(roi["curve"]) > 0

    raw = _shuffled_synthetic_df().iloc[[0]]
    feats = build_features_v3(raw)
    drift = detect_batch_drift(pd.concat([feats] * 10, ignore_index=True))
    assert "overall_status" in drift
    assert "drifted_features" in drift
    assert len(drift["drifted_features"]) > 0


def test_v4_grid_residuals_and_minirocket_parity() -> None:
    import io
    import joblib

    raw = _shuffled_synthetic_df()
    # Fit grid reference strictly on active row(s)
    active_raw = raw.iloc[[0]]
    grid_ref = fit_grid_reference(raw_train_active_df=active_raw)
    assert "grid_daily_median" in grid_ref
    assert len(grid_ref["grid_daily_median"]) == 1035
    assert grid_ref["n_reference_meters"] == 1

    feats_v4 = build_features_v4(raw, grid_ref=grid_ref)
    assert list(feats_v4.columns) == list(FEATURE_V4_COLUMNS)
    assert feats_v4.shape == (2, 68)
    assert np.isfinite(feats_v4.to_numpy(dtype=np.float64)).all()

    _, clean_days = align_and_clean_v2(raw)
    grid_vec = align_grid_vector(pd.DatetimeIndex(clean_days.columns), grid_ref)
    mr = ClassicalMiniRocketTransformer(fit_sample_size=2, chunk_size=1, random_state=42)
    mr.fit(clean_days.to_numpy(dtype=np.float32), grid_vec=grid_vec)
    Z = mr.transform(clean_days.to_numpy(dtype=np.float32), grid_vec=grid_vec)
    assert Z.shape == (2, 1008)
    assert np.isfinite(Z).all()

    z0 = mr.transform_single(clean_days.iloc[0].to_numpy(dtype=np.float32), grid_vec=grid_vec)
    assert float(np.max(np.abs(Z[0] - z0))) <= 1e-6

    buf = io.BytesIO()
    joblib.dump(mr, buf)
    buf.seek(0)
    mr_rt = joblib.load(buf)
    z0_rt = mr_rt.transform_single(clean_days.iloc[0].to_numpy(dtype=np.float32), grid_vec=grid_vec)
    assert float(np.max(np.abs(z0 - z0_rt))) <= 1e-6
