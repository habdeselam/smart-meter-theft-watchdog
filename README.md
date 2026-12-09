# Smart Meter Electricity Theft & Consumption Anomaly Watchdog

> **A Semi-Supervised Machine Learning System for Grid Integrity & Field Audit Optimization**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-classical%20ML-F7931E?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15.5-000000?logo=nextdotjs&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-257DE0)

**Course:** Machine Learning Mini-Project  
**Institution:** ESI-SBA (École Supérieure en Informatique 08-Mai-1945, Sidi Bel Abbès)  
**Supervisor:** Dr. N. DIF

| Student               | Role                                                                   | GitHub                                                     |
| :-------------------- | :--------------------------------------------------------------------- | :--------------------------------------------------------- |
| **Nefsi Abdelouahab** | Self-Training track                                                    | [@NEFSI-ABDELOUAHAB](https://github.com/NEFSI-ABDELOUAHAB) |
| **Hathout Abdeslam**  | Label Spreading track                                                  | [@habdeselam](https://github.com/habdeselam)               |
| **Kebouchi Imad**     | Unsupervised anomaly detection & audit impact track (joined in Week 2) | [@ImadKebouchi](https://github.com/ImadKebouchi)           |

![Meter inspector](docs/images/meter_inspector_overview.png)

---

## 📌 Executive Summary

Power distribution networks worldwide—and notably in Algeria under Sonelgaz—face severe operational challenges from unmetered electricity theft and illegal line tapping. These bypasses lead to:

1. **Transformer Overloads & Blackouts** during scorching summer heatwaves (e.g. in Sidi Bel Abbès, Oran, Biskra).
2. **Lethal Fire & Electrocution Hazards** caused by non-standard wiring bypassing circuit breakers.
3. **Severe Under-Voltage (_Sous-tension_)** damaging household appliances of honest subscribers.
4. **Prohibitive Field Audit Costs**, where random door-to-door checks yield $<10\%$ detection efficiency.

This project delivers an end-to-end **Semi-Supervised Learning (SSL)** solution (Self-Training and Graph-based Label Spreading) that leverages a small set of verified field audits (~10%) alongside massive uninspected smart meter streams (~90%) to detect theft with high precision while eliminating false alarms triggered by innocent traveling/vacationing citizens.

---

## 🧰 Tech Stack

| Layer              | Tools                                                                                                                                                                                          |
| :----------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Language & Tests   | Python 3.13, TypeScript, `pytest`, `httpx` (`TestClient`)                                                                                                                                      |
| Data processing    | pandas, NumPy, SciPy                                                                                                                                                                           |
| Classical ML (v3)  | `scikit-learn` (`StackingClassifier`, `HistGradientBoosting`, `CalibratedClassifierCV`, `IsolationForest`, `PowerTransformer`, `KMeans`), `LightGBM`, `CatBoost`, `XGBoost`, `shap`, Mondrian Conformal, `src/ssl_models.py` (63D Representation SSL & Conformal SSL) |
| Classical ML (v1)  | `SelfTrainingClassifier` & honest-only wrapper SSL (Nefsi Abdelouahab), `LabelSpreading` graph SSL (Hathout Abdeslam), `IsolationForest` & `LocalOutlierFactor` (Kebouchi Imad) — 100% Semi-Supervised & Unsupervised |
| Analysis & figures | Jupyter notebooks, Matplotlib, seaborn                                                                                                                                                         |
| Web stack          | **FastAPI** (`backend/`) + **Next.js 15 App Router + Recharts** (`frontend/`), PDF tickets via ReportLab/PyMuPDF; legacy Streamlit app preserved in `app/`                                     |
| Data               | SGCC smart-meter dataset: 42,372 meters × 1,034 days (see [Dataset](#-dataset))                                                                                                                |
| Collaboration      | Git & GitHub: one branch per task, pull requests into `main`                                                                                                                                   |

---

## 📑 Core Documentation

- **Current Roadmap (3 students, 3 weeks):** [`ROADMAP.md`](ROADMAP.md)
- **Original Roadmap (PDF, 4 students, replaced by `ROADMAP.md`):** [`Project_Roadmap_Smart_Meter_Watchdog.pdf`](Project_Roadmap_Smart_Meter_Watchdog.pdf)
- **Project Proposal Summary (PDF):** [`Project_Summary_Smart_Meter_Watchdog.pdf`](Project_Summary_Smart_Meter_Watchdog.pdf)
- **Course Assignment Guidelines (PDF):** [`Mini_Projet.pdf`](Mini_Projet.pdf)

---

## 🗂️ Project Architecture & Layout

```text
smart-meter-theft-watchdog/
├── data/
│   ├── raw/                 # Unpacked SGCC dataset (gitignored)
│   └── processed/           # features.csv + split.csv, built by notebooks/03_feature_table.ipynb (gitignored)
├── notebooks/               # Owner in [brackets]: [Nefsi] Nefsi Abdelouahab · [Hathout] Hathout Abdeslam · [Kebouchi] Kebouchi Imad
│   ├── 01_eda_and_cleaning.ipynb          # data quality, before/after cleaning  [Nefsi]
│   ├── 01_split_and_evaluation.ipynb      # make_split() and evaluate()  [Hathout]
│   ├── 01b_behaviour_analysis.ipynb       # how thieves' consumption differs  [Hathout]
│   ├── 02_features_level.ipynb            # level & volatility features  [Nefsi]
│   ├── 02_features_consumption_drop.ipynb # drop & recovery features  [Hathout]
│   ├── 03_feature_table.ipynb             # builds features.csv + split.csv  [together]
│   ├── 05_self_training.ipynb             # Self-Training + pseudo-label analysis  [Nefsi]
│   ├── 05b_label_spreading.ipynb          # Label Spreading k x alpha + transduction audit  [Hathout]
│   ├── 06_features_comparison.ipynb       # feature sets & SSL graph comparisons  [Nefsi]
│   ├── 07_anomaly_detection.ipynb         # Isolation Forest & LOF, no labels  [Kebouchi]
│   ├── 08_audit_impact.ipynb              # inspection budget, vacation false alarms  [Kebouchi]
│   ├── 09_model_comparison.ipynb          # 12-model SSL & Unsupervised comparison & single test run  [together]
│   └── 10_calibrated_cv_shap_stats.ipynb  # 63D SSL calibration, SHAP attributions & statistical tests
├── models/                  # Exported v1/v2/v3 SSL model bundles (.joblib, .npz, metadata JSON)
├── backend/                 # FastAPI REST service (20 endpoints) wrapping v3 SSL, forensics, ROI, drift & case tracker
│   ├── main.py              # REST endpoints (/api/overview, /api/meters/*/forensics|series, /api/batch/*|export, /api/cases/*, /api/drift/*, /api/research-summary)
│   ├── case_store.py        # SQLite persistent field-audit case tracker (`queued -> dispatched -> confirmed_theft | false_alarm`)
│   └── data_store.py        # Cached SGCC data index, validation predictions & chart-ready series builder
├── frontend/                # Next.js 15 + Tailwind v4 + Recharts Utility Control Room web app
│   ├── next.config.ts       # /api/* proxy rewrite to FastAPI (:8000)
│   └── src/                 # App Router pages (/, /methodology, /models, /queue, /inspector, /grid-3d) & typed API client
├── src/                     # Shared classical SSL & Unsupervised ML modules
│   ├── __init__.py          # Index of shared pipeline modules
│   ├── preprocessing.py     # clean(): date order, gap filling, negatives, spikes  [Nefsi]
│   ├── split.py             # make_split(): test / validation / labelled / unlabelled  [Hathout]
│   ├── evaluation.py        # evaluate(), ECE, optimal_f1_threshold  [Hathout]
│   ├── features_level.py    # features_level(): level & volatility features  [Nefsi]
│   ├── features_consumption_drop.py  # features_consumption_drop(): drop, recovery & seasonality features  [Hathout]
│   ├── features.py          # build_features(): joins both v1 feature sets  [together]
│   ├── features_v2.py       # 36 vectorized per-customer behavioral/spectral/CUSUM features + clean aligner
│   ├── features_v3.py       # 54 behavioral features (drop episodes, zero streaks, MoM jumps, quartiles)
│   ├── features_v4.py       # 68 grid-residual features (14 frozen daily-median peer/heatwave signals)
│   ├── minirocket_classical.py # Deterministic 84-kernel additive Numba MiniROCKET PPV extractor (1,008 features)
│   ├── ensemble_v4.py       # Picklable multi-branch SSL stack + seed-bagging wrappers
│   ├── ssl_models.py        # Picklable Conformal SSL, Self-Training, Graph Label Spreading & Unsupervised wrappers
│   ├── ssl_diagnostics.py   # 63D SSL calibration, audit impact, TreeSHAP, statistical tests & PDF figure suite
│   ├── unsupervised_features.py  # IsolationForest, PCA, K-Means & 30-NN features fit on unlabelled pool
│   ├── forensics.py         # Tamper-onset estimator, TreeSHAP drivers, nearest twins & 3-model SSL/Unsup consensus
│   ├── archetypes.py        # 4 K-Means theft archetype profiles
│   ├── conformal.py         # Mondrian Split Conformal prediction sets & finite-sample p-values
│   ├── counterfactuals.py   # Minimal 1- or 2-feature behavioral counterfactual solver
│   ├── monitoring.py        # Batch PSI/KS drift monitor & Sonelgaz DZD audit ROI optimizer
│   ├── early_detection.py   # Prefix-horizon SSL evaluation (180d to 1,034d)
│   ├── train_v2.py          # v2 7-model SSL benchmark & bundle builder
│   ├── train_v3.py          # v3 13-model SSL/Unsup CatBoost + Stacking benchmark & bundle builder
│   ├── train_v4.py          # v4 7-candidate SSL ablation benchmark & strict promotion gate
│   └── predict.py           # Production inference (`v3_stacking_63feat` -> v2 -> v1 fallback)
├── tests/                   # Automated pytest unit + FastAPI TestClient integration suite
├── .streamlit/
│   └── config.toml          # Legacy Streamlit theme
├── app/                     # Legacy multi-page Streamlit UI + ReportLab PDF ticket generator
│   ├── app.py
│   ├── batch_utils.py
│   ├── ticket.py            # Shared single-page PDF field inspection ticket generator
│   ├── utils.py
│   ├── charts.py
│   └── pages/
│       ├── 1_Meter_Inspector.py
│       └── 2_Batch_Ranking.py
├── report/
│   ├── report.md            # Complete project report source
│   ├── Smart_Meter_Watchdog_Report.pdf  # Final compiled report PDF
│   ├── make_level_figures.py
│   ├── figures/
│   └── results/             # v1/v2/v3 validation & test benchmark CSVs
├── docs/images/
├── presentation/            # Oral defense slides (PPTX) and per-member defense scripts
├── start_web.ps1            # One-command launcher for FastAPI (:8000) + Next.js (:3000)
├── ROADMAP.md               # Original 3-week course roadmap
├── Project_Roadmap_Smart_Meter_Watchdog.pdf
├── Project_Summary_Smart_Meter_Watchdog.pdf
├── requirements.txt
├── LICENSE                  # MIT
└── README.md
```

---

## 👥 Team Work Breakdown (3 students, split by method)

Each student owns one method end to end: data analysis, features, baseline, model, tuning, evaluation, app work and report sections. Kebouchi Imad joined in Week 2: no existing task was moved, and his tasks fill the gaps nobody owned. Full plan, day by day: [`ROADMAP.md`](ROADMAP.md).

| Member                | Track                                | Core Responsibility                                                                                                                                                                                                                                                |
| :-------------------- | :----------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Nefsi Abdelouahab** | **Self-Training SSL**                | Data-quality analysis, cleaning pipeline (`clean()`), level & volatility features, Self-Training wrapper SSL & confirmation-bias audit, meter inspector app page. |
| **Hathout Abdeslam**  | **Label Spreading & SSL Evolution**  | Behaviour analysis, label hiding & metrics (`make_split()`, `evaluate()`), drop & recovery features, Graph Label Spreading (`k x alpha`), v2–v4 Representation & Conformal SSL stacking (`v3_stacking_63feat`), batch ranking and home pages. |
| **Kebouchi Imad**     | **Anomaly detection & audit impact** | Isolation Forest and Local Outlier Factor trained with **no labels** (cold-start detection), audit-impact analysis (thieves found per inspection budget, false alarms on vacation-like honest meters), inspection ticket (PDF) in the app. |

---

## 📏 How Models Are Evaluated

Every model, from any student, is scored the same way, so all results land in one comparable table.

**1. Which customers.** Only active customers (`split["active"]`), in the parts given by `make_split()`:

| Part         | Role                                                               |
| :----------- | :----------------------------------------------------------------- |
| `labelled`   | training, labels visible                                           |
| `unlabelled` | training for the semi-supervised models only, labels set to `-1`   |
| `val`        | **every score and every choice** (settings, threshold, best model) |
| `test`       | closed until Day 8, used once for the final numbers                |

**2. Which metrics.** Always `src.evaluation.evaluate(y_true, y_proba, threshold)` on the theft probabilities:

| Metric        | Meaning                                                                                                            | Role                         |
| :------------ | :----------------------------------------------------------------------------------------------------------------- | :--------------------------- |
| `pr_auc`      | how well thieves are ranked above honest customers (random = the thief rate, about 0.09)                           | **main metric**              |
| `top100_hits` | share of real thieves among the 100 meters the model flags first: what an inspector visiting 100 meters would find | first tie-breaker            |
| `f1`          | balance of precision and recall at the chosen threshold                                                            | second tie-breaker           |
| `roc_auc`     | ranking quality over all thresholds                                                                                | reported, not used to choose |

Accuracy is never reported: calling every customer honest already scores 91.5%.

**3. Randomness.** A stochastic SSL or unsupervised model (`Self-Training`, `IsolationForest`) is trained across 5 seeds (`0` to `4`) and reported as **mean ± std**. Deterministic graph/density/linear models (`LabelSpreading`, `LOF`) are run once.

**4. The F1 threshold.** Chosen on `val` as the threshold that maximises F1, then reused unchanged on `test`. F1 measured on `val` is therefore slightly optimistic. `pr_auc`, `top100_hits` and `roc_auc` don't depend on any threshold.

**5. A simple reference.** Every table also scores one feature used alone as a ranking, `lvl_std` (PR-AUC 0.253 on `val`). A model is only useful if it beats it.

**6. Where results go.** Cleaned SSL & Unsupervised result CSVs live in `report/results/` (`model_comparison_val.csv`, `v2_cv_and_val_comparison.csv`, `v3_cv_and_val_comparison.csv`, `v4_cv_and_val_comparison.csv`, `v3_final_test_results.csv`, etc.).

---

## 🏁 Model Selection Rule (Zero Pure-Supervised Models)

1. In v1 (13 features), candidate selection picks the **highest PR-AUC on `val`** (`evaluate()["pr_auc"]`), breaking ties by `top100_hits`, then `f1`. In v2–v4 (45D–1,085D), selection upgrades to **5-fold Stratified CV OOF `AP`** on `labelled`, verified on `val` (with v4 enforcing strict improvement on *both* CV OOF AP and Val AP).
2. The F1 and High-risk thresholds are frozen on **`val`**, never on `test`.
3. Every model trains and scores on **active customers only** (`active == True` in `split.csv`).
4. The **test set is evaluated once** per winning generation (`Self-Training, honest only` in v1; `v2_logreg_45feat` in v2; `v3_stacking_63feat` live in v3).

The rule was written before any result existed, so none of us can pick a rule that favours our own model.

**Outputs:** `report/results/model_comparison_val.csv` (`12` v1 SSL/Unsup models), `report/results/v3_cv_and_val_comparison.csv` (`13` v3 SSL/Unsup models), `report/results/v3_final_test_results.csv`, and `report/figures/day8_01_model_comparison.png`.

_Final validation decisions: in v1 (13D), **`Self-Training, honest only`** (`threshold=0.85`, 13 features) leads the 12 SSL & Unsupervised models (`0.2493 ± 0.0025` 5-seed PR-AUC, `0.2527` single-seed / `46.0%` Top-100); across all 39 SSL & Unsupervised candidates in v1–v4, **`v3_stacking_63feat`** (63D Representation SSL 5-model OOF stack) wins overall (`0.2527` CV OOF AP, `0.3386` Val AP, `62.0%` Val Top-100) and deploys live to production._

---

## 📊 Final Results (SSL + Unsupervised Benchmark & Test Runs)

We benchmarked **39 SSL and Unsupervised models** across four iterations (`12` v1 + `7` v2 + `13` v3 + `7` v4) on the `3,995` active `val` meters, and evaluated winning generation champions once on the sealed `7,914` active `test` meters (`713` thieves, `9.01%` base rate) via `src/predict.py`.

### Live Production Evaluation (`v3_stacking_63feat` vs. v1 SSL Baseline)

| Split / Model | Active meters | Thieves | Watch / High Cutoffs | AP / PR-AUC | Top-100 hits | ROC-AUC | F1 @ val thr | ECE / VacFA@High |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Validation (`v1 Self-Training honest`) | 3,995 | 361 (9.04%) | `0.6793` | 0.2527 PR-AUC | 46.0% (`5.1×`) | 0.7059 | 0.2955 | — |
| Test (`v1 Self-Training honest`) | 7,914 | 713 (9.01%) | `0.6793` | 0.2258 PR-AUC | 48.0% (`5.33×`) | 0.7089 | 0.2866 | — |
| Validation (**`v3_stacking_63feat`**) | 3,995 | 361 (9.04%) | `0.1314` / `0.3212` | **0.3386 AP** (`0.3372` PR) | **62.0%** (`6.86×`) | **0.7704** | **0.3706** | `0.0233` / `3.28%` |
| **Test (1 run, `v3_stacking_63feat`)** | **7,914** | **713 (9.01%)** | **`0.1314` / `0.3212`** | **0.3273 AP (`0.3261` PR)** | **69.0% (`7.66×`)** | **0.7680** | **0.3521** | **`0.0235` / `3.30%`** |

### Track-by-Track Validation Summary (v1 SSL & Unsupervised, 13 Features)

| Model (Nefsi Abdelouahab — Self-Training SSL) | PR-AUC | top100_hits | ROC-AUC |
| :--- | :--- | ---: | ---: |
| `lvl_std` alone (single-feature sanity floor) | 0.253 | 0.520 | — |
| Self-Training, threshold 0.70 (bidirectional) | 0.2086 ± 0.0043 | 0.348 | 0.7103 |
| Self-Training, threshold 0.85 (bidirectional) | 0.2114 ± 0.0037 | 0.368 | 0.6936 |
| **Self-Training, honest only (`threshold=0.85`)** | **0.2493 ± 0.0025** | **0.448** | **0.7051** |

| Model (Hathout Abdeslam — Graph Label Spreading SSL) | PR-AUC | top100_hits | ROC-AUC |
| :--- | :--- | ---: | ---: |
| **Label Spreading, extended `k` (`PowerTransformer, k=100, α=0.5`)** | **0.2338** | **0.430** | **0.6753** |
| Label Spreading (`PowerTransformer, k=20, α=0.8`) | 0.1943 | 0.340 | 0.6652 |
| Label Spreading (`PowerTransformer, k=30, α=0.8`) | 0.1910 | 0.380 | 0.6641 |
| Label Spreading (`PowerTransformer, k=10, α=0.8`) | 0.1778 | 0.320 | 0.6584 |
| Label Spreading (`StandardScaler, k=30, α=0.5`) | 0.1510 | 0.310 | 0.6131 |

| Model / Audit Analysis (Kebouchi Imad — Unsupervised & Audit ROI) | PR-AUC | top100_hits / Impact | Source |
| :--- | :--- | ---: | :--- |
| Isolation Forest, default (`n_estimators=100`, 0 labels) | 0.2245 ± 0.0033 | 43.6% Top-100 | `07_anomaly_detection` |
| **Isolation Forest, tuned (`n_estimators=200`, 0 labels)** | **0.2259 ± 0.0012** | **43.4% Top-100** (`64%` Top-50 in audit) | `07_anomaly_detection` |
| Local Outlier Factor, default (`StandardScaler, k=20`, 0 labels) | 0.1300 | 20.0% Top-100 | `07_anomaly_detection` |
| Local Outlier Factor, tuned (`StandardScaler, k=100`, 0 labels) | 0.1427 | 25.0% Top-100 | `07_anomaly_detection` |
| **Audit impact (`v3_stacking_63feat` vs random @ 50 / 100 / 500)** | — | **33 / 62 / 156 thieves** (vs 4.5 / 9 / 45.2) | `audit_impact_val.csv` |
| **Vacation false alarms (`n=518` val / test `VacFA@High`)** | — | **3.28% val / 3.30% test** (zero-label IF `5.60%` 54D) | `v3_final_test_results.csv` |

**Key findings:**

- **Wrapper SSL vs. confirmation bias:** Naive bidirectional Self-Training reinforces majority errors (`70–75%` wrong pseudo-thieves at `tau=0.70/0.85`), whereas restricting to **honest-only pseudo-labels** preserves calibration (`0.2493` val PR-AUC, `48.0%` Test Top-100).
- **Graph SSL prior dilution:** Label Spreading (`k=100, α=0.5` reaches `0.2338` val PR-AUC) suffers from minority prior dilution when only `250 / 27,704` nodes (`0.90%`) start labelled `1`.
- **Label-free cold start:** Tuned Isolation Forest achieves **`0.2259` PR-AUC** (`43.4%` Top-100, `64.0%` Top-50 in `audit_impact_val.csv`) with zero labels, answering cold-start utility deployments.
- **Unlabelled-pool representation & Conformal SSL unlock SOTA:** Feeding the 9 `unsup_*` features extracted strictly from the `24,988` unlabelled meters alongside 54 behavioral signals (`63D`) raises Test PR-AUC by **`+44.4%`** (`0.2258 -> 0.3261`) and Top-100 hits to **`69.0%` (`7.66×` random)** while holding vacation false alarms to **`3.30%`**.

| Model comparison (12 v1 SSL/Unsup candidates) | Audit budget efficiency (50 / 100 / 500) |
| :---: | :---: |
| ![All 12 candidates](report/figures/day8_01_model_comparison.png) | ![Audit budgets](report/figures/audit_01_budget_efficiency.png) |

| 5-fold CV calibration (63D SSL) | Exact SHAP importance (63D SSL) |
| :---: | :---: |
| ![CV calibration](report/figures/diag_01_cv_calibration.png) | ![SHAP global](report/figures/diag_02_shap_global.png) |

**Post-Audit 63D SSL Diagnostics (`src/ssl_diagnostics.py`, strictly on `labelled` / `val`):**

- **5-Fold Stratified CV & Calibration:** `v3_stacking_63feat` leads CV AP (`0.2819 ± 0.0561` fold mean, `0.2527` pooled OOF) and Val AP (`0.3386`, `0.0233` ECE, `3.28%` VacFA@High), while Conformal SSL LightGBM (`0.0083` ECE) and 63D LogReg (`0.0059` ECE) achieve minimal calibration error vs. unweighted wrapper Self-Training (`0.0813` ECE).
- **SHAP Audit (`shap`):** Exact TreeSHAP attributions rank `lvl_vol_30d`, `raw_longest_gap`, `lvl_std`, `raw_spike_ratio`, `tmp_autocorr_lag1`, and `unsup_pca_3` top-6 overall, with `unsup_knn30_dist` (#15) and `unsup_iforest_score` (#17) confirming the direct signal of unlabelled peer geometry.
- **Statistical Tests (`statistical_diagnostics_val.csv`):** Paired bootstrap (`B = 2,000`) confirms `v3_stacking_63feat` significantly beats zero-label Isolation Forest (`ΔAP = +0.1172, Holm p = .002`), 63D Graph Label Spreading (`ΔAP = +0.0849, Holm p = .002`), 63D Self-Training (`ΔAP = +0.0257, p = .035`), and 63D Representation LogReg (`ΔAP = +0.0247, p = .038`).

### SSL & Unsupervised v1 -> v2 -> v3 Upgrade Progression (Zero Pure-Supervised Models)

| Version | Winning SSL Model | Features | CV OOF AP | Val PR-AUC / AP | Val Top-100 | Test PR-AUC | Test Top-100 | Test ROC-AUC | Test VacFA@High |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **v1 (SSL)** | `Self-Training, honest only` (`thr=0.85`) | 13 | — | 0.2527 | 46.0% | 0.2258 | 48.0% (`5.33×`) | 0.7089 | — |
| **v2 (SSL)** | `v2_logreg_45feat` (`Rep. SSL LogReg`) | 45 | 0.2496 | 0.3048 AP | 53.0% | 0.2714 | 56.0% (`6.22×`) | 0.7349 | **2.82%** |
| **v3 (Live)** | **`v3_stacking_63feat`** (`63D Rep. SSL Stack`) | **63** | **0.2527** | **0.3386 AP** | **62.0%** | **0.3261** | **69.0% (`7.66×`)** | **0.7680** | 3.30% |

v3 additionally integrates Mondrian Split Conformal prediction sets (`90.06%` overall coverage), 1–2 feature counterfactual recourse, K-Means theft archetypes (`4` clusters), Graph Label Spreading + Isolation Forest 3-model SSL consensus, and PSI/KS batch drift monitoring.

### v4 SSL Ablation Study (`src/train_v4.py`, `report/results/v4_cv_and_val_comparison.csv`)

We evaluated **7 classical v4 SSL challengers** adding **14 frozen grid-residual peer features (`77D`)**, **1,008 deterministic MiniROCKET PPV features** (`src/minirocket_classical.py`), **3-seed bagging**, and **Conformal-Filtered SSL** under a strict dual promotion gate requiring a candidate to beat `v3_stacking_63feat` on **both** 5-fold CV OOF AP (`0.2527`) and Validation AP (`0.3386`) before touching `test`:

| Candidate | Features | CV OOF AP | CV Mean ± Std | Val AP | Val Top-100 | Val ROC-AUC | Val ECE | VacFA@High |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v3_stacking_63feat` (**Production**) | 63 | 0.2527 | 0.2819 ± 0.0561 | 0.3386 | **62.0%** | 0.7704 | 0.0233 | 3.28% |
| `v4_bagged_stack_77feat_rocket` | 77 + 1,008 | 0.2498 | 0.2805 ± 0.0604 | **0.3399** | 61.0% | **0.7847** | 0.0300 | **3.09%** |
| `v4_conformal_ssl_stack` (`alpha=0.05`) | 68 + 1,008 | **0.2566** | **0.2885 ± 0.0735** | 0.3316 | 58.0% | 0.7731 | **0.0110** | **3.09%** |

- **Key insight:** Adding grid residuals + MiniROCKET raised **Val AP** (`0.3386 -> 0.3399`) and **Val ROC-AUC** (`0.7704 -> 0.7847`), while Conformal SSL raised **CV OOF AP** (`0.2527 -> 0.2566`) and cut calibration error in half (`ECE 0.0110`). Because neither single challenger beat `v3_stacking_63feat` on **both** CV OOF AP and Validation AP simultaneously, the promotion gate kept `v3_stacking_63feat` live in production.

---

## 🚀 Getting Started

```bash
# 1. Clone repository
git clone https://github.com/habdeselam/smart-meter-theft-watchdog.git
cd smart-meter-theft-watchdog

# 2. Install Python dependencies (needs Python 3.13 + data/raw/data.csv)
pip install -r requirements.txt

# 3. Install Next.js frontend dependencies
cd frontend
npm install
cd ..

# 4. Run automated unit + FastAPI verification suite
python -m pytest -v

# 5a. Launch full-stack Next.js (:3000) + FastAPI (:8000) app (Windows PowerShell)
.\start_web.ps1

# 5b. Or launch manually in two terminals
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
cd frontend && npm run dev

# Optional: run legacy Streamlit UI
streamlit run app/app.py
```

---

## 🖥️ The Web App (Next.js + FastAPI, plus Legacy Streamlit)

The primary interface in [`frontend/`](frontend/) wraps [`backend/main.py`](backend/main.py) (`20` FastAPI endpoints) across six routes (`/` Overview, `/methodology` SSL Methodology & 63-Feature Catalog, `/models` 39-Model Benchmark Lab & Drift, `/queue` Batch Queue, Excel/CSV Dispatch Export & Sonelgaz ROI, `/inspector` Meter Forensics, Nearest Twin Curve Overlay, Tamper Lab & SQLite Field Case Workflow, and `/grid-3d` WebGL2 Digital Twin) while preserving the PDF ticket generator (`app/ticket.py`) and legacy Streamlit pages in `app/`.

### Meter inspector (Nefsi Abdelouahab)

Pick one meter in the sidebar (search a `CONS_NO`, upload a CSV in the `data.csv` format, or click an example), then read the page from top to bottom:

| Section                       | What it shows                                                                                                                                                                                                                                                                    |
| :---------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Header**                    | The meter ID, its period, and the dataset label when the file has one (for checking only, the model never sees it)                                                                                                                                                               |
| **Status row**                | **Theft risk** (see below), **Activity** (`is_active()`), and **Measured days**: the share of days with a real reading                                                                                                                                                           |
| **Consumption over time**     | Daily kWh: measured days as a solid line, days filled by `clean()` as a dotted line over grey bands, the 30-day mean (measured days only), capped spikes (hover for the raw value) and the longest low-use run of 7 days or more                                                 |
| **Month by month**            | Mean daily kWh per month, one line per year (light = oldest), so a month is compared with the same month of another year and the summer peak cancels out. Hollow markers: months with less than 50% real readings. Next to it, a heatmap of the share of real readings per month |
| **Data quality**              | Missing readings, longest gap, first reading, negative readings, capped spikes and zero days, plus a table of what `clean()` changed, rule by rule                                                                                                                               |
| **Compared with all meters**  | The percentile of each of the 13 model features among the active meters of `features.csv` (50 = a typical meter), split into `lvl_` and `drop_` features. Orange beyond the 5th / 95th percentile. Descriptive only, not a theft score                                           |
| **Observations & PDF ticket** | Short factual rules (late start, gaps ≥ 30d, low run & recovery, YoY ≥ 20% change, zero days, spikes, extreme percentiles) plus one-click **Download inspection ticket (PDF)** (`app/ticket.py`)                                                                                 |

The "Compared with all meters" section uses `data/processed/features.csv` and `split.csv` (built by `notebooks/03_feature_table.ipynb`).

**Theft risk has three live states (never inventing a number):**

1. **Scored (live):** probability from `src/predict.py` (`v3_stacking_63feat`) and calibrated tier from `RISK_CUTOFFS` in `app/utils.py` (`Low < 0.1314`, `Watchlist [0.1314, 0.3212)`, `High >= 0.3212`).
2. **Not scorable:** the meter is all zeros after `clean()`, so no model can score it.
3. **Not connected (fallback):** only if `predict()` raises `NotImplementedError`.

The longest low-use run follows the same rule as `drop_longest_low_run` and `drop_recovery_index` in `src/features_consumption_drop.py` (checked on 500 meters: identical). If that rule changes, update `longest_low_run()` in `app/utils.py` too.

|                     Live Meter Inspector                     |             Live Batch Ranking (`val` scope)             |
| :----------------------------------------------------------: | :------------------------------------------------------: |
| ![Meter Inspector](docs/images/meter_inspector_overview.png) | ![Batch ranking](docs/images/batch_ranking_overview.png) |

### Home page & Batch ranking (Hathout Abdeslam)

- **Home page (`app/app.py`):** Summarizes dataset scale, theft prevalence, 63 engineered SSL features, live `predict()` connection status, and the dynamic 12-model SSL & Unsupervised validation leaderboard from `report/results/model_comparison_val.csv`, with direct links to both tool pages.
- **Batch ranking (`app/pages/2_Batch_Ranking.py`):** Scores a dataset batch (default: Validation set `val`, keeping `test` closed; or 500 / 2,000 / all meters) or an uploaded CSV via `src/predict.py`, excluding all-zero meters (`Not scorable`). Displays live **Top-100 (`62.0%` val / `69.0%` test)** and **Budget-K** hit rates (`7.66×` lift), probability distribution, audit efficiency lift curve, a filterable/sortable priority queue with CSV export, and quick links to inspect flagged meters in the Meter Inspector.

|       Home page & validation leaderboard        |                    Month-by-month & data quality                     |
| :---------------------------------------------: | :------------------------------------------------------------------: |
| ![Home overview](docs/images/home_overview.png) | ![Month by month](docs/images/meter_inspector_month_and_quality.png) |

### Visual rules

| Role                        | Colour                                       | Use                                                                                        |
| :-------------------------- | :------------------------------------------- | :----------------------------------------------------------------------------------------- |
| Page / cards / sidebar      | `#F5F7FA` / `#FFFFFF` / `#FFFFFF`            | backgrounds                                                                                |
| Text / secondary text       | `#1B2330` / `#5F6B7A`                        | text                                                                                       |
| Accent, consumption         | `#257DE0`                                    | buttons, the consumption line                                                              |
| Trend / filled values       | `#0E3D7E` / `#84B9F3`                        | 30-day mean / values filled by `clean()`                                                   |
| Attention                   | `#F47230`                                    | capped spikes, low-use run, data-quality issues, features beyond the 5th / 95th percentile |
| Years, oldest → newest      | `#84B9F3` → `#257DE0` → `#0F4A96`            | month-by-month lines                                                                       |
| Share of real readings      | `#EEF1F5` (none), then `#CCE3FD` → `#1757AC` | availability heatmap                                                                       |
| Risk Low / Watchlist / High | `#0AAC23` / `#FBB315` / `#DC3C3D`            | **reserved for the risk level**, always with an icon and a label                           |

The theme lives in `.streamlit/config.toml`, and the chart colours in `COLORS` in `app/charts.py`. A new page should reuse both, so the app keeps one look.

---

## 📦 Dataset

**SGCC dataset** (State Grid Corporation of China): 42,372 customers, one kWh reading per day for 1,034 days (1 Jan 2014 – 31 Oct 2016), with a `FLAG` label (0 = honest, 1 = theft; 3,615 thieves, 8.53%).

The `data/` folder is gitignored, so each of us downloads the data locally:

1. Download `data.z01`, `data.z02` and `data.zip` from <https://github.com/henryRDlab/ElectricityTheftDetection> into `data/raw/`.
2. Open `data.zip` with **7-Zip** or **WinRAR** to extract `data.csv` (175 MB). Windows' built-in zip cannot open split archives.
3. Check: `pd.read_csv("data/raw/data.csv").shape` must be `(42372, 1036)`.
4. Confirm it is the identical file. In PowerShell, `Get-FileHash data\raw\data.csv -Algorithm SHA256` must print `99F8FD315626B1F729A9A03A97CB52ED097AB4D43E5771E21554C9E0C369B9B7`.

### ✅ Which copy we use: the original, not the Kaggle re-upload

We use the original `data.csv` published by the dataset's authors. **Do not use the Kaggle upload `bensalem14/sgcc-dataset`** (`data set.csv` + `datasetsmall.csv`). We compared it with the original cell by cell:

|                          | Original (GitHub)                                       | Kaggle `bensalem14`                                                       |
| :----------------------- | :------------------------------------------------------ | :------------------------------------------------------------------------ |
| Readings and labels      | ✅ correct                                              | ✅ the same, rows reordered                                               |
| Customer IDs (`CONS_NO`) | ✅ correct                                              | ❌ attached to the wrong rows: 6,190 IDs carry a different label          |
| Source                   | ✅ published by the authors we cite                     | ⚠️ unofficial re-upload that introduced the ID error                      |
| Fits our code            | ✅ `clean()` and this README are written for its layout | ❌ different layout: dates first as `1/1/2014`, `CONS_NO` and `FLAG` last |
| Dates in order           | ❌ no, `clean()` re-sorts them                          | ✅ yes                                                                    |
| Download                 | ⚠️ 3 parts, needs 7-Zip                                 | ✅ one file                                                               |

**Why the original:**

1. **Correct IDs matter for the app.** The meter inspector page searches by `CONS_NO`. With the Kaggle file, an ID shows another customer's readings, and nobody would notice.
2. **It's the source we cite** (Zheng et al., 2018, below), which is easy to defend at the defense.
3. **Kaggle's advantages are small.** Re-sorting the dates is already part of `clean()`. The original is also on Kaggle as a single file in `chabdullah31222/sgcc-electricity-theft-detection-dataset`, `sreen28g10/electricity-theft-detection` and `akshatrailaddha/electricity-theft-detection-dataset` (same size; not checked byte for byte, so use the SHA-256 check above).
4. **Never mix the two files.** With the same seed, `make_split()` would pick different customers, and joining features to labels by `CONS_NO` would mislabel about 6,190 customers.

`datasetsmall.csv` is **not** a sample of the dataset: it holds only 26 days (1–26 Jan 2014), too short for drop and recovery features. For quick tests, take a random sample of customers from the full file.

⚠️ The date columns in `data.csv` are sorted as text (`2014/1/1`, `2014/1/10`, …). Re-sort them by date before any time-based work.

### 🧮 The shared feature table

Run `notebooks/03_feature_table.ipynb` once after downloading the data. It writes two files to `data/processed/` (gitignored, never committed):

| File           | Content                                                                                             |
| :------------- | :-------------------------------------------------------------------------------------------------- |
| `features.csv` | 42,372 customers × the 13 features of `build_features()`, indexed by `CONS_NO`                      |
| `split.csv`    | `split` (`test` / `val` / `labelled` / `unlabelled`, from `make_split()` with seed 42) and `active` |

Load them in a model notebook, together with the labels from the raw file:

```python
features = pd.read_csv("../data/processed/features.csv", index_col="CONS_NO")
split = pd.read_csv("../data/processed/split.csv", index_col="CONS_NO")
labels = pd.read_csv("../data/raw/data.csv", usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
train = split["split"].eq("labelled") & split["active"]
```

**`active` is False for the 2,759 customers who are all zeros after `clean()`** (1.74% thieves). Their rows are identical, so no model can separate them: always filter them out with `split["active"]`, in training and in evaluation. `make_split()` itself is unchanged.

**Citation (required by the dataset authors):** Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for Electricity-Theft Detection to Secure Smart Grids", _IEEE Transactions on Industrial Informatics_, vol. 14, no. 4, pp. 1606–1615, 2018.

---

## 📄 License

Released under the [MIT License](LICENSE), © 2026 Nefsi Abdelouahab and Hathout Abdeslam. The SGCC dataset is not part of this repository and keeps its own terms: cite its authors as above.
