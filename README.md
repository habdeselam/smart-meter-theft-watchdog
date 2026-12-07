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
| Classical ML (v3)  | `scikit-learn` (`StackingClassifier`, `HistGradientBoosting`, `CalibratedClassifierCV`, `IsolationForest`, `PowerTransformer`, `KMeans`), `LightGBM`, `CatBoost`, `XGBoost`, `shap`, Mondrian Conformal |
| Classical ML (v1)  | `RandomForestClassifier`, `SelfTrainingClassifier` (Nefsi Abdelouahab), k-NN and `LabelSpreading` (Hathout Abdeslam), `IsolationForest` and `LocalOutlierFactor` (Kebouchi Imad)              |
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
│   ├── 04_random_forest_baseline.ipynb    # Random Forest on 10% labels  [Nefsi]
│   ├── 04b_knn_baseline.ipynb             # k-NN baseline + tie-inflation audit  [Hathout]
│   ├── 05_self_training.ipynb             # Self-Training + pseudo-label analysis  [Nefsi]
│   ├── 05b_label_spreading.ipynb          # Label Spreading k x alpha + transduction audit  [Hathout]
│   ├── 06_features_comparison.ipynb       # feature sets, miss_gap_ratio  [Nefsi]
│   ├── 06b_rf_100pct_upper_bound.ipynb    # 100%-labels Random Forest upper bound  [Hathout]
│   ├── 07_anomaly_detection.ipynb         # Isolation Forest & LOF, no labels  [Kebouchi]
│   ├── 08_audit_impact.ipynb              # inspection budget, vacation false alarms  [Kebouchi]
│   ├── 09_model_comparison.ipynb          # final 17-model comparison, selection rule & single test run  [together]
│   └── 10_calibrated_cv_shap_stats.ipynb  # 5-fold CV, calibration, SHAP attributions & statistical tests
├── models/                  # Exported v1/v2/v3 model bundles (.joblib, .npz, metadata JSON)
├── backend/                 # FastAPI REST service wrapping v3 ML, forensics, ROI, drift & case tracker
│   ├── main.py              # REST endpoints (/api/overview, /api/meters/*/forensics|series, /api/batch/*|export, /api/cases/*, /api/drift/*, /api/active-learning/*)
│   ├── case_store.py        # SQLite persistent field-audit case tracker (`queued -> dispatched -> confirmed_theft | false_alarm`)
│   └── data_store.py        # Cached SGCC data index, validation predictions & chart-ready series builder
├── frontend/                # Next.js 15 + Tailwind v4 + Recharts Utility Control Room web app
│   ├── next.config.ts       # /api/* proxy rewrite to FastAPI (:8000)
│   └── src/                 # App Router pages (/, /queue, /inspector, /active-learning, /models) & typed API client
├── src/                     # Shared classical ML modules (v1 team base + v2/v3 upgrades)
│   ├── __init__.py          # Index of the shared functions and their due days
│   ├── preprocessing.py     # clean(): date order, gap filling, negatives, spikes  [Nefsi]
│   ├── split.py             # make_split(): test / validation / labelled / unlabelled  [Hathout]
│   ├── evaluation.py        # evaluate(): PR-AUC, F1, ROC-AUC, top-100 hits  [Hathout]
│   ├── features_level.py    # features_level(): level & volatility features  [Nefsi]
│   ├── features_consumption_drop.py  # features_consumption_drop(): drop, recovery & seasonality features  [Hathout]
│   ├── features.py          # build_features(): joins both v1 feature sets  [together]
│   ├── features_v2.py       # 36 vectorized per-customer behavioral/spectral/CUSUM features + clean aligner
│   ├── features_v3.py       # 54 behavioral features (drop episodes, zero streaks, MoM jumps, quartiles)
│   ├── features_v4.py       # 68 grid-residual features (14 frozen daily-median peer/heatwave signals)
│   ├── minirocket_classical.py # Deterministic 84-kernel additive Numba MiniROCKET PPV extractor (1,008 features)
│   ├── ensemble_v4.py       # Picklable multi-branch classical stack + seed-bagging wrappers
│   ├── unsupervised_features.py  # IsolationForest, PCA, K-Means & 30-NN features fit on unlabelled pool
│   ├── forensics.py         # Tamper-onset estimator, TreeSHAP drivers, nearest twins & consensus
│   ├── archetypes.py        # 4 K-Means theft archetype profiles
│   ├── conformal.py         # Mondrian Split Conformal prediction sets & finite-sample p-values
│   ├── counterfactuals.py   # Minimal 1- or 2-feature behavioral counterfactual solver
│   ├── monitoring.py        # Batch PSI/KS drift monitor & Sonelgaz DZD audit ROI optimizer
│   ├── active_learning.py   # Query samplers (uncertainty/high-risk/disagreement) & <1s live retrain
│   ├── early_detection.py   # Prefix-horizon evaluation (90d to 1,034d)
│   ├── train_v2.py          # v2 benchmark & bundle builder
│   ├── train_v3.py          # v3 CatBoost + Stacking benchmark & bundle builder
│   ├── train_v4.py          # v4 20-candidate ablation benchmark & strict promotion gate
│   └── predict.py           # Production inference (v3 -> v2 -> v1 fallback)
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
| **Nefsi Abdelouahab** | **Self-Training**                    | Data-quality analysis, cleaning pipeline (`clean()`), level & volatility features, Random Forest baseline, Self-Training, meter inspector app page.                                                                                                                |
| **Hathout Abdeslam**  | **Label Spreading**                  | Behaviour analysis, label hiding & metrics (`make_split()`, `evaluate()`), drop & recovery features, kNN baseline, Label Spreading, 100%-labels run, batch ranking page and home page.                                                                             |
| **Kebouchi Imad**     | **Anomaly detection & audit impact** | Isolation Forest and Local Outlier Factor trained with **no labels** (answers "do we need labels at all?"), audit-impact analysis (thieves found per inspection budget, false alarms on vacation-like honest meters), optional inspection ticket (PDF) in the app. |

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

