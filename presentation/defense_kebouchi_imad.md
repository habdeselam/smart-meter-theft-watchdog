# Defense Notes — Kebouchi Imad

**Role:** Anomaly Detection (`07_anomaly_detection.ipynb`), Audit Impact & Vacation False Alarms (`08_audit_impact.ipynb`), Model Connection (`src/predict.py`, `models/`), and PDF Inspection Ticket (`app/ticket.py`)  
**Slides Covered:** Slides 16–17 (individual track) + shared contributions on Slides 18–20 (~3 minutes total)

---

## 1. Core Story & Narrative Arc

1. **Research question (Slide 16):** Supervised models only see `250` labelled thieves (`10%` of training meters). How far can **label-free unsupervised anomaly detection** go when zero field audit labels exist?
2. **Unsupervised findings (`07_anomaly_detection.ipynb`):**
   - Fitting **Isolation Forest** across the `27,704` active training meters (`labelled + unlabelled`) **without touching any label** achieves **`0.2245 ± 0.0033` PR-AUC** (`43.6%` Top-100 hit rate) by default, and **`0.2259 ± 0.0012` PR-AUC (`43.4%` Top-100, `0.6398` ROC-AUC)** after tuning (`n_estimators=200, max_samples=auto, max_features=1.0`).
   - **Local Outlier Factor (`novelty=True`)** lags at **`0.1300` (default)** and **`0.1427` PR-AUC (`25.0%` Top-100, `0.6136` ROC-AUC)** with `StandardScaler, k=100` (and drops to `0.123–0.126` under `PowerTransformer` because Gaussianized scaling compresses extreme kWh outliers into dense regions).
   - **Takeaway:** Isolation Forest captures almost **`5×` random hit rate** with zero labels, yet stays `0.042` PR-AUC behind tuned supervised `k-NN` (`0.2678`).
3. **Operational Audit Impact (`08_audit_impact.ipynb`, Slide 17):**
   - Comparing real thieves caught on `3,995` active validation meters (`361` thieves, `9.0%` random baseline):
     - **Budget 50 (`1.3%` fleet):** Isolation Forest tuned catches **`34` (`68.0%`, `7.5×`)**, `k-NN, tuned` catches **`30` (`60.0%`, `6.6×`)**, Random `4.5`.
     - **Budget 100 (`2.5%` fleet):** `k-NN, tuned` leads with **`58` thieves (`58.0%`, `6.4×` lift, `16.1%` recall)** vs `44` for RF and IF, and `9` for random visits.
     - **Budget 500 (`12.5%` fleet):** `k-NN, tuned` catches **`128` (`25.6%`, `35.5%` recall)** vs `45.2` random (`2.8×`).
   - **Vacation-like honest false-alarm audit (`n = 518` honest val meters with `>=14d` low run & recovery `0.75–1.25`):**
     - `k-NN, tuned` at `High >= 0.1724` flags only **`4.25%` (`22 / 518`)** vs `1.16%` across all honest meters (`3,634`), and at `Watchlist >= 0.1448` flags **`9.07%` (`47 / 518`)** vs `4.38%` overall.
     - By contrast, uncalibrated class-balanced `Random Forest (>= 0.50)` flags **`41.70%` (`216 / 518`)** of vacationing households (`29.28%` overall), and `Isolation Forest (>= 0.508)` flags **`12.55%` (`65 / 518`)**.
4. **Final Model Selection, Untouched Test Evaluation & Deployment (Slides 18–20):**
   - Rerun `09_model_comparison.ipynb` across all `7` result files (`17` unique candidate models): `k-NN, tuned` wins unanimously (`0.2678` val PR-AUC).
   - **Single untouched `test` run (`7,914` active meters, `713` thieves, `9.01%` base rate):** **`PR-AUC = 0.2267`** (`2.52×`), **`Top-100 = 50.0%` (`5.55×` random)**, **`ROC-AUC = 0.6958`**, **`F1 = 0.2284`** at frozen val threshold `0.1448`.
   - Frozen risk tiers on `test`: **`High >= 0.1724` → `44.1%` theft rate (`71 / 161`)**, **`Watchlist [0.1448, 0.1724)` → `20.5%` (`65 / 317`)**, **`Normal` → `7.8%` (`577 / 7,436`)**.
   - Exported `models/winning_model.joblib` (+ deterministic `.npz` refit fallback), wired `src/predict.py` + `RISK_CUTOFFS` in `app/utils.py`, and added one-click A4 PDF field inspection tickets in `app/ticket.py`.

---

## 2. Slide-by-Slide Speaking Script

### Slide 16 — Unsupervised Anomaly Detection (`07_anomaly_detection.ipynb`) [~60s]

> _"My track asks a practical cold-start question: what if a utility starts with zero confirmed theft labels? I trained Isolation Forest and Local Outlier Factor across all 27,704 active training meters without reading a single label. With tuned trees (`n_estimators=200`), Isolation Forest reaches `0.2259` PR-AUC and catches `43.4%` thieves in its top 100 alerts—nearly five times better than random visits. Meanwhile, Local Outlier Factor drops to `0.1427` PR-AUC because local Euclidean density struggles with heavy-tailed kWh outliers in 13 dimensions, especially after PowerTransformer compresses tail distances. Still, supervised `k-NN` beats label-free Isolation Forest by `+0.042` PR-AUC, proving that even 10% verified labels remain worth collecting."_

