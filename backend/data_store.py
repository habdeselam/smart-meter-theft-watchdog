"""Cached data store and chart-ready series builders for the FastAPI backend."""
from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.utils import longest_low_run, measured_days, meter_quality, monthly_profile, observations, risk_level
from src.features_v2 import align_and_clean_v2
from src.features_v3 import FEATURE_V3_COLUMNS
from src.forensics import _load_bundle
from src.predict import get_model_metadata, predict_from_features_v3

ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = ROOT / "data" / "raw" / "data.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
FEATURES_V3_PATH = ROOT / "data" / "processed" / "features_v3.csv"
RESULTS_DIR = ROOT / "report" / "results"


def _safe_float(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    f = float(val)
    return f if np.isfinite(f) else None


def _df_records_clean(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert DataFrame to JSON-safe list of dicts (NaN/Inf -> None)."""
    clean_df = df.replace([np.inf, -np.inf], np.nan)
    records = clean_df.to_dict(orient="records")
    out: list[dict[str, Any]] = []
    for row in records:
        fixed: dict[str, Any] = {}
        for k, v in row.items():
            if pd.isna(v):
                fixed[k] = None
            elif isinstance(v, (np.integer,)):
                fixed[k] = int(v)
            elif isinstance(v, (np.floating, float)):
                fixed[k] = float(v) if np.isfinite(v) else None
            elif isinstance(v, (np.bool_, bool)):
                fixed[k] = bool(v)
            else:
                fixed[k] = v
        out.append(fixed)
    return out


class GridDataStore:
    """In-memory index and precomputed inference cache over the 42,372-meter SGCC dataset."""

    def __init__(self) -> None:
        self.meta = get_model_metadata()
        self.bundle = _load_bundle()
        self.cutoffs: dict[str, float] = {
            "High": float(self.meta["risk_cutoffs"]["High"]),
            "Watchlist": float(self.meta["risk_cutoffs"]["Watchlist"]),
        }

        self.split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
        self.split_df.index = self.split_df.index.astype(str)

        self.features_v3 = pd.read_csv(FEATURES_V3_PATH, index_col="CONS_NO")
        self.features_v3.index = self.features_v3.index.astype(str)
        self.features_v3 = self.features_v3.reindex(self.split_df.index)

        self.labels = (
            pd.read_csv(RAW_DATA_PATH, usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
            .reindex(self.split_df.index)
            .astype(int)
        )

        self.all_ids = self.split_df.index.to_numpy(dtype=str)
        self.active_mask = self.split_df["active"].astype(bool)

        # Precompute probabilities on active `val` (3,995) & active `unlabelled` (24,988)
        self.val_active_ids = self.split_df.index[self.split_df["split"].eq("val") & self.active_mask].tolist()
        self.val_probs = predict_from_features_v3(
            self.features_v3.loc[self.val_active_ids, list(FEATURE_V3_COLUMNS)]
        )

        self.unlab_active_ids = self.split_df.index[self.split_df["split"].eq("unlabelled") & self.active_mask].tolist()
        unlab_feats_df = self.features_v3.loc[self.unlab_active_ids, list(FEATURE_V3_COLUMNS)]
        self.unlab_probs = predict_from_features_v3(unlab_feats_df)
        self.unlab_iforest_pct = pd.Series(
            self.bundle["unsup_featurizer"].iforest_percentile(unlab_feats_df.to_numpy(dtype=np.float64)),
            index=self.unlab_active_ids,
            dtype=float,
        )

        self.showcase_meters = self._pick_showcase_meters()
        self._raw_indexed: pd.DataFrame | None = None

    def get_raw_indexed(self) -> pd.DataFrame:
        """Lazy-load full 42,372 x 1,036 raw CSV indexed by CONS_NO."""
        if self._raw_indexed is None:
            raw = pd.read_csv(RAW_DATA_PATH)
            raw["CONS_NO"] = raw["CONS_NO"].astype(str)
            self._raw_indexed = raw.set_index("CONS_NO")
        return self._raw_indexed

    def get_raw_row_df(self, cons_no: str) -> pd.DataFrame:
        cid = str(cons_no).strip()
        raw_idx = self.get_raw_indexed()
        if cid not in raw_idx.index:
            raise KeyError(f"Meter `{cid}` not found in dataset.")
        row = raw_idx.loc[[cid]].copy()
        row.insert(0, "CONS_NO", row.index.astype(str))
        return row.reset_index(drop=True)

    def _pick_showcase_meters(self) -> list[dict[str, Any]]:
        val_feats = self.features_v3.loc[self.val_active_ids]
        val_flags = self.labels.loc[self.val_active_ids]
        val_probs = self.val_probs

        thief_ids = val_flags.index[val_flags.eq(1)]
        honest_ids = val_flags.index[val_flags.eq(0)]

        # 1. High-risk thief
        thief_ranked = val_probs.loc[thief_ids].sort_values(ascending=False)
        high_thief_id = str(thief_ranked.index[0])

        # 2. Seasonal tamper thief (different ID, high risk + strong summer/winter skew)
        seasonal_pool = [cid for cid in thief_ranked.head(60).index if str(cid) != high_thief_id]
        if seasonal_pool:
            sw = np.abs(np.log2(np.clip(val_feats.loc[seasonal_pool, "drop_summer_winter_ratio"], 0.05, 20.0)))
            seasonal_id = str(sw.idxmax())
        else:
            seasonal_id = high_thief_id

        # 3. Vacation-like honest meter (low score despite >=14d low run that recovers)
        vac_mask = (
            (val_feats.loc[honest_ids, "drop_longest_low_run"] >= 14.0)
            & (val_feats.loc[honest_ids, "drop_recovery_index"].between(0.80, 1.20))
            & (val_probs.loc[honest_ids] < self.cutoffs["Watchlist"])
        )
        vac_ids = honest_ids[vac_mask.to_numpy()]
        vac_id = str(val_probs.loc[vac_ids].idxmin()) if len(vac_ids) > 0 else str(val_probs.loc[honest_ids].idxmin())

        # 4. Steady honest baseline
        steady_mask = (
            (val_feats.loc[honest_ids, "drop_longest_low_run"] == 0.0)
            & (val_feats.loc[honest_ids, "lvl_mean"] >= 4.0)
            & (val_probs.loc[honest_ids] < 0.08)
        )
        steady_ids = [str(cid) for cid in honest_ids[steady_mask.to_numpy()] if str(cid) != vac_id]
        steady_id = steady_ids[0] if steady_ids else str(val_probs.loc[honest_ids].idxmin())

        items = [
            ("high_risk_thief", "High-Risk Bypass", high_thief_id, "Confirmed thief with prolonged drop pattern"),
            ("seasonal_tamper", "Seasonal / AC Tamper", seasonal_id, "Confirmed thief with sharp seasonal distortion"),
            ("vacation_honest", "Vacationing Household", vac_id, "Honest meter with 14+ day low run that recovered"),
            ("steady_honest", "Steady Honest Meter", steady_id, "Consistent baseline household profile"),
        ]
        out: list[dict[str, Any]] = []
        for key, label, cid, desc in items:
            p = float(val_probs.loc[cid])
            out.append({
                "key": key,
                "label": label,
                "cons_no": cid,
                "description": desc,
                "probability": round(p, 4),
                "risk_tier": self.classify_tier(p),
                "flag": int(val_flags.loc[cid]),
                "lvl_mean": round(float(val_feats.loc[cid, "lvl_mean"]), 2),
                "drop_longest_low_run": int(round(float(val_feats.loc[cid, "drop_longest_low_run"]))),
                "drop_recovery_index": round(float(val_feats.loc[cid, "drop_recovery_index"]), 2),
            })
        return out

    def classify_tier(self, probability: float) -> str:
        if probability >= self.cutoffs["High"]:
            return "High"
        if probability >= self.cutoffs["Watchlist"]:
            return "Watchlist"
        return "Low"

    def load_overview_payload(self) -> dict[str, Any]:
        def _read_csv(name: str) -> list[dict[str, Any]]:
            p = RESULTS_DIR / name
            return _df_records_clean(pd.read_csv(p)) if p.exists() else []

        v1_test = _read_csv("final_test_results.csv")
        v2_test = _read_csv("v2_final_test_results.csv")
        v3_test = _read_csv("v3_final_test_results.csv")

        def _pick_split(rows: list[dict[str, Any]], split_name: str) -> dict[str, Any] | None:
            for r in rows:
                if r.get("split") == split_name:
                    return r
            return None

        return {
            "model_meta": self.meta,
            "dataset_summary": {
                "total_meters": int(len(self.split_df)),
                "active_meters": int(self.active_mask.sum()),
                "inactive_meters": int((~self.active_mask).sum()),
                "labelled_active": int((self.split_df["split"].eq("labelled") & self.active_mask).sum()),
                "unlabelled_active": int(len(self.unlab_active_ids)),
                "val_active": int(len(self.val_active_ids)),
                "test_active": int((self.split_df["split"].eq("test") & self.active_mask).sum()),
                "base_theft_rate": round(float(self.labels[self.active_mask].mean()), 4),
            },
            "version_progression": {
                "v1": {"val": _pick_split(v1_test, "val"), "test": _pick_split(v1_test, "test")},
                "v2": {"val": _pick_split(v2_test, "val"), "test": _pick_split(v2_test, "test")},
                "v3": {"val": _pick_split(v3_test, "val"), "test": _pick_split(v3_test, "test")},
            },
            "leaderboard_v3": _read_csv("v3_cv_and_val_comparison.csv"),
            "early_detection_horizons": _read_csv("v3_early_detection_horizons.csv"),
            "active_learning_curve": _read_csv("v2_active_learning_curve.csv"),
            "conformal_val_coverage": self.meta.get("conformal_val_coverage"),
            "showcase_meters": self.showcase_meters,
        }


@functools.lru_cache(maxsize=1)
def get_store() -> GridDataStore:
    return GridDataStore()


def build_meter_series_payload(raw_row_df: pd.DataFrame) -> dict[str, Any]:
    """Build daily series, monthly YoY profile, data quality summary, and rule notes for one meter."""
    raw_days, clean_days = align_and_clean_v2(raw_row_df)
    raw_s = raw_days.iloc[0]
    clean_s = clean_days.iloc[0]
    rolling_30 = clean_s.rolling(30, min_periods=1).mean()

    measured = measured_days(raw_s)
    is_capped = measured & clean_s.lt(raw_s - 1e-9)
    is_filled = ~measured

    daily_records = []
    dates = clean_s.index
    raw_vals = raw_s.to_numpy(dtype=float)
    clean_vals = clean_s.to_numpy(dtype=float)
    roll_vals = rolling_30.to_numpy(dtype=float)
    filled_arr = is_filled.to_numpy(dtype=bool)
    capped_arr = is_capped.to_numpy(dtype=bool)

    for i in range(len(dates)):
        rv = raw_vals[i]
        daily_records.append({
            "date": dates[i].strftime("%Y-%m-%d"),
            "raw_kwh": round(float(rv), 3) if (np.isfinite(rv) and rv >= 0.0) else None,
            "cleaned_kwh": round(float(clean_vals[i]), 3),
            "rolling_30d": round(float(roll_vals[i]), 3),
            "is_filled": bool(filled_arr[i]),
            "is_capped": bool(capped_arr[i]),
        })

    monthly_df = monthly_profile(raw_s, clean_s)
    monthly_records = [
        {
            "year": int(r["year"]),
            "month": int(r["month"]),
            "kwh": round(float(r["kwh"]), 3),
            "measured_share": round(float(r["measured"]), 3),
            "days": int(r["days"]),
        }
        for _, r in monthly_df.iterrows()
    ]

    qual = meter_quality(raw_s, clean_s)
    low_run = longest_low_run(clean_s)
    longest_gap = qual["longest gap"]
    first_r = qual["first reading"]
    last_r = qual["last reading"]

    quality_payload = {
        "days": int(qual["days"]),
        "measured": int(qual["measured"]),
        "coverage": round(float(qual["coverage"]), 4),
        "missing": int(qual["missing"]),
        "negative": int(qual["negative"]),
        "capped": int(qual["capped"]),
        "zero_days": int(qual["zero days"]),
        "late_start_days": int(qual["late days"]) if qual["late days"] is not None else None,
        "first_reading_date": first_r.strftime("%Y-%m-%d") if first_r is not None else None,
        "last_reading_date": last_r.strftime("%Y-%m-%d") if last_r is not None else None,
        "longest_gap_days": int(longest_gap[2]) if longest_gap is not None else 0,
        "longest_gap_range": (
            f"{longest_gap[0]:%Y-%m-%d} → {longest_gap[1]:%Y-%m-%d}" if longest_gap is not None else None
        ),
        "longest_low_run": (
            {
                "start": low_run["start"].strftime("%Y-%m-%d"),
                "end": low_run["end"].strftime("%Y-%m-%d"),
                "days": int(low_run["days"]),
                "baseline_kwh": round(float(low_run["baseline"]), 2),
                "recovery_ratio": round(float(low_run["recovery"]), 3) if low_run["recovery"] is not None else None,
            }
            if low_run is not None
            else None
        ),
    }

    rule_notes = observations(raw_s, clean_s, qual, low_run, monthly_df, None)

    return {
        "period": f"{dates[0]:%Y-%m-%d} → {dates[-1]:%Y-%m-%d}" if len(dates) > 0 else "",
        "daily": daily_records,
        "monthly": monthly_records,
        "quality": quality_payload,
        "rule_notes": rule_notes,
        "_raw_series": raw_s,
        "_clean_series": clean_s,
        "_quality_raw": qual,
        "_low_run_raw": low_run,
    }