**3. Randomness.** A model with randomness (Random Forest, Self-Training) is trained with 5 seeds (`0` to `4`) and reported as **mean ± std**. With only about 250 labelled thieves, one run can move by several thousandths, so a gap smaller than about 2 std is not a real difference. Deterministic models (kNN, Label Spreading) are run once.

**4. The F1 threshold.** Chosen on `val` as the threshold that maximises F1, then reused unchanged on `test`. F1 measured on `val` is therefore slightly optimistic. `pr_auc`, `top100_hits` and `roc_auc` don't depend on any threshold.

**5. A simple reference.** Every table also scores one feature used alone as a ranking, `lvl_std` (PR-AUC 0.253 on `val`). A model is only useful if it beats it.

**6. Where results go.** One CSV per notebook in `report/results/` (for example `student_a_random_forest_val.csv`; the file prefixes `student_a_` / `student_b_` / `student_c_` stand for Nefsi Abdelouahab / Hathout Abdeslam / Kebouchi Imad), with the columns `model`, `settings`, `pr_auc`, `pr_auc std`, `top100_hits`, `f1 at 0.5`, `roc_auc`, `f1 threshold`. The Day 8 comparison table is built from these files by `notebooks/09_model_comparison.ipynb`. `*.csv` is gitignored, so add them with `git add -f`.

---

## 🏁 Model Selection Rule (agreed on Day 5, before any model was trained)

1. The best model has the **highest PR-AUC on the validation set** (`evaluate()["pr_auc"]`).
2. Ties are broken by **`top100_hits`**, then by **`f1`**.
3. The F1 threshold is chosen on the **validation set**, never on the test set.
4. The **test set is used once**, on Day 8, only to report the final numbers of the chosen model.
5. Every model is trained and scored on **active customers only** (`active == True` in `split.csv`, see below), so all scores are computed on the same population.

