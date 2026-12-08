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
from src.features_v3 import FEATURE_V3_COLUMNS, FEATURE_V3_LABELS
from src.forensics import _load_bundle
from src.predict import get_model_metadata, predict_from_features_v3
from src.unsupervised_features import UNSUP_FEATURE_COLUMNS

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

    def _read_result_csv(self, name: str) -> list[dict[str, Any]]:
        p = RESULTS_DIR / name
        return _df_records_clean(pd.read_csv(p)) if p.exists() else []

    def load_overview_payload(self) -> dict[str, Any]:
        v1_test = self._read_result_csv("final_test_results.csv")
        v2_test = self._read_result_csv("v2_final_test_results.csv")
        v3_test = self._read_result_csv("v3_final_test_results.csv")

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
            "leaderboard_v3": self._read_result_csv("v3_cv_and_val_comparison.csv"),
            "early_detection_horizons": self._read_result_csv("v3_early_detection_horizons.csv"),
            "active_learning_curve": self._read_result_csv("v2_active_learning_curve.csv"),
            "conformal_val_coverage": self.meta.get("conformal_val_coverage"),
            "showcase_meters": self.showcase_meters,
        }

    def load_research_payload(self) -> dict[str, Any]:
        """Return full verified dataset audit, SSL setup, feature taxonomy, and 4-gen benchmarks."""
        split_roles = {
            "labelled": ("10% of train pool", "Only labels visible during training and 5-fold CV"),
            "unlabelled": ("90% of train pool", "Labels hidden (-1); used by SSL, unsup_*, drift baseline, archetypes & Active Learning"),
            "val": ("10% of fleet", "Hyperparameter confirmation, risk threshold freezing & conformal calibration"),
            "test": ("20% of fleet", "Locked final holdout; evaluated once per winning generation"),
        }
        split_partitions: list[dict[str, Any]] = []
        for s_name in ("labelled", "unlabelled", "val", "test"):
            s_mask = self.split_df["split"].eq(s_name)
            s_act = s_mask & self.active_mask
            total_n = int(s_mask.sum())
            active_n = int(s_act.sum())
            inactive_n = total_n - active_n
            thieves_n = int(self.labels[s_act].sum())
            share_label, role_desc = split_roles[s_name]
            split_partitions.append({
                "split": s_name,
                "total": total_n,
                "inactive": inactive_n,
                "active": active_n,
                "active_thieves": thieves_n,
                "active_theft_pct": round((thieves_n / active_n * 100.0) if active_n else 0.0, 2),
                "labels_visible": s_name != "unlabelled",
                "train_share_label": share_label,
                "role": role_desc,
            })

        # V1 leaderboard strictly stripped of student/owner attribution
        v1_raw = self._read_result_csv("model_comparison_val.csv")
        v1_leaderboard: list[dict[str, Any]] = []
        for row in v1_raw:
            model_name = str(row.get("model", ""))
            if "Self-Training" in model_name or "Label Spreading" in model_name:
                paradigm = "Semi-Supervised (SSL)"
            elif "Isolation Forest" in model_name or "Local Outlier Factor" in model_name:
                paradigm = "Unsupervised (0 labels)"
            else:
                paradigm = "Supervised (10% labels)"
            cleaned_row = {k: v for k, v in row.items() if k != "owner"}
            cleaned_row["paradigm"] = paradigm
            v1_leaderboard.append(cleaned_row)

        st_raw = self._read_result_csv("student_a_self_training_val.csv")
        st_diagnosis_map = {
            "Random Forest, tuned": ("Baseline (no SSL)", "None", "None"),
            "Self-Training|threshold=0.7": ("threshold = 0.70", "3,065 (75% wrong)", "21,410 (6.4%)"),
            "Self-Training|threshold=0.85": ("threshold = 0.85", "1,545 (70% wrong)", "10,842 (4.0%)"),
            "Self-Training|threshold=0.95": ("threshold = 0.95", "0 added", "0 added"),
            "Self-Training, honest only|threshold=0.85": ("Honest-only (p <= 0.15)", "0 added", "~1,390 total (2.3%)"),
        }
        v1_self_training_audit: list[dict[str, Any]] = []
        for row in st_raw:
            m = str(row.get("model", ""))
            s = str(row.get("settings", ""))
            key = m if m == "Random Forest, tuned" else f"{m}|{s}"
            label_txt, wrong_thief, wrong_honest = st_diagnosis_map.get(key, (f"{m} ({s})", "n/a", "n/a"))
            v1_self_training_audit.append({
                "setting": label_txt,
                "pr_auc": row.get("pr_auc"),
                "pr_auc_std": row.get("pr_auc std"),
                "top100_hits": row.get("top100_hits"),
                "roc_auc": row.get("roc_auc"),
                "pseudo_thieves_wrong": wrong_thief,
                "pseudo_honest_thieves": wrong_honest,
            })

        unsup_labels = {
            "unsup_iforest_score": "Global Isolation Forest anomaly score vs. 24,988 unlabelled peers",
            "unsup_pca_recon_err": "8-component PCA reconstruction error vs. normal grid manifold",
            "unsup_pca_1": "PCA coordinate 1 on 24,988 unlabelled peers",
            "unsup_pca_2": "PCA coordinate 2 on 24,988 unlabelled peers",
            "unsup_pca_3": "PCA coordinate 3 on 24,988 unlabelled peers",
            "unsup_pca_4": "PCA coordinate 4 on 24,988 unlabelled peers",
            "unsup_kmeans_min_dist": "Scaled distance to nearest unlabelled MiniBatchKMeans (k=8) centroid",
            "unsup_kmeans_dist_ratio": "Cluster-boundary ambiguity ratio d1 / d2",
            "unsup_knn30_dist": "Mean scaled distance to 30 nearest unlabelled peers (local sparsity)",
        }
        cat_specs = [
            ("lvl_", "1. Level & Volatility", "v1", "src/features_level.py", "How much energy is used, and how strongly does it vary?"),
            ("drop_", "2. Drop, Recovery & Seasonality", "v1", "src/features_consumption_drop.py", "Does usage stay collapsed (bypass) or recover (vacation)?"),
            ("raw_", "3. Pre-Cleaning Quality", "v2", "src/features_v2.py", "What gaps, spikes, and late starts did clean() repair?"),
            ("tmp_", "4. Temporal, Spectral & Step-Change", "v2", "src/features_v2.py", "Did weekly rhythms break or step down (CUSUM / YoY)?"),
            ("v3_", "5. Deep Episodes & Rolling Velocity", "v3", "src/features_v3.py", "Are there repeated drops, 50% partial bypasses, or fast cliffs?"),
        ]
        feature_taxonomy: list[dict[str, Any]] = []
        for prefix, title, ver, mod, question in cat_specs:
            cols = [c for c in FEATURE_V3_COLUMNS if c.startswith(prefix)]
            feature_taxonomy.append({
                "prefix": prefix,
                "category": title,
                "version": ver,
                "module": mod,
                "count": len(cols),
                "question": question,
                "scope": "Live 54-feature vector",
                "features": [{"name": c, "label": FEATURE_V3_LABELS.get(c, c)} for c in cols],
            })
        feature_taxonomy.append({
            "prefix": "unsup_",
            "category": "6. Auxiliary Unlabelled Grid Geometry",
            "version": "v2/v3",
            "module": "src/unsupervised_features.py",
            "count": len(UNSUP_FEATURE_COLUMNS),
            "question": "Where does a meter sit relative to the 24,988 unlabelled peer manifold?",
            "scope": "Auxiliary forensic & v4 ablation",
            "features": [{"name": c, "label": unsup_labels.get(c, c)} for c in UNSUP_FEATURE_COLUMNS],
        })

        return {
            "dataset_audit": {
                "raw_meters": 42372,
                "active_meters": 39613,
                "inactive_meters": 2759,
                "raw_thieves": 3615,
                "raw_theft_rate_pct": 8.53,
                "raw_days": 1034,
                "reindexed_days": 1035,
                "date_range": "2014-01-01 to 2016-10-31",
                "missing_calendar_day": "2016-09-18",
                "sha256": "99F8FD315626B1F729A9A03A97CB52ED097AB4D43E5771E21554C9E0C369B9B7",
                "kaggle_misaligned_ids": 6190,
                "raw_max_kwh": 800003,
                "clean_max_kwh": 27180,
                "raw_missing_pct": 25.7,
                "late_start_missing_pct": 18.55,
                "post_install_gap_pct": 7.16,
                "thief_gap_rate_pct": 12.4,
                "honest_gap_rate_pct": 7.4,
                "zero_reading_pct": 17.8,
                "cleaning_rules": [
                    {
                        "step": 1,
                        "title": "Chronological Date Parsing & 1,035-Day Reindex",
                        "detail": "Parses unsorted string headers (2014/1/1, 2014/1/10, ...) to timestamps, sorts chronologically, and restores missing day 2016-09-18 as NaN.",
                    },
                    {
                        "step": 2,
                        "title": "Negative Readings to NaN",
                        "detail": "Converts any negative reset sentinel (< 0) to NaN before outlier capping or gap filling so medians and variances stay uncorrupted.",
                    },
                    {
                        "step": 3,
                        "title": "Per-Customer Trimmed Spike Cap (mean + 3 std excl. top 1%)",
                        "detail": "Caps extreme meter transmission glitches (up to 800,003 kWh) using each customer's own top-1%-trimmed mean + 3 std before interpolation.",
                    },
                    {
                        "step": 4,
                        "title": "Dual-Mechanism Gap Imputation",
                        "detail": "Interior gaps bounded on both sides receive linear interpolation (7.06% of cells); leading late-start stretches and trailing gaps receive the customer's own median (18.64%).",
                    },
                    {
                        "step": 5,
                        "title": "Exact Zeros Preserved + Activity Gate is_active()",
                        "detail": "Keeps 0.0 kWh readings untouched (vacant homes; thieves average fewer zeros: 12.0% vs 18.5%), and isolates 2,759 identical all-zero meters as Not scorable.",
                    },
                ],
                "spike_capping_ablation": [
                    {"rule": "Standard mean + 2 std", "readings_capped": "3.87%", "worst_cap": "56,889 kWh (spike corrupts mean & std)", "selected": False},
                    {"rule": "Standard mean + 3 std", "readings_capped": "1.20%", "worst_cap": "~84,800 kWh (spikes survive untouched)", "selected": False},
                    {"rule": "Robust mean + 3 std (excl. top 1%)", "readings_capped": "1.82%", "worst_cap": "8.1 kWh (cleanly removes outlier)", "selected": True},
                ],
                "behavioral_stats": [
                    {"indicator": "Mean daily usage (kWh)", "honest": "5.30 [1.65 - 9.68]", "thief": "8.43 [4.18 - 16.54]", "p_value": "0.00e+00"},
                    {"indicator": "Raw missing (NaN) rate", "honest": "0.095 [0.013 - 0.579]", "thief": "0.215 [0.022 - 0.706]", "p_value": "4.64e-35"},
                    {"indicator": "Raw zero-reading rate", "honest": "0.006 [0.000 - 0.127]", "thief": "0.003 [0.000 - 0.071]", "p_value": "5.58e-13"},
                    {"indicator": "Volatility CV (std / mean, active)", "honest": "0.508 [0.348 - 0.824]", "thief": "0.657 [0.449 - 0.974]", "p_value": "0.00e+00"},
                    {"indicator": "Low-day share (< 25% P75, active)", "honest": "0.014 [0.000 - 0.103]", "thief": "0.059 [0.002 - 0.219]", "p_value": "8.97e-63"},
                    {"indicator": "Longest low-use run (days, active)", "honest": "4.0 [0.0 - 33.0]", "thief": "15.0 [1.0 - 73.0]", "p_value": "9.35e-53"},
                    {"indicator": "Recovery index (post/pre 60d, >= 7d drop)", "honest": "0.835 [0.383 - 1.280]", "thief": "0.929 [0.507 - 1.522]", "p_value": "6.77e-08"},
                    {"indicator": "2nd-half / 1st-half mean ratio (active)", "honest": "1.084 [0.872 - 1.364]", "thief": "1.332 [0.958 - 2.114]", "p_value": "0.00e+00"},
                    {"indicator": "Summer / winter ratio (active)", "honest": "1.138 [0.905 - 1.511]", "thief": "1.197 [0.926 - 1.671]", "p_value": "7.23e-10"},
                ],
            },
            "split_partitions": split_partitions,
            "ssl_mechanisms": [
                {
                    "name": "1. Wrapper Self-Training (v1)",
                    "status": "Diagnosed & Audited",
                    "summary": "Iterative pseudo-labelling with tuned Random Forest over 2,716 labelled + 24,988 unlabelled meters.",
                    "finding": "Hard pseudo-thieves at tau = 0.70-0.85 suffered 67-75% false positives, causing confirmation bias (PR-AUC 0.2528 -> 0.2114).",
                },
                {
                    "name": "2. Graph Label Spreading (v1)",
                    "status": "Diagnosed & Audited",
                    "summary": "k-NN affinity matrix diffusion F(t+1) = alpha*S*F(t) + (1-alpha)*Y across 27,704 graph nodes.",
                    "finding": "With only 0.90% initial positive nodes, Laplacian diffusion diluted scores toward the 91% honest prior (0.2338 PR-AUC).",
                },
                {
                    "name": "3. Conservative Weighted SSL (v2)",
                    "status": "Benchmarked",
                    "summary": "Two-stage boosting injecting only high-confidence unlabelled pseudo-labels at conservative 0.25 sample weight.",
                    "finding": "Avoided collapse (0.3246 Val AP, 55% Top-100) while confirming clean 10%-label gradient boosting remained stronger (0.2564 vs 0.2365 CV AP).",
                },
                {
                    "name": "4. Conformal-Filtered SSL Stack (v4)",
                    "status": "#1 CV OOF AP (0.2566)",
                    "summary": "Uses alpha = 0.05 Mondrian Conformal sets to admit only certified pseudo-labels (+1,560 Theft, +1,200 Honest at weight 0.4) into the MiniROCKET Stack.",
                    "finding": "Achieved the highest 5-fold CV OOF AP (0.2566) and halved calibration error (ECE 0.0110 vs 0.0230).",
                },
                {
                    "name": "5. Unlabelled Manifold, Cold-Start & Active Loop",
                    "status": "Live in Production",
                    "summary": "Extracts 9 unsup_* geometry coordinates, trains 0-label Isolation Forest, clusters 4 theft archetypes, calibrates PSI/KS drift, and feeds Active Learning.",
                    "finding": "Isolation Forest achieves 68.0% Top-50 hits with 0 labels; uncertainty Active Learning recovers 78 thieves in 150 audits (+0.0276 Val AP).",
                },
            ],
            "feature_taxonomy": feature_taxonomy,
            "v1_leaderboard": v1_leaderboard,
            "v1_self_training_audit": v1_self_training_audit,
            "v1_rf_100pct": self._read_result_csv("student_b_rf_100pct_val.csv"),
            "v1_audit_budget": self._read_result_csv("audit_impact_val.csv"),
            "v2_leaderboard": self._read_result_csv("v2_cv_and_val_comparison.csv"),
            "v3_leaderboard": self._read_result_csv("v3_cv_and_val_comparison.csv"),
            "v4_leaderboard": self._read_result_csv("v4_cv_and_val_comparison.csv"),
            "v4_promotion_gate": {
                "ref_model": "v3_stacking_54feat",
                "ref_cv_ap_oof": 0.2542,
                "ref_val_ap": 0.3331,
                "best_cv_challenger": "v4_conformal_ssl_stack",
                "best_cv_ap_oof": 0.2566,
                "best_val_challenger": "v4_stack_68feat_rocket",
                "best_val_ap": 0.3409,
                "decision": "Kept v3_stacking_54feat live in production: promotion requires beating v3 on BOTH CV OOF AP (>0.2542) and Val AP (>0.3331) simultaneously.",
            },
            "post_audit_calibration": self._read_result_csv("post_audit_cv_calibration_val.csv"),
            "shap_global_v1": self._read_result_csv("shap_feature_importance_val.csv"),
            "statistical_tests": self._read_result_csv("statistical_diagnostics_val.csv"),
            "master_progression": [
                {"model": "lvl_std alone", "paradigm": "Single-feature floor", "n_features": 1, "cv_ap_oof": None, "val_pr_auc": 0.2527, "val_top100": 0.52, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Floor"},
                {"model": "Isolation Forest, tuned", "paradigm": "Unsupervised (0 labels)", "n_features": 13, "cv_ap_oof": None, "val_pr_auc": 0.2259, "val_top100": 0.434, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Cold-start"},
                {"model": "Self-Training (tau=0.85)", "paradigm": "SSL pseudo-labels", "n_features": 13, "cv_ap_oof": None, "val_pr_auc": 0.2114, "val_top100": 0.368, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Rejected"},
                {"model": "Label Spreading (k=100)", "paradigm": "SSL graph diffusion", "n_features": 13, "cv_ap_oof": None, "val_pr_auc": 0.2338, "val_top100": 0.43, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Rejected"},
                {"model": "Random Forest, 100% labels", "paradigm": "Oracle (all labels)", "n_features": 13, "cv_ap_oof": None, "val_pr_auc": 0.3203, "val_top100": 0.564, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Oracle Ceiling"},
                {"model": "v1 k-NN, tuned (PowerTr.)", "paradigm": "Supervised (10% labels)", "n_features": 13, "cv_ap_oof": 0.2150, "val_pr_auc": 0.2678, "val_top100": 0.58, "test_pr_auc": 0.2267, "test_top100": 0.50, "test_roc": 0.6958, "status": "v1 Fallback"},
                {"model": "v2_lgbm_36feat", "paradigm": "Calibrated LightGBM", "n_features": 36, "cv_ap_oof": 0.2564, "val_pr_auc": 0.3201, "val_top100": 0.56, "test_pr_auc": 0.3109, "test_top100": 0.69, "test_roc": 0.7614, "status": "v2 Fallback"},
                {"model": "v3_stacking_54feat", "paradigm": "5-Model OOF Stacking", "n_features": 54, "cv_ap_oof": 0.2542, "val_pr_auc": 0.3331, "val_top100": 0.60, "test_pr_auc": 0.3254, "test_top100": 0.68, "test_roc": 0.7693, "status": "LIVE PROD"},
                {"model": "v4_stack_68feat_rocket", "paradigm": "Grid + MiniROCKET", "n_features": 1076, "cv_ap_oof": 0.2478, "val_pr_auc": 0.3409, "val_top100": 0.62, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Held at gate"},
                {"model": "v4_conformal_ssl_stack", "paradigm": "Conformal SSL Stack", "n_features": 1076, "cv_ap_oof": 0.2566, "val_pr_auc": 0.3316, "val_top100": 0.58, "test_pr_auc": None, "test_top100": None, "test_roc": None, "status": "Held at gate"},
            ],
            "selection_criteria": [
                {
                    "criterion": "1. Primary Metric: PR-AUC / Average Precision (not Accuracy)",
                    "detail": "Because 91.5% of SGCC meters are honest, trivial all-honest guessing scores 91.5% accuracy while catching zero thieves. All models are ranked by step-function AP (random baseline = 0.090).",
                },
                {
                    "criterion": "2. Tie-Inflation Safeguard",
                    "detail": "Trapezoidal auc(recall, precision) artificially inflates predictors with tied discrete outputs (e.g. uniform k=5 k-NN by +0.029 to +0.037). We use step-function average_precision_score and distance weighting.",
                },
                {
                    "criterion": "3. 5-Fold Stratified CV OOF AP Selection",
                    "detail": "v2-v4 models are selected strictly on pooled 5-fold out-of-fold AP across the 2,716 active labelled meters (not single-split validation), keeping fold std down to +/-0.0491.",
                },
                {
                    "criterion": "4. Audit Yield & Vacation False-Alarm Guardrail",
                    "detail": "Tie-breakers optimize Top-100 inspection precision (68.0% on test = +161.9% net utility audit ROI above the 26.0% breakeven) while holding VacFA@High at 3.01% on recovered holiday drops.",
                },
                {
                    "criterion": "5. Sealed Test & Dual Promotion Gate",
                    "detail": "The 7,914 active test meters remain locked until a generation wins. v4 challengers must beat v3 on BOTH CV OOF AP and Val AP simultaneously before unlocking test.",
                },
            ],
            "algorithm_theory": [
                {
                    "name": "Self-Training (Wrapper SSL)",
                    "equation": "Pseudo-label x_u if max_c P(y=c | x_u) >= tau; refit iteratively",
                    "role": "Tested wrapper SSL on 24,988 unlabelled meters; audited why hard pseudo-thieves trigger confirmation bias under class overlap.",
                },
                {
                    "name": "Label Spreading (Graph SSL)",
                    "equation": "F(t+1) = alpha * D^(-1/2) W D^(-1/2) F(t) + (1 - alpha) Y",
                    "role": "Diffuses 2,716 known audit labels across a k-NN affinity graph over all 27,704 training meters; exposed minority-class prior dilution.",
                },
                {
                    "name": "Isolation Forest & LOF (Unsupervised)",
                    "equation": "s(x, psi) = 2^(-E[h(x)] / c(psi)) in [0, 1]",
                    "role": "Zero-label cold-start anomaly detector; catches 34/50 thieves (68.0% Top-50) before any utility audit labels exist.",
                },
                {
                    "name": "GBDT & 5-Model OOF Stacking (v3)",
                    "equation": "Meta LogReg(C=0.5) over OOF [LGBM, CatBoost, XGB, HGB, LogReg]",
                    "role": "Combines leaf-wise, symmetric oblivious, depth-wise, histogram, and linear inductive biases for 0.3254 Test PR-AUC.",
                },
                {
                    "name": "MiniROCKET & Grid Residuals (v4)",
                    "equation": "84 kernels in {-1, +2} x 6 dilations x 2 quantile biases -> 1,008 PPV",
                    "role": "Deterministic convolutional time-series transform paired with 14 daily peer-median residuals & alpha=0.05 Conformal SSL.",
                },
                {
                    "name": "Mondrian Conformal Prediction",
                    "equation": "Class-conditional p-values (p_honest, p_theft) calibrated on val",
                    "role": "Guarantees finite-sample empirical coverage (90.04% honest, 90.30% theft) and separates Certain vs Uncertain verdicts.",
                },
                {
                    "name": "TreeSHAP & Counterfactual Recourse",
                    "equation": "f(x) = phi_0 + sum_j phi_j(x) (exact additive attribution)",
                    "role": "Explains every meter alert with local SHAP drivers, tamper-onset DZD estimation, nearest twins, and minimal recourse changes.",
                },
                {
                    "name": "PSI / KS Drift & Active Learning",
                    "equation": "PSI = sum (p_i - q_i) ln(p_i / q_i); uncertainty = -|p - 0.5|",
                    "role": "Monitors production batch shift against 2,000 training meters and prioritizes high-value field audits for sub-second retraining.",
                },
            ],
            "repository": {
                "github_url": "https://github.com/habdeselam/smart-meter-theft-watchdog",
                "report_pdf_url": "/api/report/pdf",
            },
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
