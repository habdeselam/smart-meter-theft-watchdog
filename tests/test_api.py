"""End-to-end API contract tests for the FastAPI Smart Meter Watchdog service."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.utils import build_synthetic_meter_df
from backend.main import app

client = TestClient(app)


def test_health_and_overview() -> None:
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    h = r_health.json()
    assert h["status"] == "ok"
    assert h["total_meters"] == 42372
    assert h["active_meters"] == 39613
    assert "High" in h["risk_cutoffs"]

    r_ov = client.get("/api/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert len(ov["showcase_meters"]) >= 1
    assert len(ov["leaderboard_v3"]) >= 1
    assert len(ov["audit_budget_comparison"]) >= 1
    assert "active_learning_curve" not in ov
    assert "v3" in ov["version_progression"]


def test_meter_search_forensics_and_pdf_ticket() -> None:
    ov = client.get("/api/overview").json()
    cid = ov["showcase_meters"][0]["cons_no"]

    r_search = client.get(f"/api/meters/search?q={cid[:8]}&limit=5")
    assert r_search.status_code == 200
    assert any(item["cons_no"] == cid for item in r_search.json()["items"])

    r_for = client.get(f"/api/meters/{cid}/forensics?tariff=5.35&alpha=0.10")
    assert r_for.status_code == 200
    data = r_for.json()
    assert data["cons_no"] == cid
    assert data["active"] is True
    assert data["risk_tier"] == "High"
    assert data["tamper_impact"]["detected"] is True
    assert data["tamper_impact"]["estimated_loss_dzd"] > 0
    assert 0.0 <= float(data["predicted_probability"]) <= 1.0
    assert len(data["daily"]) > 100
    assert len(data["explanation"]["drivers"]) > 0

    r_pdf = client.get(f"/api/meters/{cid}/ticket?tariff=5.35")
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"
    assert r_pdf.content.startswith(b"%PDF")


def test_simulate_and_single_upload_forensics() -> None:
    r_sim = client.post(
        "/api/simulate",
        json={
            "baseline_kwh": 24.0,
            "summer_boost": 1.4,
            "drop_days": 220,
            "recovery_ratio": 0.15,
            "noise_pct": 0.45,
            "tariff_dzd": 5.35,
            "alpha": 0.10,
        },
    )
    assert r_sim.status_code == 200
    sim = r_sim.json()
    assert sim["source"] == "simulate"
    assert sim["active"] is True
    assert 0.0 <= float(sim["predicted_probability"]) <= 1.0

    synth_csv = build_synthetic_meter_df(
        baseline_kwh=18.0,
        summer_boost=1.3,
        drop_days=120,
        recovery_ratio=0.2,
        cons_no="UPLOAD_PYTEST_001",
    ).to_csv(index=False).encode("utf-8")
    r_up = client.post(
        "/api/meters/upload-forensics?alpha=0.10",
        files={"file": ("meter.csv", synth_csv, "text/csv")},
    )
    assert r_up.status_code == 200
    up = r_up.json()
    assert up["cons_no"] == "UPLOAD_PYTEST_001"
    assert up["active"] is True


def test_batch_drift_and_no_active_learning() -> None:
    r_batch = client.get("/api/batch/score?scope=val&top_k=100&max_budget=500")
    assert r_batch.status_code == 200
    b = r_batch.json()
    assert b["active_count"] == 3995
    assert b["metrics"]["top100_rate"] >= 0.50
    assert len(b["queue"]) > 0

    r_drift_ok = client.post("/api/drift/analyze?scenario=normal")
    assert r_drift_ok.status_code == 200
    assert r_drift_ok.json()["overall_status"] == "Healthy"

    r_drift_bad = client.post("/api/drift/analyze?scenario=heatwave_drop")
    assert r_drift_bad.status_code == 200
    assert r_drift_bad.json()["overall_status"] != "Healthy"

    r_q = client.get("/api/active-learning/queries?strategy=uncertainty&n=5")
    assert r_q.status_code == 404

    r_ret = client.post("/api/active-learning/retrain", json={"feedback": []})
    assert r_ret.status_code == 404


def test_cases_crud_export_and_series(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "test_audit_cases.db"))
    ov = client.get("/api/overview").json()
    cid = ov["showcase_meters"][0]["cons_no"]

    r_series = client.get(f"/api/meters/{cid}/series")
    assert r_series.status_code == 200
    ser = r_series.json()
    assert ser["cons_no"] == cid
    assert len(ser["daily"]) > 100
    assert {"date", "cleaned_kwh", "rolling_30d"}.issubset(ser["daily"][0].keys())

    r_put = client.put(
        f"/api/cases/{cid}",
        json={"status": "confirmed_theft", "notes": "Seal broken on pole box"},
    )
    assert r_put.status_code == 200
    assert r_put.json()["status"] == "confirmed_theft"

    r_get = client.get(f"/api/cases/{cid}")
    assert r_get.status_code == 200
    assert r_get.json()["notes"] == "Seal broken on pole box"

    r_list = client.get("/api/cases")
    assert r_list.status_code == 200
    listed = r_list.json()
    assert listed["counts"]["confirmed_theft"] == 1
    assert any(item["cons_no"] == cid and item["label"] == 1 for item in listed["confirmed_feedback"])

    r_xlsx = client.get("/api/batch/export?scope=val&top_k=25&format=xlsx")
    assert r_xlsx.status_code == 200
    assert "spreadsheetml.sheet" in r_xlsx.headers["content-type"]
    assert r_xlsx.content.startswith(b"PK")

    r_csv = client.get("/api/batch/export?scope=val&top_k=25&format=csv")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]

    r_del = client.delete(f"/api/cases/{cid}")
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] is True


def test_research_summary_figures_report_and_samples() -> None:
    r_res = client.get("/api/research-summary")
    assert r_res.status_code == 200
    res = r_res.json()
    assert res["dataset_audit"]["raw_meters"] == 42372
    assert res["dataset_audit"]["active_meters"] == 39613
    assert len(res["v1_leaderboard"]) == 12
    assert all("owner" not in row for row in res["v1_leaderboard"])
    for row in res["v1_leaderboard"]:
        p = str(row.get("paradigm", "")).lower()
        assert any(tok in p for tok in ("semi-supervised", "unsupervised", "ssl"))
        assert not p.startswith("supervised")
    for row in res["master_progression"]:
        p = str(row.get("paradigm", "")).lower()
        assert any(tok in p for tok in ("semi-supervised", "unsupervised", "ssl", "single-feature floor"))
        assert not p.startswith("supervised")
    assert "v1_rf_100pct" not in res
    assert len(res["v2_leaderboard"]) == 7
    assert len(res["v3_leaderboard"]) == 13
    assert len(res["v4_leaderboard"]) == 7
    assert len(res["feature_taxonomy"]) == 6

    serialized_v1 = str(res["v1_leaderboard"]).lower()
    for forbidden in ("nefsi", "hathout", "kebouchi", "kabouchi", "dr. n. dif"):
        assert forbidden not in serialized_v1

    for fig in ("data_split_architecture.png", "dq_06_before_after_cleaning.png"):
        r_fig = client.get(f"/api/report/figures/{fig}")
        assert r_fig.status_code == 200
        assert r_fig.content.startswith(b"\x89PNG")

    r_bad = client.get("/api/report/figures/../../secret.txt")
    assert r_bad.status_code == 404

    r_pdf = client.get("/api/report/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"
    assert r_pdf.content.startswith(b"%PDF")

    r_single = client.get("/api/samples/csv?kind=single")
    assert r_single.status_code == 200
    assert r_single.content.startswith(b"CONS_NO,")
    r_up_single = client.post(
        "/api/meters/upload-forensics?alpha=0.10",
        files={"file": ("sample_meter_upload.csv", r_single.content, "text/csv")},
    )
    assert r_up_single.status_code == 200
    assert r_up_single.json()["active"] is True

    r_batch = client.get("/api/samples/csv?kind=batch")
    assert r_batch.status_code == 200
    assert r_batch.content.startswith(b"CONS_NO,")
    r_up_batch = client.post(
        "/api/batch/upload?top_k=10",
        files={"file": ("sample_batch_25_meters.csv", r_batch.content, "text/csv")},
    )
    assert r_up_batch.status_code == 200
    assert r_up_batch.json()["total_meters"] == 25