The rule was written before any result existed, so none of us can pick a rule that favours our own model.

**`notebooks/09_model_comparison.ipynb` applies it.** It reads every `report/results/student_*_val.csv`, so rerun it each time a teammate pushes a file; nothing in it needs editing.

- **What can win:** it separates the **candidates** from the **reference** (`lvl_std` alone) and the **experiments** (the features comparison, the 100%-labels upper bound), which can't win. It merges rows with identical scores (the same model reported in two files).
- **Two readings of the rule:** the **strict** one (highest mean PR-AUC) and the one **with noise** (models within 2 std of the best are tied, and `top100_hits` then F1 decide). If they disagree, the team decides before the test run.
- **Tie warning:** it flags any model whose PR-AUC looks good while its ROC-AUC is near 0.5 (tied scores).
- **Outputs:** `report/results/model_comparison_val.csv` and `report/figures/day8_01_model_comparison.png`.
- **The Day 8 checklist** is at the end of the notebook.

_Final validation decision (`notebooks/09_model_comparison.ipynb` across all 17 candidate models from all 3 tracks): `k-NN, tuned` (`PowerTransformer, k=150, weights=distance`, Hathout Abdeslam) wins unanimously under both strict (`0.2678` PR-AUC, `0.580` `top100_hits`, `0.7070` ROC-AUC) and 2-std noise readings._

---

## 📊 Final Results (Validation & Single Untouched Test Run)

All three modeling tracks are complete (`17` unique candidate models evaluated on the `3,995` active `val` meters). The single untouched `test` evaluation was executed **once** on the `7,914` active `test` meters (`713` thieves, `9.01%` base rate) through `src/predict.py`.

### Final Test-Set Evaluation (Single Run — Winning Model Only)

| Split            | Active meters |     Thieves     | Decision threshold |        PR-AUC        |    Top-100 hits     |  ROC-AUC   | F1 @ val thr | High tier (`>= 0.1724`) | Watchlist (`[0.1448, 0.1724)`) |
| :--------------- | :-----------: | :-------------: | :----------------: | :------------------: | :-----------------: | :--------: | :----------: | :---------------------: | :----------------------------: |
| Validation       |     3,995     |   361 (9.04%)   |      `0.1448`      |      **0.2678**      | **58.0%** (`6.4×`)  | **0.7070** |  **0.3007**  |   **58.0%** (58/100)    |         22.5% (34/151)         |
| **Test (1 run)** |   **7,914**   | **713 (9.01%)** |    **`0.1448`**    | **0.2267** (`2.52×`) | **50.0%** (`5.55×`) | **0.6958** |  **0.2284**  |   **44.1%** (71/161)    |       **20.5%** (65/317)       |

### Track-by-Track Validation Summary

| Model (Nefsi Abdelouahab)                        | PR-AUC            | top100_hits | Notebook |
| :----------------------------------------------- | :---------------- | ----------: | :------- |
| `lvl_std` alone (reference)                      | 0.253             |        0.52 | `04`     |
| Random Forest, default                           | 0.211 ± 0.003     |        0.40 | `04`     |
| **Random Forest, tuned** (`min_samples_leaf=50`) | **0.253 ± 0.003** |        0.45 | `04`     |
| Self-Training, threshold 0.70 / 0.85             | 0.209 / 0.211     | 0.35 / 0.37 | `05`     |
| Self-Training, honest pseudo-labels only         | 0.249 ± 0.003     |        0.45 | `05`     |
| Random Forest, `lvl_` features only              | 0.235 ± 0.003     |        0.43 | `06`     |

