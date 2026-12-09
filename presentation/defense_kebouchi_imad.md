# Defense Notes — Kebouchi Imad

**Role:** Unsupervised Cold-Start Anomaly Detection (`07_anomaly_detection.ipynb`), Audit Budget Impact & Vacation False-Alarm Safeguards (`08_audit_impact.ipynb`, `src/monitoring.py`, `src/conformal.py`), Production Model Serving (`src/predict.py`, `models/model_v3_bundle.joblib`), and Field Inspection PDF Ticket (`app/ticket.py`)  
**Presentation Focus:** Zero-label anomaly detection, inspection budget ROI, vacation false alarms (`3.30%`), Mondrian Conformal guarantees (`90.06%`), early-detection horizons, and live Control Room PDF dispatch.

---

## 1. Core Story & Narrative Arc

1. **Cold-start research question:** When a utility utility deploys before collecting field audit labels (`0%` labels), how much electricity theft can **purely unsupervised anomaly detection** recover on smart-meter series?
2. **Unsupervised findings (`07_anomaly_detection.ipynb`, `v3` 54D benchmark):**
   - Fitting **Isolation Forest** (`n_estimators=200`, subsample `256`) across active training meters **without touching `FLAG`** reaches **`0.2259 ± 0.0012` val PR-AUC (`43.4%` Top-100, `0.6398` ROC-AUC)** in 13D (default `n=100` reaches `0.2245 ± 0.0033`, `43.6%` Top-100), catching **`64.0%` (`32 / 50`, `7.08x` random)** at the sharpest Top-50 cold-start budget (`audit_impact_val.csv`; `68.0%` in v1)!
   - **Local Outlier Factor (`novelty=True`)** reaches **`0.1427` PR-AUC (`25.0%` Top-100, `0.6136` ROC-AUC)** with `StandardScaler, k=100` (`0.1300` / `20.0%` at `k=20`, and `0.1436` / `16%` in 54D), showing global tree isolation handles heavy-tailed kWh profiles better than local Euclidean neighborhood density.
   - Pairing unsupervised signals (`IsolationForest`, `PCA`, `KMeans`, `NearestNeighbors(30)`) extracted on the `24,988` unlabelled meters as **9 `unsup_*` features** feeds directly into our live 63D SSL model.
3. **Operational Audit Impact & ROI (`audit_impact_val.csv`, `v3_final_test_results.csv`):**
   - Inspecting `val` (`3,995` active meters, `361` thieves, `9.04%` base rate):
     - **Budget 50 (`1.3%` fleet):** `63D Self-Training SSL` catches **`34` (`68.0%`, `7.53x`)**, `v3_stacking_63feat` catches **`33` (`66.0%`, `7.30x`)**, zero-label `Isolation Forest (13D)` catches **`32` (`64.0%`, `7.08x`)**, and `Graph Label Spreading` catches **`30` (`60.0%`)** vs. `4.5` random.
     - **Budget 100 (`2.5%` fleet):** `v3_stacking_63feat` leads cleanly at **`62` thieves (`62.0%`, `6.86x` lift, `17.2%` recall)** on `val` and **`69` thieves (`69.0%`, `7.66x` lift)** on the sealed `7,914`-meter test holdout!
     - **Budget 500 (`12.5%` fleet):** `v3_stacking_63feat` recovers **`156` thieves (`31.2%` hit rate, `43.2%` of all validation thieves)** vs. `45.2` random (`3.45x`).
   - **Unit economics (`1,800 kWh x 5.35 DZD = 9,630 DZD` recovered/thief, `2,500 DZD`/visit → `26.0%` breakeven):**
     - Random checks (`9%` hit): **`-163,330 DZD` (`-65.3%` ROI)**.
     - Watchdog v1 (`Self-Training, honest only`, `48%` Test Top-100): **`+212,240 DZD` (`+84.9%` ROI)**.
     - Watchdog v2 (`v2_logreg_45feat`, `56%` Test Top-100): **`+289,280 DZD` (`+115.7%` ROI)**.
     - **Live Watchdog v3 (`v3_stacking_63feat`, `69%` Test Top-100):** **`+414,470 DZD` (`+165.8%` net ROI)**!
4. **Vacation False Alarms, Mondrian Conformal & Production Control Room:**
   - On the `518` vacation-like honest meters in `val` (`>= 14d` low streak + `0.75–1.25` recovery), `v3_stacking_63feat` holds **`VacFA@High` to `3.28%` on `val` and `3.30%` on sealed `test`** (with `v3_catboost_63feat` at `3.09%`, `v2_logreg_45feat` at `2.82%`, and `Conformal SSL` achieving calibrated `0.0072–0.0127` ECE vs `0.0813` unweighted wrapper Self-Training).
   - **Mondrian Split Conformal (`alpha = 0.10`, `src/conformal.py`):** Calibrated separately on honest vs. thief classes on `val`, delivering **`90.04%` honest / `90.30%` thief coverage (`90.06%` overall)** across **Certain Honest (`31.09%`)**, **Uncertain (`55.87%`)**, and **Certain Theft (`13.04%`)** tiers.
   - **Early detection horizons (`v3_early_detection_horizons.csv`):** Even truncated to **6 months (`180d`)**, 63D SSL CatBoost achieves **`44%` Top-100 (`4.9x`)**; at **12 months (`365d`)**, 63D SSL LightGBM reaches **`51%` Top-100** (nearly `2x` the `26%` breakeven!).
   - Wired `src/predict.py` (`v3_stacking_63feat` → v2 → v1 fallback), 3-model SSL/Unsupervised consensus (`primary_ssl`, `graph_ssl`, `unsupervised_iforest`), PSI/KS batch drift monitoring, and ReportLab A4 PDF field dispatch tickets (`app/ticket.py`).

