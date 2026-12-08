"""FastAPI REST service wrapping the v3 Smart Meter Theft Watchdog ML engine."""
from __future__ import annotations

import csv
import io
import math
from typing import Any, Literal

import numpy as np
import openpyxl
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from openpyxl.styles import Font, PatternFill
from pydantic import BaseModel, Field

from app.batch_utils import compute_audit_budget_curve, top_k_hits, validate_upload_df
from app.ticket import build_inspection_ticket_pdf
from app.utils import build_synthetic_meter_df
from backend.case_store import (
    VALID_STATUSES,
    case_counts,
    confirmed_feedback_items,
    delete_case,
    get_case,
    list_cases,
    status_map,
    upsert_case,
)
from backend.data_store import ROOT, GridDataStore, build_meter_series_payload, get_store
from src.active_learning import retrain_with_feedback, suggest_next_queries
from src.evaluation import evaluate
from src.features_v3 import FEATURE_V3_COLUMNS, FEATURE_V3_LABELS, build_features_v3
from src.forensics import DEFAULT_TARIFF_DZD_PER_KWH, analyze_meter_full
from src.monitoring import detect_batch_drift, optimize_audit_roi
from src.preprocessing import clean, is_active
from src.predict import predict_from_features_v3

app = FastAPI(
    title="Smart Meter Theft Watchdog API",
    version="3.0.0",
    description="Classical ML forensics, conformal prediction, counterfactuals, active learning, drift & ROI service.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimulationRequest(BaseModel):
    baseline_kwh: float = Field(default=24.0, ge=0.0, le=100.0)
    summer_boost: float = Field(default=1.4, ge=0.5, le=3.0)
    drop_days: int = Field(default=220, ge=0, le=500)
    recovery_ratio: float = Field(default=0.15, ge=0.0, le=3.0)
    noise_pct: float = Field(default=0.45, ge=0.01, le=1.0)
    tariff_dzd: float = Field(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0)
    alpha: float = Field(default=0.10, gt=0.0, lt=0.5)


class FeedbackItem(BaseModel):
    cons_no: str
    label: int = Field(..., ge=0, le=1)


class RetrainRequest(BaseModel):
    feedback: list[FeedbackItem]


class CaseUpsertRequest(BaseModel):
    status: Literal["queued", "dispatched", "confirmed_theft", "false_alarm"]
    notes: str = Field(default="", max_length=2000)


def _resolve_batch_scope(store: GridDataStore, scope: str) -> tuple[str, np.ndarray, np.ndarray, np.ndarray, pd.DataFrame, np.ndarray]:
    if scope == "val":
        sub_mask = store.split_df["split"].eq("val")
        scope_label = "Validation holdout (`val` · 4,238 meters)"
    elif scope == "sample_500":
        pool = store.split_df[store.split_df["split"].ne("test")]
        picked = pool.sample(n=min(500, len(pool)), random_state=42).index
        sub_mask = store.split_df.index.isin(picked)
        scope_label = "Random sample (500 meters, non-test)"
    elif scope == "sample_2000":
        pool = store.split_df[store.split_df["split"].ne("test")]
        picked = pool.sample(n=min(2000, len(pool)), random_state=42).index
        sub_mask = store.split_df.index.isin(picked)
        scope_label = "Random sample (2,000 meters, non-test)"
    else:
        raise HTTPException(status_code=400, detail="scope must be one of: val, sample_500, sample_2000")

    cons_nos = store.split_df.index[sub_mask].to_numpy(dtype=str)
    active_flags = store.active_mask.loc[cons_nos].to_numpy(dtype=bool)
    active_ids = cons_nos[active_flags]
    feats_active = store.features_v3.loc[active_ids, list(FEATURE_V3_COLUMNS)]
    if scope == "val":
        probs_active = store.val_probs.loc[active_ids].to_numpy(dtype=float)
    else:
        probs_active = predict_from_features_v3(feats_active).to_numpy(dtype=float)
    flags_active = store.labels.loc[active_ids].to_numpy(dtype=int)
    return scope_label, cons_nos, active_flags, probs_active, feats_active, flags_active


def _build_batch_response(
    store: GridDataStore,
    scope_label: str,
    cons_nos: np.ndarray,
    active_flags: np.ndarray,
    probs_active: np.ndarray,
    feats_active_df: pd.DataFrame,
    flags_active: np.ndarray | None,
    top_k: int,
    recovered_kwh: float,
    tariff: float,
    visit_cost: float,
    max_budget: int,
) -> dict[str, Any]:
    total_meters = int(len(cons_nos))
    active_count = int(active_flags.sum())
    inactive_count = int(total_meters - active_count)
    has_labels = flags_active is not None and len(flags_active) > 0

    if active_count == 0:
        return {
            "scope": scope_label,
            "total_meters": total_meters,
            "active_count": 0,
            "inactive_count": inactive_count,
            "has_labels": False,
            "metrics": None,
            "tier_counts": [{"tier": "Not scorable", "count": inactive_count}],
            "histogram": [],
            "lift_curve": [],
            "drift": detect_batch_drift(pd.DataFrame(), store.bundle.get("drift_reference"), FEATURE_V3_LABELS),
            "roi": optimize_audit_roi([], recovered_kwh, tariff, visit_cost, max_budget),
            "queue": [],
        }

    active_ids = cons_nos[active_flags]
    order = np.argsort(probs_active)[::-1]
    sorted_probs = probs_active[order]
    sorted_ids = active_ids[order]
    sorted_feats = feats_active_df.iloc[order]
    sorted_flags = flags_active[order] if has_labels and flags_active is not None else None

    tiers = [store.classify_tier(float(p)) for p in sorted_probs]
    tier_counts_map = {"High": 0, "Watchlist": 0, "Low": 0, "Not scorable": inactive_count}
    for t in tiers:
        tier_counts_map[t] = tier_counts_map.get(t, 0) + 1
    tier_counts = [{"tier": t, "count": tier_counts_map[t]} for t in ("High", "Watchlist", "Low", "Not scorable")]

    # Probability histogram (24 bins)
    hist_edges = np.linspace(0.0, 1.0, 25)
    counts, _ = np.histogram(sorted_probs, bins=hist_edges)
    histogram = [
        {
            "bin_start": round(float(hist_edges[i]), 3),
            "bin_end": round(float(hist_edges[i + 1]), 3),
            "bin_label": f"{hist_edges[i] * 100:.0f}–{hist_edges[i + 1] * 100:.0f}%",
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]

    metrics = None
    lift_curve: list[dict[str, Any]] = []
    if sorted_flags is not None and len(np.unique(sorted_flags)) >= 2:
        ev = evaluate(sorted_flags, sorted_probs, threshold=store.cutoffs["Watchlist"])
        hits_100, rate_100 = top_k_hits(sorted_flags, sorted_probs, 100)
        k_eff = min(int(top_k), len(sorted_probs))
        hits_k, rate_k = top_k_hits(sorted_flags, sorted_probs, k_eff)
        base_rate = float(sorted_flags.mean())
        metrics = {
            "pr_auc": ev["pr_auc"],
            "roc_auc": ev["roc_auc"],
            "f1": ev["f1"],
            "top100_hits": hits_100,
            "top100_rate": round(rate_100, 4),
            "top_k": k_eff,
            "top_k_hits": hits_k,
            "top_k_rate": round(rate_k, 4),
            "base_rate": round(base_rate, 4),
            "lift_top_k": round(rate_k / base_rate, 2) if base_rate > 0 else 0.0,
            "lift_top100": round(rate_100 / base_rate, 2) if base_rate > 0 else 0.0,
            "top100_cutoff": round(float(sorted_probs[min(99, len(sorted_probs) - 1)]), 4),
            "total_thieves": int(sorted_flags.sum()),
        }
        curve_df = compute_audit_budget_curve(sorted_flags, sorted_probs)
        lift_curve = [
            {
                "budget": int(r["budget"]),
                "thieves_found": int(r["thieves_found"]),
                "hit_rate": round(float(r["hit_rate"]), 4),
                "random_thieves": round(float(r["random_thieves"]), 1),
                "lift": round(float(r["lift"]), 2),
            }
            for _, r in curve_df.iterrows()
        ]

    drift = detect_batch_drift(
        sorted_feats[list(FEATURE_V3_COLUMNS)],
        drift_ref=store.bundle.get("drift_reference"),
        feature_labels=FEATURE_V3_LABELS,
    )
    roi = optimize_audit_roi(
        sorted_probs,
        recovered_kwh_per_thief=recovered_kwh,
        tariff_dzd_per_kwh=tariff,
        visit_cost_dzd=visit_cost,
        max_budget=max_budget,
    )

    case_lookup = status_map()
    limit_n = min(500, len(sorted_ids))
    queue = []
    for idx in range(limit_n):
        row_feats = sorted_feats.iloc[idx]
        cid = str(sorted_ids[idx])
        saved = case_lookup.get(cid)
        queue.append({
            "rank": idx + 1,
            "cons_no": cid,
            "probability": round(float(sorted_probs[idx]), 4),
            "risk_tier": tiers[idx],
            "flag": int(sorted_flags[idx]) if sorted_flags is not None else None,
            "case_status": saved["status"] if saved else "queued",
            "case_notes": saved["notes"] if saved else "",
            "lvl_mean": round(float(row_feats["lvl_mean"]), 2),
            "lvl_std": round(float(row_feats["lvl_std"]), 2),
            "drop_longest_low_run": int(round(float(row_feats["drop_longest_low_run"]))),
            "drop_recovery_index": round(float(row_feats["drop_recovery_index"]), 3),
        })

    return {
        "scope": scope_label,
        "total_meters": total_meters,
        "active_count": active_count,
        "inactive_count": inactive_count,
        "has_labels": has_labels,
        "risk_cutoffs": store.cutoffs,
        "metrics": metrics,
        "tier_counts": tier_counts,
        "histogram": histogram,
        "lift_curve": lift_curve,
        "drift": drift,
        "roi": roi,
        "queue": queue,
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    store = get_store()
    return {
        "status": "ok",
        "version": store.meta.get("version", "3.0"),
        "model_name": store.meta.get("model_name", "v3_stacking_54feat"),
        "total_meters": int(len(store.split_df)),
        "active_meters": int(store.active_mask.sum()),
        "risk_cutoffs": store.cutoffs,
    }


@app.get("/api/overview")
def overview() -> dict[str, Any]:
    return get_store().load_overview_payload()


ALLOWED_REPORT_FIGURES = {
    "data_split_architecture.png": ROOT / "report" / "data_split_architecture.png",
    "dq_01_first_reading_dates.png": ROOT / "report" / "figures" / "dq_01_first_reading_dates.png",
    "dq_02_missing_per_day.png": ROOT / "report" / "figures" / "dq_02_missing_per_day.png",
    "dq_03_spike_capping.png": ROOT / "report" / "figures" / "dq_03_spike_capping.png",
    "dq_04_class_balance.png": ROOT / "report" / "figures" / "dq_04_class_balance.png",
    "dq_05_before_cleaning.png": ROOT / "report" / "figures" / "dq_05_before_cleaning.png",
    "dq_06_before_after_cleaning.png": ROOT / "report" / "figures" / "dq_06_before_after_cleaning.png",
    "behaviour_01_examples_4_profiles.png": ROOT / "report" / "figures" / "behaviour_01_examples_4_profiles.png",
    "behaviour_02_level_volatility_zeros.png": ROOT / "report" / "figures" / "behaviour_02_level_volatility_zeros.png",
    "behaviour_03_drops_and_recovery.png": ROOT / "report" / "figures" / "behaviour_03_drops_and_recovery.png",
    "behaviour_04_seasonality_and_trend.png": ROOT / "report" / "figures" / "behaviour_04_seasonality_and_trend.png",
    "st_01_pseudo_labels_per_round.png": ROOT / "report" / "figures" / "st_01_pseudo_labels_per_round.png",
    "ls_01_grid_heatmap.png": ROOT / "report" / "figures" / "ls_01_grid_heatmap.png",
    "ls_02_transduction_analysis.png": ROOT / "report" / "figures" / "ls_02_transduction_analysis.png",
    "anom_02_comparison.png": ROOT / "report" / "figures" / "anom_02_comparison.png",
    "rf100_01_learning_curve.png": ROOT / "report" / "figures" / "rf100_01_learning_curve.png",
    "diag_01_cv_calibration.png": ROOT / "report" / "figures" / "diag_01_cv_calibration.png",
    "diag_04_statistical_comparison.png": ROOT / "report" / "figures" / "diag_04_statistical_comparison.png",
    "audit_01_budget_efficiency.png": ROOT / "report" / "figures" / "audit_01_budget_efficiency.png",
    "audit_02_vacation_false_alarms.png": ROOT / "report" / "figures" / "audit_02_vacation_false_alarms.png",
    "day8_01_model_comparison.png": ROOT / "report" / "figures" / "day8_01_model_comparison.png",
}


@app.get("/api/research-summary")
def research_summary() -> dict[str, Any]:
    return get_store().load_research_payload()


@app.get("/api/report/figures/{filename}")
def report_figure(filename: str) -> Response:
    path = ALLOWED_REPORT_FIGURES.get(filename)
    if path is None or not path.exists():
        raise HTTPException(status_code=404, detail=f"Report figure `{filename}` was not found.")
    return Response(
        content=path.read_bytes(),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.get("/api/report/pdf")
def report_pdf(download: bool = Query(default=False)) -> Response:
    pdf_path = ROOT / "report" / "Smart_Meter_Watchdog_Report.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Compiled PDF report was not found.")
    disp = "attachment" if download else "inline"
    return Response(
        content=pdf_path.read_bytes(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disp}; filename="Smart_Meter_Watchdog_Report.pdf"'},
    )


@app.get("/api/samples/csv")
def sample_csv(kind: Literal["single", "batch"] = Query(default="single")) -> Response:
    """Download a ready-to-upload wide-format CSV sample for live Inspector or Batch testing."""
    store = get_store()
    if kind == "single":
        cid = str(store.showcase_meters[0]["cons_no"])
        row_df = store.get_raw_row_df(cid).drop(columns=["FLAG"], errors="ignore")
        return Response(
            content=row_df.to_csv(index=False).encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="sample_meter_upload.csv"'},
        )

    raw_idx = store.get_raw_indexed()
    showcase_ids = [str(m["cons_no"]) for m in store.showcase_meters]
    rng = np.random.default_rng(42)
    extra_pool = [str(cid) for cid in store.val_active_ids if str(cid) not in set(showcase_ids)]
    picked_extra = rng.choice(extra_pool, size=min(21, len(extra_pool)), replace=False).tolist()
    batch_ids = showcase_ids + [str(x) for x in picked_extra]
    batch_df = raw_idx.loc[batch_ids].copy()
    batch_df.insert(0, "CONS_NO", batch_df.index.astype(str))
    batch_df = batch_df.reset_index(drop=True)
    return Response(
        content=batch_df.to_csv(index=False).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sample_batch_25_meters.csv"'},
    )


@app.get("/api/meters/search")
def search_meters(
    q: str = Query(default="", max_length=64),
    limit: int = Query(default=15, ge=1, le=50),
    split: str = Query(default="all"),
) -> dict[str, Any]:
    store = get_store()
    query = q.strip().upper()
    df_meta = store.split_df
    if split != "all":
        df_meta = df_meta[df_meta["split"].eq(split)]

    if query:
        matched_idx = df_meta.index[df_meta.index.str.upper().str.contains(query, regex=False)]
    else:
        # Default suggestions: showcase meters first, then active val meters
        matched_idx = pd.Index([m["cons_no"] for m in store.showcase_meters] + store.val_active_ids[:limit]).unique()
        matched_idx = matched_idx.intersection(df_meta.index)

    picked = list(matched_idx[:limit])
    if not picked:
        return {"items": []}

    active_picked = [cid for cid in picked if bool(store.active_mask.loc[cid])]
    probs_map: dict[str, float] = {}
    if active_picked:
        p_series = predict_from_features_v3(store.features_v3.loc[active_picked, list(FEATURE_V3_COLUMNS)])
        probs_map = {str(cid): float(p) for cid, p in p_series.items()}

    items = []
    for cid in picked:
        is_act = bool(store.active_mask.loc[cid])
        p = probs_map.get(cid)
        items.append({
            "cons_no": cid,
            "split": str(store.split_df.loc[cid, "split"]),
            "active": is_act,
            "probability": round(p, 4) if p is not None else None,
            "risk_tier": store.classify_tier(p) if p is not None else "Not scorable",
            "flag": int(store.labels.loc[cid]),
        })
    return {"items": items}


@app.get("/api/meters/{cons_no}/forensics")
def meter_forensics(
    cons_no: str,
    tariff: float = Query(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0),
    alpha: float = Query(default=0.10, gt=0.01, lt=0.5),
) -> dict[str, Any]:
    store = get_store()
    cid = cons_no.strip()
    if cid not in store.split_df.index:
        raise HTTPException(status_code=404, detail=f"Meter `{cid}` was not found in SGCC dataset.")

    raw_row_df = store.get_raw_row_df(cid)
    forensics = analyze_meter_full(raw_row_df, tariff_dzd_per_kwh=tariff, conformal_alpha=alpha)
    series_payload = build_meter_series_payload(raw_row_df)
    saved_case = get_case(cid) or {"cons_no": cid, "status": "queued", "notes": "", "updated_at": None}

    return {
        "source": "dataset",
        "split": str(store.split_df.loc[cid, "split"]),
        "dataset_flag": int(store.labels.loc[cid]),
        "risk_cutoffs": store.cutoffs,
        "case_record": saved_case,
        "period": series_payload["period"],
        "daily": series_payload["daily"],
        "monthly": series_payload["monthly"],
        "quality": series_payload["quality"],
        "rule_notes": series_payload["rule_notes"],
        **forensics,
    }


@app.get("/api/meters/{cons_no}/series")
def meter_series(cons_no: str) -> dict[str, Any]:
    """Lightweight daily curve endpoint for twin overlay comparisons."""
    store = get_store()
    cid = cons_no.strip()
    if cid not in store.split_df.index:
        raise HTTPException(status_code=404, detail=f"Meter `{cid}` was not found in SGCC dataset.")

    series_payload = build_meter_series_payload(store.get_raw_row_df(cid))
    compact_daily = [
        {
            "date": d["date"],
            "cleaned_kwh": d["cleaned_kwh"],
            "rolling_30d": d["rolling_30d"],
        }
        for d in series_payload["daily"]
    ]
    return {
        "cons_no": cid,
        "period": series_payload["period"],
        "daily": compact_daily,
    }


@app.post("/api/meters/upload-forensics")
async def upload_meter_forensics(
    file: UploadFile = File(...),
    cons_no: str | None = Query(default=None),
    tariff: float = Query(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0),
    alpha: float = Query(default=0.10, gt=0.01, lt=0.5),
) -> dict[str, Any]:
    store = get_store()
    raw_bytes = await file.read()
    try:
        df_up = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV file: {exc}") from exc

    err = validate_upload_df(df_up)
    if err is not None:
        raise HTTPException(status_code=400, detail=err)

    df_up["CONS_NO"] = df_up["CONS_NO"].astype(str)
    if cons_no and cons_no in set(df_up["CONS_NO"]):
        row_df = df_up[df_up["CONS_NO"].eq(cons_no)].iloc[[0]].copy()
    else:
        row_df = df_up.iloc[[0]].copy()

    flag_val = int(row_df["FLAG"].iloc[0]) if "FLAG" in row_df.columns and pd.notna(row_df["FLAG"].iloc[0]) else None
    forensics = analyze_meter_full(row_df, tariff_dzd_per_kwh=tariff, conformal_alpha=alpha)
    series_payload = build_meter_series_payload(row_df)
    return {
        "source": f"upload ({file.filename or 'meter.csv'})",
        "split": "uploaded",
        "dataset_flag": flag_val,
        "risk_cutoffs": store.cutoffs,
        "period": series_payload["period"],
        "daily": series_payload["daily"],
        "monthly": series_payload["monthly"],
        "quality": series_payload["quality"],
        "rule_notes": series_payload["rule_notes"],
        **forensics,
    }


@app.get("/api/meters/{cons_no}/ticket")
def meter_ticket_pdf(
    cons_no: str,
    tariff: float = Query(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0),
) -> Response:
    store = get_store()
    cid = cons_no.strip()
    if cid not in store.split_df.index:
        raise HTTPException(status_code=404, detail=f"Meter `{cid}` was not found in SGCC dataset.")

    raw_row_df = store.get_raw_row_df(cid)
    forensics = analyze_meter_full(raw_row_df, tariff_dzd_per_kwh=tariff)
    series_payload = build_meter_series_payload(raw_row_df)

    extra_notes = list(series_payload["rule_notes"])
    ti = forensics.get("tamper_impact") or {}
    if ti.get("detected"):
        extra_notes.insert(
            0,
            f"Estimated tamper onset: {ti['tamper_date']} (-{ti['drop_pct']:.1f}% drop, "
            f"~{ti['estimated_stolen_kwh']:,.0f} kWh / {ti['estimated_loss_dzd']:,.0f} DZD estimated loss).",
        )
    if forensics.get("archetype"):
        extra_notes.append(f"Pattern archetype: {forensics['archetype']['archetype_name']}.")
    if forensics.get("conformal"):
        cf_conf = forensics["conformal"]
        extra_notes.append(
            f"Conformal verdict ({cf_conf['confidence_level']*100:.0f}% guarantee): {cf_conf['verdict']}."
        )
    if forensics.get("counterfactual") and forensics["counterfactual"].get("changes"):
        extra_notes.append(forensics["counterfactual"]["summary"])

    analysis_for_pdf = {
        "active": forensics["active"],
        "quality": series_payload["_quality_raw"],
        "cleaned": series_payload["_clean_series"],
        "low run": series_payload["_low_run_raw"],
        "features": store.features_v3.loc[cid, list(FEATURE_V3_COLUMNS)],
    }
    pdf_bytes = build_inspection_ticket_pdf(
        cid,
        forensics["predicted_probability"],
        forensics["risk_tier"] if forensics["active"] else None,
        analysis_for_pdf,
        extra_notes,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="inspection_ticket_{cid[:16]}.pdf"'},
    )


@app.post("/api/simulate")
def simulate_meter(req: SimulationRequest) -> dict[str, Any]:
    store = get_store()
    df_sim = build_synthetic_meter_df(
        baseline_kwh=req.baseline_kwh,
        summer_boost=req.summer_boost,
        drop_days=req.drop_days,
        recovery_ratio=req.recovery_ratio,
        noise_pct=req.noise_pct,
        cons_no="SIM_LIVE_PROFILE",
        seed=42,
    )
    forensics = analyze_meter_full(df_sim, tariff_dzd_per_kwh=req.tariff_dzd, conformal_alpha=req.alpha)
    series_payload = build_meter_series_payload(df_sim)
    return {
        "source": "simulate",
        "split": "synthetic",
        "dataset_flag": None,
        "risk_cutoffs": store.cutoffs,
        "period": series_payload["period"],
        "daily": series_payload["daily"],
        "monthly": series_payload["monthly"],
        "quality": series_payload["quality"],
        "rule_notes": series_payload["rule_notes"],
        **forensics,
    }


@app.get("/api/batch/score")
def score_batch_scope(
    scope: str = Query(default="val"),
    top_k: int = Query(default=100, ge=10, le=500),
    recovered_kwh: float = Query(default=1800.0, gt=0.0, le=50000.0),
    tariff: float = Query(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0),
    visit_cost: float = Query(default=2500.0, ge=0.0, le=100000.0),
    max_budget: int = Query(default=500, ge=10, le=2000),
) -> dict[str, Any]:
    store = get_store()
    scope_label, cons_nos, active_flags, probs_active, feats_active, flags_active = _resolve_batch_scope(store, scope)

    return _build_batch_response(
        store=store,
        scope_label=scope_label,
        cons_nos=cons_nos,
        active_flags=active_flags,
        probs_active=probs_active,
        feats_active_df=feats_active,
        flags_active=flags_active,
        top_k=top_k,
        recovered_kwh=recovered_kwh,
        tariff=tariff,
        visit_cost=visit_cost,
        max_budget=max_budget,
    )


@app.get("/api/batch/export")
def export_batch_dispatch(
    scope: str = Query(default="val"),
    top_k: int = Query(default=100, ge=1, le=2000),
    fmt: Literal["xlsx", "csv"] = Query(default="xlsx", alias="format"),
) -> Response:
    """Export top-K prioritized dispatch queue in styled Excel (.xlsx) or CSV format."""
    store = get_store()
    _, cons_nos, active_flags, probs_active, feats_active, flags_active = _resolve_batch_scope(store, scope)
    active_ids = cons_nos[active_flags]
    if len(active_ids) == 0:
        raise HTTPException(status_code=400, detail="No active meters found in selected scope.")

    order = np.argsort(probs_active)[::-1][: min(int(top_k), len(active_ids))]
    case_lookup = status_map()
    headers = [
        "Rank",
        "CONS_NO",
        "Risk Tier",
        "Theft Probability",
        "Case Status",
        "Dataset Flag",
        "Mean kWh",
        "Std kWh",
        "Longest Low Run (d)",
        "Recovery Index",
        "Inspector Notes",
    ]
    rows: list[list[Any]] = []
    for rank_i, pos in enumerate(order, start=1):
        cid = str(active_ids[pos])
        prob = float(probs_active[pos])
        feats_row = feats_active.iloc[pos]
        saved = case_lookup.get(cid)
        rows.append([
            rank_i,
            cid,
            store.classify_tier(prob),
            round(prob, 4),
            saved["status"] if saved else "queued",
            int(flags_active[pos]) if flags_active is not None else "",
            round(float(feats_row["lvl_mean"]), 2),
            round(float(feats_row["lvl_std"]), 2),
            int(round(float(feats_row["drop_longest_low_run"]))),
            round(float(feats_row["drop_recovery_index"]), 3),
            saved["notes"] if saved else "",
        ])

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(rows)
        return Response(
            content=buf.getvalue().encode("utf-8-sig"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="dispatch_{scope}_top{len(rows)}.csv"'},
        )

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Audit Dispatch Queue"
    ws.append(headers)
    header_fill = PatternFill(start_color="1D4ED8", end_color="1D4ED8", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    for r in rows:
        ws.append(r)
    ws.freeze_panes = "A2"
    widths = [8, 36, 13, 18, 17, 13, 12, 12, 20, 15, 36]
    for idx, w in enumerate(widths, start=1):
        col_letter = openpyxl.utils.get_column_letter(idx)
        ws.column_dimensions[col_letter].width = w

    out_bytes = io.BytesIO()
    wb.save(out_bytes)
    return Response(
        content=out_bytes.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="dispatch_{scope}_top{len(rows)}.xlsx"'},
    )


@app.post("/api/batch/upload")
async def upload_batch_csv(
    file: UploadFile = File(...),
    top_k: int = Query(default=100, ge=10, le=500),
    recovered_kwh: float = Query(default=1800.0, gt=0.0, le=50000.0),
    tariff: float = Query(default=DEFAULT_TARIFF_DZD_PER_KWH, gt=0.0, le=100.0),
    visit_cost: float = Query(default=2500.0, ge=0.0, le=100000.0),
    max_budget: int = Query(default=500, ge=10, le=2000),
) -> dict[str, Any]:
    store = get_store()
    raw_bytes = await file.read()
    try:
        df_up = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV file: {exc}") from exc

    err = validate_upload_df(df_up)
    if err is not None:
        raise HTTPException(status_code=400, detail=err)

    cons_nos = df_up["CONS_NO"].astype(str).to_numpy()
    has_labels = "FLAG" in df_up.columns and df_up["FLAG"].notna().all()
    flags_all = df_up["FLAG"].astype(int).to_numpy() if has_labels else None

    cleaned_df = clean(df_up)
    active_flags = is_active(cleaned_df).to_numpy(dtype=bool)
    df_active = df_up.loc[active_flags].copy()
    feats_active = build_features_v3(df_active) if len(df_active) > 0 else pd.DataFrame(columns=list(FEATURE_V3_COLUMNS))
    probs_active = predict_from_features_v3(feats_active).to_numpy(dtype=float) if len(df_active) > 0 else np.empty(0)
    flags_active = flags_all[active_flags] if flags_all is not None else None

    return _build_batch_response(
        store=store,
        scope_label=f"Uploaded CSV ({file.filename or 'batch.csv'})",
        cons_nos=cons_nos,
        active_flags=active_flags,
        probs_active=probs_active,
        feats_active_df=feats_active,
        flags_active=flags_active,
        top_k=top_k,
        recovered_kwh=recovered_kwh,
        tariff=tariff,
        visit_cost=visit_cost,
        max_budget=max_budget,
    )


@app.post("/api/drift/analyze")
async def analyze_drift(
    scenario: str = Query(default="normal"),
    file: UploadFile | None = File(default=None),
) -> dict[str, Any]:
    store = get_store()
    drift_ref = store.bundle.get("drift_reference")

    if file is not None:
        raw_bytes = await file.read()
        try:
            df_up = pd.read_csv(io.BytesIO(raw_bytes))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse CSV file: {exc}") from exc
        err = validate_upload_df(df_up)
        if err is not None:
            raise HTTPException(status_code=400, detail=err)
        feats_df = build_features_v3(df_up)[list(FEATURE_V3_COLUMNS)]
        source_label = f"Uploaded CSV ({file.filename or 'batch.csv'})"
    else:
        val_feats = store.features_v3.loc[store.val_active_ids, list(FEATURE_V3_COLUMNS)]
        sample = val_feats.sample(n=min(500, len(val_feats)), random_state=42).copy()
        if scenario == "normal":
            feats_df = sample
            source_label = "Validation holdout random 500-meter batch (unshifted)"
        elif scenario == "heatwave_drop":
            feats_df = sample
            for col in ("lvl_mean", "lvl_median", "lvl_std", "lvl_iqr", "v3_rolling30_min_ratio"):
                feats_df[col] = feats_df[col] * 0.35
            feats_df["drop_summer_winter_ratio"] = np.clip(feats_df["drop_summer_winter_ratio"] * 2.2, 0.05, 20.0)
            source_label = "Simulated Heatwave / Consumption Collapse (-65% load)"
        elif scenario == "sensor_outage":
            feats_df = sample
            feats_df["raw_missing_ratio"] = np.clip(feats_df["raw_missing_ratio"] + 0.45, 0.0, 1.0)
            feats_df["raw_longest_gap"] = np.clip(feats_df["raw_longest_gap"] + 0.40, 0.0, 1.0)
            feats_df["v3_zero_run_max"] = np.clip(feats_df["v3_zero_run_max"] + 0.35, 0.0, 1.0)
            source_label = "Simulated Smart-Meter Telemetry Outage (+45% missingness)"
        elif scenario == "commercial_surge":
            feats_df = sample
            for col in ("lvl_mean", "lvl_std", "lvl_vol_30d", "v3_p95_p50_ratio"):
                feats_df[col] = feats_df[col] * 2.8
            source_label = "Simulated Commercial Load Expansion (2.8x peak surge)"
        else:
            raise HTTPException(status_code=400, detail="Unknown drift scenario.")

    res = detect_batch_drift(feats_df, drift_ref=drift_ref, feature_labels=FEATURE_V3_LABELS)
    return {"scenario": scenario, "source": source_label, **res}


@app.get("/api/active-learning/queries")
def active_learning_queries(
    strategy: str = Query(default="uncertainty"),
    n: int = Query(default=10, ge=1, le=50),
    exclude: str = Query(default=""),
) -> dict[str, Any]:
    store = get_store()
    excluded = {x.strip() for x in exclude.split(",") if x.strip()}
    suggestions = suggest_next_queries(
        cons_nos=store.unlab_active_ids,
        proba=store.unlab_probs.to_numpy(),
        iforest_pct=store.unlab_iforest_pct.to_numpy(),
        n=n,
        strategy=strategy,
        exclude_ids=excluded,
    )
    enriched = []
    for item in suggestions:
        cid = str(item["cons_no"])
        feats_row = store.features_v3.loc[cid]
        enriched.append({
            **item,
            "risk_tier": store.classify_tier(float(item["probability"])),
            "demo_oracle_label": int(store.labels.loc[cid]),
            "lvl_mean": round(float(feats_row["lvl_mean"]), 2),
            "lvl_std": round(float(feats_row["lvl_std"]), 2),
            "drop_longest_low_run": int(round(float(feats_row["drop_longest_low_run"]))),
            "drop_recovery_index": round(float(feats_row["drop_recovery_index"]), 3),
        })
    return {
        "strategy": strategy,
        "pool_size": int(len(store.unlab_active_ids)),
        "queries": enriched,
    }


@app.post("/api/active-learning/retrain")
def active_learning_retrain(req: RetrainRequest) -> dict[str, Any]:
    store = get_store()
    fb = [{"cons_no": item.cons_no, "label": item.label} for item in req.feedback]
    res = retrain_with_feedback(fb, features_v2_df=store.features_v3)
    return {
        "n_added": res["n_added"],
        "total_labelled": res["total_labelled"],
        "before_metrics": res["before_metrics"],
        "after_metrics": res["after_metrics"],
        "elapsed_ms": res["elapsed_ms"],
    }


@app.get("/api/cases")
def api_list_cases(status: str | None = Query(default=None)) -> dict[str, Any]:
    if status is not None and status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status `{status}`.")
    return {
        "cases": list_cases(status=status),
        "counts": case_counts(),
        "confirmed_feedback": confirmed_feedback_items(),
    }


@app.get("/api/cases/{cons_no}")
def api_get_case(cons_no: str) -> dict[str, Any]:
    cid = cons_no.strip()
    rec = get_case(cid)
    return rec or {"cons_no": cid, "status": "queued", "notes": "", "updated_at": None}


@app.put("/api/cases/{cons_no}")
def api_upsert_case(cons_no: str, req: CaseUpsertRequest) -> dict[str, Any]:
    cid = cons_no.strip()
    if not cid:
        raise HTTPException(status_code=400, detail="cons_no must not be empty.")
    try:
        return upsert_case(cid, req.status, req.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/cases/{cons_no}")
def api_delete_case(cons_no: str) -> dict[str, Any]:
    cid = cons_no.strip()
    removed = delete_case(cid)
    return {"cons_no": cid, "deleted": removed}