| Model (Hathout Abdeslam)                                         | PR-AUC        | top100_hits | Notebook |
| :--------------------------------------------------------------- | :------------ | ----------: | :------- |
| k-NN, default (`StandardScaler, k=5, uniform`)                   | 0.152         |        0.31 | `04b`    |
| k-NN, tuned (`StandardScaler, k=300, distance`)                  | 0.255         |        0.57 | `04b`    |
| **k-NN, tuned (`PowerTransformer, k=150, distance`)**            | **0.268**     |    **0.58** | `04b`    |
| Label Spreading, best roadmap (`PowerTransformer, k=20, α=0.8`)  | 0.194         |        0.34 | `05b`    |
| Label Spreading, extended `k` (`PowerTransformer, k=100, α=0.5`) | 0.234         |        0.43 | `05b`    |
| Random Forest, 100% labels (tuned, experiment)                   | 0.320 ± 0.003 |        0.56 | `06b`    |

| Model / Audit Analysis (Kebouchi Imad)                                 | PR-AUC            |                        top100_hits / Impact | Notebook |
| :--------------------------------------------------------------------- | :---------------- | ------------------------------------------: | :------- |
| Isolation Forest, default (`n_estimators=100, auto, 1.0`, 0 labels)    | 0.225 ± 0.003     |                               43.6% Top-100 | `07`     |
| **Isolation Forest, tuned (`n_estimators=200, auto, 1.0`, 0 labels)**  | **0.226 ± 0.001** |              **43.4% Top-100** (68% Top-50) | `07`     |
| Local Outlier Factor, default (`StandardScaler, k=20`)                 | 0.130             |                               20.0% Top-100 | `07`     |
| Local Outlier Factor, tuned (`StandardScaler, k=100`)                  | 0.143             |                               25.0% Top-100 | `07`     |
| **Audit impact (Budgets 50 / 100 / 500, `k-NN` vs random)**            | —                 | **30 / 58 / 128 thieves** (vs 4.5 / 9 / 45) | `08`     |
| **Vacation-like honest false alarms (`n=518`, `k-NN High >= 0.1724`)** | —                 |           **4.25%** (vs 41.70% RF balanced) | `08`     |

**Key findings:**

- With 10% of the labels, the tuned Random Forest only matches `lvl_std` alone (`0.253`), whereas scaling skewed features with `PowerTransformer` and smoothing over `k=150` distance-weighted neighbours lifts `k-NN` to **0.268 PR-AUC** (**58% Top-100 hits** on `val`, **50% Top-100 hits** and **0.227 PR-AUC** on untouched `test`).
- Self-Training makes it worse: its pseudo-thieves are wrong 70–75% of the time (confirmation bias).
- Label Spreading also trails its supervised k-NN baseline (0.194 roadmap / 0.234 extended `k` vs 0.268): under 9% thief prevalence and overlapping 13D features, diffusion dilutes minority scores toward the honest prior (74–78% false pseudo-thieves at `k=20`).
- **Label-free anomaly detection works for cold starts:** Tuned Isolation Forest hits **0.226 PR-AUC** (`43.4%` Top-100 hits; `34/50` in the Top 50) using zero theft labels, while LOF (`0.143`) struggles with global density in 13D.
- **Audit ROI & vacation safety:** `k-NN, tuned` recovers `58` thieves per `100` inspections (`6.4×` random) while keeping false alarms on the `518` vacation-like honest meters to **4.25%** at `High` (`>= 0.1724`), vs **41.70%** for uncalibrated class-balanced RF.
- Both feature families are needed: removing the `drop_` features costs `0.018` PR-AUC. With `100%` of training labels (`2,493` thieves), Random Forest reaches **0.320 ± 0.003 PR-AUC**, quantifying the `+0.067` ceiling of label scarcity.

|               Model comparison (all 17 candidates)                |            Audit budget efficiency (50 / 100 / 500)             |
| :---------------------------------------------------------------: | :-------------------------------------------------------------: |
| ![All 17 candidates](report/figures/day8_01_model_comparison.png) | ![Audit budgets](report/figures/audit_01_budget_efficiency.png) |

|               k-NN tuning across scalers               |                   Unsupervised IF vs LOF comparison                    |
| :----------------------------------------------------: | :--------------------------------------------------------------------: |
| ![k-NN tuning](report/figures/knn_01_tuning_curve.png) | ![Anomaly detection comparison](report/figures/anom_02_comparison.png) |