---

## 2. Slide-by-Slide Speaking Script

### Unsupervised Cold-Start (`07_anomaly_detection.ipynb`) [~60s]

> _"My track starts with a practical cold-start question: what if a utility deploys with zero theft labels? Fitting Isolation Forest across the training telemetry without reading `FLAG` reaches `0.2259` validation PR-AUC and catches `64%` to `68%` of thieves in the Top-50 most urgent inspections—over seven times better than random checks. Local Outlier Factor (`0.1427` PR-AUC) struggles in skewed 13D neighborhoods, confirming global tree isolation is far stronger for smart-meter anomalies. Even better, we feed Isolation Forest and three other zero-label detectors on the `24,988` unlabelled meters straight into v3 as `unsup_*` coordinates."_

### Audit Budgets, Vacation Safety & Financial ROI (`08_audit_impact.ipynb`, Slide 8) [~70s]

> _"Next, we translated precision into field-crew DZD budgets. At 100 inspections (`2.5%` of the fleet), our live `v3_stacking_63feat` SSL model recovers `62` thieves on validation and `69` on the untouched `7,914`-meter test holdout—versus just `9` by random visits. That flips a `-65.3%` loss into `+414,470 DZD` net profit (`+165.8%` ROI) per 100 truck rolls. Crucially, across `518` honest households taking 2+ week vacations and recovering normally, our frozen `High` threshold (`0.3212`) flags only `3.30%` on untouched test, backed by Mondrian Conformal prediction sets guaranteeing `90.06%` empirical coverage."_

### Production Deployment, Early Detection & PDF Dispatch (Slides 9–10) [~50s]

> _"We also tested prefix horizons: after just 6 months of meter telemetry (`180 days`), 63D SSL CatBoost already hits `44%` Top-100—well past our `26%` economic breakeven—and reaches `51%` by month 12 with LightGBM. Every route across our 20-endpoint FastAPI backend and 6-page Next.js Control Room calls unified `predict()`, monitors feature drift via PSI/KS, cross-checks 3-model SSL/Unsupervised consensus, and prints field-ready A4 PDF inspection tickets in one click."_

---

## 3. Exact Numbers Quick Reference

| Metric / Slice | Verified Value | Source |
| :--- | :---: | :--- |
| Isolation Forest, tuned (`n=200, 13D, 0 labels`) | `0.2259 ± 0.0012` PR-AUC · `43.4%` T100 · `64.0%` Top-50 (`7.08x`) | `model_comparison_val.csv`, `audit_impact_val.csv` |
| Local Outlier Factor, tuned (`k=100, 13D, 0 labels`) | `0.1427` PR-AUC · `25.0%` Top-100 · `0.6136` ROC | `model_comparison_val.csv` |
| Budget 50 / 100 / 500 (`v3_stacking_63feat` on val) | `33 (66%)` / `62 (62%)` / `156 (31.2%, 43.2% recall)` | `audit_impact_val.csv` |
| Vacation-like cohort (`>=14d`, rec `0.75–1.25`) | `518` honest val meters (`13.0%` of active val) | `post_audit_cv_calibration_val.csv` |
| Live Test Metrics (`v3_stacking_63feat`, `7,914` meters) | `0.3261` PR-AUC (`0.3273` AP) · `69.0%` Top-100 (`7.66x`) · `0.7680` ROC · `3.30%` VacFA@High | `v3_final_test_results.csv` |
| Conformal Coverage (`alpha = 0.10`) | `90.04%` honest · `90.30%` thief · `90.06%` overall (`31.09%` / `55.87%` / `13.04%`) | `models/model_v3_meta.json` |
| Test 100-Visit P&L (`9,630 DZD`/thief, `2,500 DZD`/visit) | Random `-163,330` (`-65.3%`) · v1 SSL `+212,240` (`+84.9%`) · **v3 SSL `+414,470` (`+165.8%`)** | `monitoring.py` / `data_store.py` |
| Early Detection (`180d` / `365d` / `730d` / `1,034d`) | SSL CatBoost `44% T100` @ 6mo · SSL LightGBM `51%` @ 12mo / `58%` @ 24mo | `v3_early_detection_horizons.csv` |

---

## 4. Likely Jury Questions & Answers

1. **Why use Isolation Forest instead of LOF for zero-label detection and `unsup_*` features?**  
   Smart-meter features (`lvl_std`, `raw_longest_gap`) are heavily right-skewed across `~40k` customers. Isolation Forest isolates extreme consumption anomalies in shallow random splits (`64%` Top-50), whereas LOF's local Euclidean reachability collapses in high-density tails (`25%` Top-100).
2. **Why keep `v3_stacking_63feat` thresholds frozen (`Watchlist >= 0.1314`, `High >= 0.3212`)?**  
   Cutoffs are optimized strictly on `val` (`F1` maximization for Watchlist + `< 3.5%` vacation false-alarm cap for High), guaranteeing untouched test integrity (`3.30%` `VacFA@High`, `0.3521` Test F1).
3. **Why does Conformal Prediction mark `55.87%` of test meters as `Uncertain` (`{Honest, Theft}`)?**  
   Mondrian Split Conformal guarantees mathematically valid finite-sample `>= 90%` coverage per class under 10% label scarcity and overlapping household behavior—honestly surfacing boundary cases (`55.87%`) while certifying clear Honest (`31.09%`) and High-risk Theft (`13.04%`) sets instead of overconfident predictions.
4. **How does `app/ticket.py` bridge ML scores to Sonelgaz / utility field crews?**  
   CSVs feed planners, while field technicians receive a single-page A4 PDF summarizing the meter's risk tier, Mondrian certainty, 30-day smoothed vs. raw consumption curve, tampered-period revenue loss in DZD, and an on-site holiday vs. bypass checklist.