### Slide 17 — Audit Impact & Vacation False Alarms (`08_audit_impact.ipynb`) [~70s]

> _"Next, we converted abstract PR-AUC into field-crew budgets. On the 3,995 active validation meters, inspecting just 100 meters (`2.5%` of the fleet) with our winning `k-NN` finds `58` real thieves versus `9` by random visits—over six times better—and inspecting 500 catches `128`, over a third of all thieves. Crucially, on the `518` vacation-like honest meters that drop for at least 14 days and recover normally, `k-NN` at our `High` cutoff keeps false alarms to `4.25%`, whereas an uncalibrated balanced Random Forest at `0.50` flags `41.7%` of holidaymakers."_

### Slides 18–20 — Final Winner, Untouched Test & PDF Dispatch [~50s joint handoff]

> _"Merging all 17 models confirmed `k-NN, tuned` as the unanimous winner on validation (`0.2678` PR-AUC). We exported the pipeline into `src/predict.py`, froze the validation cut-offs (`0.1448` Watchlist, `0.1724` High), and evaluated the untouched `7,914`-meter test set once: `0.2267` PR-AUC, `50.0%` Top-100 hit rate (`5.55×` random), and `44.1%` actual thieves inside the `High` tier. Both Streamlit pages are live end-to-end, including printable one-page PDF field tickets from the Meter Inspector."_

---

## 3. Exact Numbers Quick Reference

| Metric / Slice                                                |                             Value                              | Source                                |
| :------------------------------------------------------------ | :------------------------------------------------------------: | :------------------------------------ |
| Isolation Forest, default (`n=100`, 5 seeds)                  |           `0.2245 ± 0.0033` PR-AUC · `43.6%` Top-100           | `student_c_anomaly_detection_val.csv` |
| Isolation Forest, tuned (`n=200, auto, 1.0`)                  |   `0.2259 ± 0.0012` PR-AUC · `43.4%` Top-100 · `0.6398` ROC    | `student_c_anomaly_detection_val.csv` |
| Local Outlier Factor, tuned (`StandardScaler, k=100`)         |        `0.1427` PR-AUC · `25.0%` Top-100 · `0.6136` ROC        | `student_c_anomaly_detection_val.csv` |
| Budget 50 / 100 / 500 thieves caught (`k-NN, tuned`)          |            `30 (60%)` / `58 (58%)` / `128 (25.6%)`             | `audit_impact_val.csv`                |
| Vacation-like honest cohort (`>=14d`, rec `0.75–1.25`)        |              `518` meters (`13.0%` of active val)              | `08_audit_impact.ipynb`               |
| Vacation false alarms (`k-NN High` / `Watchlist` / `RF 0.50`) |                  `4.25%` / `9.07%` / `41.70%`                  | `08_audit_impact.ipynb`               |
| Untouched Test Set (`7,914` meters, `713` thieves)            |        `0.2267` PR-AUC · `50.0%` Top-100 · `0.6958` ROC        | `final_test_results.csv`              |
| Test risk tiers (`High` / `Watchlist` / `Normal` theft %)     | `44.1%` (`71/161`) / `20.5%` (`65/317`) / `7.8%` (`577/7,436`) | `09_model_comparison.ipynb`           |

---

## 4. Likely Jury Questions & Answers

1. **Why did you map LOF's `-score_samples` via `1 - 1 / max(-score, 1)`?**  
   Sklearn's `LOF` outputs unbounded negative offsets `-LOF ∈ (-∞, -1]`. Mapping strictly monotonically preserves exact `PR-AUC`, `ROC-AUC`, and `Top-100` ranking while putting scores in `[0, 1)` cleanly for unified threshold evaluation.
2. **Why did tuned Isolation Forest beat tuned k-NN at Budget Top 50 (`34` vs `30`), yet lose overall (`0.2259` vs `0.2678`)?**  
   Isolation Forest isolates extreme outliers rapidly at the very top of the queue (`34 / 50`), but lacks supervised boundary precision once profiles move closer to typical residential consumption—dropping to `44 / 100` at Budget 100 and `107 / 500` at Budget 500, where `k-NN` leads (`58` and `128`).
3. **Why does validation `PR-AUC` (`0.2678`) drop to `0.2267` on `test`?**  
   Both splits maintain a `9.0%` base rate and nearly identical ranking quality (`ROC-AUC 0.7070` → `0.6958`, `Top-100` `58%` → `50%`). PR-AUC is sensitive to slight calibration shifts in the very top-confidence tail on an unseen split twice the size (`7,914` vs `3,995`). Crucially, `High` tier still delivers `4.9×` base rate (`44.1%`).
4. **Why does `app/ticket.py` exist alongside the CSV export?**  
   Batch CSV feeds planning systems, whereas field technicians need a printable single-page summary per meter showing its 30-day consumption curve, low-run window, automated signal notes, and an on-site tampering vs holiday verification checklist.