**Post-Audit Diagnostics ([`10_calibrated_cv_shap_stats.ipynb`](notebooks/10_calibrated_cv_shap_stats.ipynb), strictly on `labelled + val`):**

- **5-Fold Stratified CV & Calibration (`scikit-learn`):** CV AP (`0.230 ± 0.053` for `k-NN, tuned`) predicts untouched test performance (`0.227`) far better than static `val` (`0.270`); `PowerTransformer + LogisticRegression` leads 5-fold CV (`0.251 ± 0.051` AP) with best calibration (`Brier = 0.0752`, `ECE = 0.0078`). Sigmoid `CalibratedClassifierCV` cuts class-balanced RF's vacation false alarms (`p >= 0.20`) from `98.7%` down to `11.0%` (`McNemar p = 7.35e-40`).
- **SHAP Audit (`shap`):** Exact additive explanations (`err <= 3.5e-6`) show global risk is driven by `lvl_vol_30d`, `lvl_std`, and `lvl_mean`, while `High`-tier vacation false positives stem from `drop_regime_shift` (`+0.0211` mean SHAP vs `+0.0112` in thieves) overpowering `drop_recovery_index` (`#13` rank).
- **Statistical Tests (`statistical-analysis`):** Paired bootstrap (`B = 2,000`) confirms `k-NN, tuned` significantly beats `HistGradientBoosting` (`ΔAP = +0.042, p = .027`) and `Isolation Forest` (`ΔAP = +0.042, p = .012`), ties `Logistic Regression` (`ΔAP = -0.001, p = .962`), and leads Top-100 hits (`58%` vs `48%`).

### Classical ML v1 -> v2 -> v3 Upgrade Progression (100% Classical, Zero Deep Learning)

| Version | Winning Model | Features | CV OOF AP | Val PR-AUC | Val Top-100 | Test PR-AUC | Test Top-100 | Test ROC-AUC | Test VacFA@High |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **v1 (Course)** | `k-NN, tuned` (`PowerTransformer, k=150`) | 13 | 0.2300 | 0.2678 | 58.0% | 0.2267 | 50.0% (`5.55×`) | 0.6958 | 4.25% (`val`) |
| **v2** | `v2_lgbm_36feat` (Calibrated LightGBM) | 36 | 0.2441 | 0.3201 | 56.0% | 0.3109 | **69.0%** (`7.66×`) | 0.7614 | **2.73%** |
| **v3 (Live)** | `v3_stacking_54feat` (`LGBM+CatBoost+XGB+HGB+LogReg -> LogReg`) | 54 | **0.2542** | **0.3319** | **60.0%** | **0.3254** | 68.0% (`7.55×`) | **0.7693** | 3.01% |

v3 additionally integrates leak-free `unlabelled` geometry (`63D`), K-Means theft archetypes (`4` clusters), Mondrian Split Conformal prediction sets, 1–2 feature counterfactual recourse, PSI/KS batch drift monitoring, Sonelgaz DZD audit ROI curves, and <1s human-in-the-loop active learning.

### v4 Classical ML Ablation Study (`src/train_v4.py`, `report/results/v4_cv_and_val_comparison.csv`)

We also evaluated **20 classical v4 architectures** adding **14 frozen grid-residual peer features (`68D`)**, **1,008 deterministic MiniROCKET PPV features** (`src/minirocket_classical.py`), **3-seed bagging**, and **Conformal-Filtered Semi-Supervised Learning** under a strict promotion gate requiring a candidate to beat `v3_stacking_54feat` on **both** 5-fold CV OOF AP (`0.2542`) and Validation AP (`0.3331`) before touching `test`:

| Candidate | Features | CV OOF AP | CV Mean ± Std | Val AP | Val Top-100 | Val ROC-AUC | Val ECE | VacFA@High |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v3_stacking_54feat` (**Production**) | 54 | 0.2542 | 0.2786 ± 0.0491 | 0.3331 | 60.0% | 0.7697 | 0.0230 | 3.09% |
| `v4_stack_68feat_rocket` | 68 + 1,008 | 0.2478 | 0.2778 ± 0.0650 | **0.3409** | **62.0%** | 0.7821 | 0.0301 | **2.70%** |
| `v4_multiseed_bagged_stack_rocket` | 68 + 1,008 | 0.2512 | 0.2831 ± 0.0654 | 0.3399 | **62.0%** | 0.7822 | 0.0294 | **2.70%** |
| `v4_bagged_stack_77feat_rocket` | 77 + 1,008 | 0.2498 | 0.2805 ± 0.0604 | 0.3399 | 61.0% | **0.7847** | 0.0300 | 3.09% |
| `v4_conformal_ssl_stack` (`alpha=0.05`) | 68 + 1,008 | **0.2566** | **0.2885 ± 0.0735** | 0.3316 | 58.0% | 0.7731 | **0.0110** | 3.09% |

- **Key insight:** Grid-residual features + MiniROCKET improved **Validation AP** (`0.3331 -> 0.3409`), **Val Top-100** (`60% -> 62%`), and **Val ROC-AUC** (`0.7697 -> 0.7847`) while cutting vacation false alarms to `2.70%`; Conformal SSL improved **CV OOF AP** (`0.2542 -> 0.2566`) and halved calibration error (`ECE 0.0110`). Because no single model simultaneously beat v3 on **both** pooled CV OOF AP and Validation AP, the promotion gate kept `v3_stacking_54feat` in production and left `test` untouched.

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

The primary interface in [`frontend/`](frontend/) wraps [`backend/main.py`](backend/main.py) across five routes (`/` Overview, `/queue` Batch Queue, Excel/CSV Dispatch Export & Sonelgaz ROI, `/inspector` Meter Forensics, Nearest Twin Curve Overlay, Tamper Lab & SQLite Field Case Workflow, `/active-learning` Confirmed Audit Sync & Retrain, `/models` Drift & Model Benchmarks) while preserving the PDF ticket generator (`app/ticket.py`) and legacy Streamlit pages in `app/`.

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

1. **Scored (live):** probability from `src/predict.py` and calibrated tier from `RISK_CUTOFFS` in `app/utils.py` (`Low < 0.1448`, `Watchlist [0.1448, 0.1724)`, `High >= 0.1724`).
2. **Not scorable:** the meter is all zeros after `clean()`, so no model can score it.
3. **Not connected (fallback):** only if `predict()` raises `NotImplementedError`.

The longest low-use run follows the same rule as `drop_longest_low_run` and `drop_recovery_index` in `src/features_consumption_drop.py` (checked on 500 meters: identical). If that rule changes, update `longest_low_run()` in `app/utils.py` too.

|                     Live Meter Inspector                     |             Live Batch Ranking (`val` scope)             |
| :----------------------------------------------------------: | :------------------------------------------------------: |
| ![Meter Inspector](docs/images/meter_inspector_overview.png) | ![Batch ranking](docs/images/batch_ranking_overview.png) |

### Home page & Batch ranking (Hathout Abdeslam)

- **Home page (`app/app.py`):** Summarizes dataset scale, theft prevalence, engineered features, live `predict()` connection status, and the dynamic 17-model validation leaderboard from `report/results/student_*_val.csv`, with direct links to both tool pages.
- **Batch ranking (`app/pages/2_Batch_Ranking.py`):** Scores a dataset batch (default: Validation set `val`, keeping `test` closed; or 500 / 2,000 / all meters) or an uploaded CSV via `src/predict.py`, excluding all-zero meters (`Not scorable`). Displays live **Top-100 (`58.0%`)** and **Budget-K** hit rates (`6.4×` lift), probability distribution, audit efficiency lift curve, a filterable/sortable priority queue with CSV export, and quick links to inspect flagged meters in the Meter Inspector.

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
