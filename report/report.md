# Smart Meter Electricity Theft & Consumption Anomaly Watchdog using Semi-Supervised Learning

### Transforming 42,372 Daily Smart-Meter Series into Field-Ready Theft Predictions for Electricity Utilities

**Course:** Machine Learning Mini-Project · **Institution:** École Nationale Supérieure d'Informatique Sidi-Bel-Abbès (ESI-SBA)  
**Academic Year:** 2026-2027 · **Learning Paradigm:** Semi-Supervised Learning (10% labelled / 90% unlabelled)  
**Group Members:** Hathout Abdeselam · Nefsi Abdelwaheb · Kebouchi Bouzid Imad Eddine  
**GitHub Repository:** [https://github.com/habdeselam/smart-meter-theft-watchdog](https://github.com/habdeselam/smart-meter-theft-watchdog)

> **About This Report.** This document is the Markdown companion to [Smart_Meter_Watchdog_Report.pdf](Smart_Meter_Watchdog_Report.pdf) (typeset in Typst from [report.typ](report.typ)). Every number, table, and figure comes directly from verified repository pipelines (`notebooks/01` to `10`, `src/train_v2.py`, `src/train_v3.py`, `src/train_v4.py`, `report/results/*.csv`, and `models/model_v3_meta.json`).

---

## Table of Contents

1. [Business Motivation and Value for Electricity Utilities](#1-business-motivation-and-value-for-electricity-utilities)
2. [Raw Data, Quality Audit, and Cleaning Pipeline](#2-raw-data-quality-audit-and-cleaning-pipeline)
3. [Feature Engineering: From 1,035 Daily Columns to 54 Behavioral Features](#3-feature-engineering-from-1035-daily-columns-to-54-behavioral-features)
4. [Semi-Supervised Learning Setup, Data Splitting, and Evaluation](#4-semi-supervised-learning-setup-data-splitting-and-evaluation)
5. [First-Generation Models on 13 Features (v1)](#5-first-generation-models-on-13-features-v1)
6. [Feature Expansion, Gradient Boosting, and Stacking (v2, v3, and v4)](#6-feature-expansion-gradient-boosting-and-stacking-v2-v3-and-v4)
7. [Master Model Comparison and Winner Selection](#7-master-model-comparison-and-winner-selection)
8. [Operational Intelligence and Field Safeguards](#8-operational-intelligence-and-field-safeguards)
9. [Deployed System and Field Workflow](#9-deployed-system-and-field-workflow)
10. [Conclusion, Limitations, and Utility Rollout Roadmap](#10-conclusion-limitations-and-utility-rollout-roadmap)
11. [GitHub Repository](#11-github-repository)
12. [References](#12-references)

---

## 1. Business Motivation and Value for Electricity Utilities

### 1.1 Why Electricity Theft Detection Matters
Electricity distribution utilities worldwide face persistent operational and financial strain from clandestine line tapping and meter bypassing. As smart metering rolls out across urban and semi-urban feeders, utilities collect millions of daily kilowatt-hour (kWh) readings. Without automated ranking, however, field inspectors still rely on manual tips or uniform door-to-door checks that recover very little stolen energy relative to technician labor costs.

We selected this topic because theft detection sits directly at the intersection of utility economics, grid stability, and public safety. Unmetered consumption creates four connected problems on the low-voltage network:

- **Summer transformer overloads and neighborhood power outages:** Households bypassing a meter face zero marginal electricity price and tend to run heavy appliances, particularly multiple air conditioners during peak summer heatwaves. Because that load never registers on billing data, neighborhood MV/LV distribution transformers appear lightly loaded in planning tools while physically overheating and tripping during peak afternoons.
- **Fire and electrocution hazards:** Informal bypass wiring often skips circuit breakers and proper earthing, causing phase imbalances, arcing faults, domestic fires, and electrocution risks for residents and utility crews.
- **Under-voltage and generation fuel waste:** Unbilled taps depress feeder voltage, damaging appliances owned by honest paying households while burning extra natural gas in power generation plants without revenue recovery.
- **Unsustainable inspection costs:** Because real theft prevalence is typically around 8.5% to 9.0% (8.53% in the SGCC benchmark), inspecting 100 meters at random uncovers roughly 9 thieves and fails to cover truck-roll expenses.

### 1.2 Quantifying Financial ROI for Power Utilities
To evaluate the business case concretely rather than purely through abstract classification scores, we modeled representative utility unit economics (configurable for any tariff and currency; illustrated here in DZD) inside `optimize_audit_roi()` (`src/monitoring.py`):

- **Estimated energy recovered per caught thief:** 1,800 kWh
- **Average residential tariff:** 5.35 DZD per kWh, yielding 9,630 DZD gross recovery per detected thief
- **Cost per physical field visit:** 2,500 DZD per truck roll
- **Economic breakeven hit rate:** 2,500 / 9,630 = 26.0% detection precision required to break even

At a 9.0% natural base rate, random checks fall well below the 26.0% breakeven line and lose money on every inspection wave. Ranking meters with our machine learning pipeline transforms the exact same 100-visit technician budget into a net revenue-recovery engine:

| 100-Visit Inspection Strategy | Hit Rate (Test) | Thieves Caught | Visit Cost (DZD) | Gross Recovery (DZD) | Net Profit (DZD) | Net ROI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Random door-to-door checks | ~9.0% (1.00x) | ~9 | 250,000 | 86,670 | -163,330 | -65.3% |
| Watchdog v1 (`k-NN`, 13 features) | 50.0% (5.55x) | 50 | 250,000 | 481,500 | +231,500 | +92.6% |
| **Watchdog v3 (`Stacking`, 54 features)** | **68.0% (7.55x)** | **68** | 250,000 | **654,840** | **+404,840** | **+161.9%** |

### 1.3 Honest Operational Scope on Power Outages
A fair engineering report must state clearly what a machine learning model can and cannot prevent. Our detector helps reduce power cuts **indirectly**, especially ahead of summer peak demand: by flagging *Seasonal / Summer AC Tampering* and *Sustained Line Bypass* profiles early, utility field crews can inspect and regularize hidden heavy loads before heatwaves overload local transformers. Removing illegal wiring also reduces line short-circuits and improves feeder capacity measurements.

At the same time, predictive analytics does not automatically disconnect a tap; outages decline only once technicians execute the dispatch queue on site. Likewise, this system addresses theft-induced feeder overloads and illegal-tap faults rather than outages caused by storms, aging cables, scheduled maintenance, or generation shortfalls.

### 1.4 The Core Domain Challenge: Separating Vacations from Bypasses
Flagging every sudden drop in electricity consumption creates an immediate operational trap. Honest households travel during summer holidays, close secondary homes, or experience temporary occupancy changes. Their consumption falls sharply for several weeks and then returns to normal once the family comes home. Accusing honest customers wastes crew visits and erodes public trust. Throughout this project, separating **temporary drops that recover** from **prolonged or erratic tampering** serves as our primary domain constraint.

### 1.5 End-to-End Transformation Overview

| Pipeline Stage | Data Transformation | Core Engineering Principle | Verification |
| :--- | :--- | :--- | :--- |
| 1. Raw Ingestion | 42,372 x 1,036 raw CSV | SHA-256 verification against authors' original SGCC archive | 100% ID integrity |
| 2. Cleaning & Gate | 42,372 x 1,035 daily matrix to 39,613 active | Strictly per-customer `clean()`, zeros kept, 2,759 all-zero excluded | Single-meter = batch parity |
| 3. Features | 1,035 daily columns to 54 base features | 5 behavioral families (`lvl_`, `drop_`, `raw_`, `tmp_`, `v3_`) | Zero NaN/Inf, fast vectorized |
| 4. SSL Split | 2,716 lab / 24,988 unlab / 3,995 val / 7,914 test | Stratified 10% labelled vs. 90% unlabelled, `test` sealed | ~9% thief ratio in all splits |
| 5. Model Evolution | v1 (0.2267) to v2 (0.3109) to v3 (0.3254) | 5-fold CV OOF AP selection, calibration, 5-model Stacking | 68% Test Top-100, 3.01% VacFA |
| 6. Deployment | FastAPI + Next.js Control Room & PDF tickets | Mondrian Conformal sets, TreeSHAP, Archetypes, Drift, Active Learning | Automated `pytest` + `TestClient` |

---

## 2. Raw Data, Quality Audit, and Cleaning Pipeline

### 2.1 The SGCC Benchmark Dataset and Integrity Audit
We train and evaluate our system on the State Grid Corporation of China (SGCC) dataset published by Zheng et al. [1]. The dataset contains 42,372 residential and commercial electricity subscribers identified by unique `CONS_NO` hashes, 1,034 daily kWh columns covering 1 January 2014 through 31 October 2016, and a ground-truth binary field-inspection label `FLAG` (1 for confirmed theft, 0 for honest). Out of 42,372 meters, 3,615 are confirmed thieves (8.53%) and 38,757 are honest (91.47%), roughly one thief for every 10.7 honest customers.

Before running a single experiment, we verified the raw archive byte for byte using its cryptographic checksum (`SHA-256: 99F8FD315626B1F729A9A03A97CB52ED097AB4D43E5771E21554C9E0C369B9B7`). Auditing alternative public downloads revealed that a popular Kaggle re-upload (`bensalem14/sgcc-dataset`) silently detached and misaligned 6,190 `CONS_NO` identifiers onto wrong rows and labels. Because our deployed inspection application queries meters directly by `CONS_NO`, using the verified original GitHub release was essential.

![Class balance](figures/dq_04_class_balance.png)  
*Figure 1: Class balance in SGCC (8.53% thieves vs. 91.47% honest). Calling every customer honest scores 91.5% accuracy while catching zero thieves.*

### 2.2 Five Raw Data Problems and Deterministic Cleaning Rules

#### Alphabetical Date Ordering and Missing Calendar Day
In `data/raw/data.csv`, date headers are ordered alphabetically as strings (`2014/1/1`, `2014/1/10`, `2014/1/11`, ..., `2014/1/2`), scrambling chronological order and breaking any rolling average, autocorrelation, or step-down calculation. Additionally, one calendar day (`2016-09-18`) is missing globally across all customers. Rule 1 parses column names to timestamps via `pd.to_datetime(..., format="%Y/%m/%d")`, sorts columns chronologically from oldest to newest, and reindexes onto the complete 1,035-day daily calendar (`2014-01-01` to `2016-10-31`), converting `2016-09-18` into a proper missing value (`NaN`).

#### Negative Readings
Although SGCC itself contains no negative entries, production utility uploads can contain meter-reset glitches or negative sentinel codes. Rule 2 converts any value below 0 into `NaN` first, before outlier capping or gap filling, so negative artifacts never distort customer medians or variances.

#### Extreme Meter Spikes (Up to 800,003 kWh)
While 99% of SGCC readings stay below 69.8 kWh, transmission glitches create severe single-day outliers reaching 800,003 kWh: 5,571 customers record a maximum above 10 times their median, and 1,214 exceed 100 times their median. We tested three per-customer capping thresholds:

| Per-Customer Cap Rule | Readings Capped | Worst Customer (Median 3.55 kWh) Capped At |
| :--- | :---: | :---: |
| Standard `mean + 2 std` | 3.87% | 56,889 kWh (spike corrupts mean and std) |
| Standard `mean + 3 std` | 1.20% | ~84,800 kWh (spikes survive untouched) |
| **Robust `mean + 3 std` (excluding top 1%)** | **1.82%** | **8.1 kWh (cleanly removes outlier)** |

Standard `mean + 3 std` fails precisely where needed because an 800,003 kWh glitch inflates that meter's own standard deviation past the spike itself. Computing the trimmed mean and standard deviation after ignoring the customer's top 1% readings resolves this cleanly while capping thieves and honest meters at nearly identical rates (1.83% vs. 1.79%). Rule 3 applies this trimmed cap before interpolation so a gap beside a glitch never interpolates from an inflated reading.

![Spike capping](figures/dq_03_spike_capping.png)  
*Figure 2: The three customers with the largest raw consumption spikes before and after applying the per-customer trimmed `mean + 3 std` cap.*

#### Missing Readings (25.7% of Cells): Late Starts vs. Transmission Gaps
Auditing the 25.7% missing (`NaN`) cells revealed two distinct mechanisms:

- **Late meter installations (18.55% of all cells):** Smart-meter deployment happened in two waves (January 2014 and over 12,000 new meters in January 2016), leaving long leading `NaN` stretches before a customer's first reading.
- **Real post-installation gaps (7.16% of all cells):** Transmission outages or meter disconnections after activation, including three grid-wide bad days (`2016-09-18` at 100%, `2014-10-03` at 99.96%, and `2014-03-19` at 50.75%), plus 5 completely empty meters.

Thieves also exhibit substantially more real post-install gaps than honest subscribers (12.4% vs. 7.4% of active days), showing that missingness itself carries predictive information. Rule 4 handles the two gap types differently: interior gaps bounded on both sides by valid readings are filled via **linear interpolation** (7.06% of cells), whereas leading late-start stretches and trailing gaps receive the **customer's own median** (18.64% of cells), avoiding artificial zeros before installation that would mimic step-ups. Completely empty customers receive 0 (0.01%).

| Rollout waves (first valid reading date) | Daily missingness spikes across fleet |
| :---: | :---: |
| ![First reading dates](figures/dq_01_first_reading_dates.png) | ![Missing per day](figures/dq_02_missing_per_day.png) |

*Figures 3 & 4: Smart-meter rollout waves by first reading date (left) and daily missingness spikes across the SGCC fleet (right).*

#### Exact Zero Readings (17.8% of Measured Days)
Exactly 17.8% of measured readings equal 0.0 kWh (2,109 customers are always zero; 14,504 never record zero), peaking at 32.7% on `2014-01-31` during Chinese New Year travel. Thieves record **fewer** zero days than honest households (12.0% vs. 18.5%), and only 1.6% of always-zero meters are thieves. Zero readings largely reflect unoccupied homes rather than partial bypasses, so Rule 5 keeps all exact zeros untouched.

### 2.3 The Strict `clean()` Contract and the Activity Gate (`is_active()`)
To prevent validation or test leakage and guarantee exact parity between batch training and single-meter live scoring, `clean()` enforces four rules:
1. Every computation (spike cap, median, interpolation) uses only that customer's own readings, never cross-customer statistics.
2. `FLAG` is dropped immediately so no downstream step can inspect the target.
3. Execution order is fixed: `sort dates -> negatives to NaN -> trimmed 3 std cap -> interior linear interpolation -> edge median -> 0`.
4. No global scaling occurs inside `clean()`; distance and linear models fit their own scalers strictly on training folds.

Across 42,372 customers, `clean()` finishes in roughly 20 seconds and lowers the fleet maximum from 800,003 kWh to 27,180 kWh (a genuine large industrial consumer whose median is 14,880 kWh).

| Problem profiles before cleaning | Same meters after `clean()` |
| :---: | :---: |
| ![Before cleaning](figures/dq_05_before_cleaning.png) | ![Before and after cleaning](figures/dq_06_before_after_cleaning.png) |

*Figures 5 & 6: Four problem customers (late start, internal gaps, zeros, extreme spike) before cleaning (left) and after `clean()` (right).*

**Activity gate (`is_active()`):** Once cleaned, exactly 2,759 meters (6.51%) contain only zeros: the 2,109 always-zero meters, the 5 empty meters, and 645 ultra-low meters (typically < 0.2 kWh) whose tiny values fall below their own cap. Because all 2,759 zero rows are mathematically identical (containing 48 thieves, or 1.74%), no classifier can separate them from daily kWh alone. `is_active()` labels them `Not scorable`, leaving **39,613 active scorable meters** used identically across training, validation, and testing.

### 2.4 Behavioral Discovery on the Non-Test Pool
To inform feature design without leaking test data, `notebooks/01b_behaviour_analysis.ipynb` analyzed raw patterns strictly within the 33,897 non-test customers (31,005 honest at 91.47%; 2,892 thieves at 8.53%; 8,475 test customers sealed). Visual inspection revealed four recurring profiles: steady honest consumption, temporary vacation dips that recover (`recovery_index` near 1.0), sustained line bypasses that stay collapsed (`recovery_index` < 0.35), and erratic intermittent tampering (`recovery_index` > 1.5).

![Behaviour profiles](figures/behaviour_01_examples_4_profiles.png)  
*Figure 7: Four real SGCC daily curves illustrating steady usage, a recovering vacation drop, a sustained bypass plateau, and erratic toggling.*

| Behavioral Indicator (Non-Test Pool) | Honest Median [IQR] | Thief Median [IQR] | Mann-Whitney *p* |
| :--- | :---: | :---: | ---: |
| Mean daily usage (kWh) | 5.30 [1.65 to 9.68] | **8.43** [4.18 to 16.54] | `0.00e+00` |
| Raw missing (`NaN`) rate | 0.095 [0.013 to 0.579] | **0.215** [0.022 to 0.706] | `4.64e-35` |
| Raw zero-reading rate | **0.006** [0.000 to 0.127] | 0.003 [0.000 to 0.071] | `5.58e-13` |
| Volatility CV (`std / mean`, active) | 0.508 [0.348 to 0.824] | **0.657** [0.449 to 0.974] | `0.00e+00` |
| Low-day share (< 25% P75, active) | 0.014 [0.000 to 0.103] | **0.059** [0.002 to 0.219] | `8.97e-63` |
| Longest low-use run (days, active) | 4.0 [0.0 to 33.0] | **15.0** [1.0 to 73.0] | `9.35e-53` |
| Recovery index (post/pre 60d, >= 7d drop) | 0.835 [0.383 to 1.280] | **0.929** [0.507 to 1.522] | `6.77e-08` |
| 2nd-half / 1st-half mean ratio (active) | 1.084 [0.872 to 1.364] | **1.332** [0.958 to 2.114] | `0.00e+00` |
| Summer / winter ratio (active) | 1.138 [0.905 to 1.511] | **1.197** [0.926 to 1.671] | `7.23e-10` |

| Level, volatility & zeros | Drops & recovery | Seasonality & regime shift |
| :---: | :---: | :---: |
| ![Level, volatility and zeros](figures/behaviour_02_level_volatility_zeros.png) | ![Drops and recovery](figures/behaviour_03_drops_and_recovery.png) | ![Seasonality and trend](figures/behaviour_04_seasonality_and_trend.png) |

*Figures 8-10: Behavioral separation across consumption level and volatility (left), drop runs and recovery (center), and seasonal/half-series shifts (right).*

---

## 3. Feature Engineering: From 1,035 Daily Columns to 54 Behavioral Features

### 3.1 Why Compress Raw Time Series into Tabular Descriptors?
Passing 1,035 raw calendar columns directly into tabular classifiers degrades generalization for four practical reasons:
1. **Tampering is phase-unaligned:** One household taps a feeder line in March 2015 while another disconnects in July 2016. Raw calendar columns treat every day as a fixed position, scattering identical behaviors across unrelated coordinates.
2. **Dimensionality versus scarce labels:** With only 250 labelled thieves in our training split, 1,035 correlated daily columns invite severe memorization of calendar dates instead of theft behavior.
3. **History length and single-meter deployment parity:** Newly installed meters (such as the January 2016 cohort) or 6-month utility uploads do not span 1,035 days. Per-customer invariant summaries work identically on 180 days or 1,035 days and yield the exact same values for 1 uploaded meter or 42,372 meters.
4. **Field explainability:** Dispatch crews cannot act on a weight assigned to day 614, whereas a 64-day drop with a 0.24 recovery index and 18% missing telemetry gives technicians a concrete on-site verification target.

### 3.2 Overview of the Five Feature Categories
Our feature engineering expanded over three iterations (13 to 36 to 54 base features), each closing specific blind spots observed in validation diagnostics. Every feature below is calculated strictly from one customer's own series with zero cross-customer leakage and zero missing or infinite outputs:

| Category | Prefix | Count | Version | Source Module | Core Behavioral Question |
| :--- | :--- | :---: | :---: | :--- | :--- |
| 1. Level & Volatility | `lvl_` | 7 | v1 | `src/features_level.py` | How much energy is used, and how strongly does it vary? |
| 2. Drop, Recovery & Season | `drop_` | 6 | v1 | `src/features_consumption_drop.py` | Does usage stay collapsed (bypass) or recover (vacation)? |
| 3. Pre-Cleaning Quality | `raw_` | 6 | v2 | `src/features_v2.py` | What gaps, spikes, and late starts did `clean()` repair? |
| 4. Temporal & Step-Change | `tmp_` | 17 | v2 | `src/features_v2.py` | Did weekly rhythms break or step down CUSUM / YoY? |
| 5. Deep Episodes & Velocity | `v3_` | 18 | v3 | `src/features_v3.py` | Are there repeated drops, 50% bypasses, or fast cliffs? |
| **Live Base Vector** | **All 5** | **54** | **v3** | `build_features_v3()` | **Complete per-customer behavioral signature** |
| *Aux. Unlabelled Geometry* | `unsup_` | *9* | *v2/v3* | `src/unsupervised_features.py` | *Position relative to 24,988 unlabelled peers (forensics)* |

### 3.3 Category 1: Level and Volatility (`lvl_*`, 7 Features, v1)
Chapter 2 established that thieves consume noticeably more power (median 8.43 vs. 5.30 kWh/day) and vary more widely (CV 0.657 vs. 0.508) because heavy bills create financial motive and bypass toggling destabilizes readings. Implemented in `src/features_level.py`, the 7 `lvl_*` features quantify absolute baseline load alongside short- and long-horizon variability:

| Feature | Mathematical Definition | Theft Signal & Domain Meaning |
| :--- | :--- | :--- |
| `lvl_mean` | Arithmetic mean `mean(x)` across cleaned daily readings (kWh/day) | Higher average demand correlates with stronger theft incentive |
| `lvl_median` | 50th percentile `P50(x)` of cleaned daily readings (kWh/day) | Typical daily consumption unaffected by isolated surges |
| `lvl_std` | Sample standard deviation `std(x, ddof=1)` across all days (kWh) | Strongest single v1 feature (0.69 ROC-AUC, 0.253 val PR-AUC): captures large swings and regime collapses |
| `lvl_iqr` | Interquartile range `P75(x) - P25(x)` (kWh) | Reflects wide bimodal distributions between normal and bypassed states |
| `lvl_cv` | `lvl_std / lvl_mean` (0 if `lvl_mean == 0`) | Scale-free volatility decorrelated from size (`r = -0.47` with `lvl_mean`) |
| `lvl_vol_7d` | Mean standard deviation across sliding 7-day windows | Captures high-frequency weekly jitter from intermittent tampering |
| `lvl_vol_30d` | Standard deviation of the 30-day rolling mean | Captures macro month-to-month regime shifts (top global SHAP driver) |

Across the 31,699 active non-test meters, thieves display nearly twice the median spread (4.9 vs. 2.6 kWh `lvl_std`). Although `lvl_std`/`lvl_vol_30d` correlate at 0.99 and `lvl_mean`/`lvl_median` at 0.97, retaining all seven features benefits both linear and tree-based models, and SHAP analysis confirms that ensembles actively split on both `lvl_std` and `lvl_vol_30d`.

| Class distributions (`lvl_*`, log scale) | Spearman correlation matrix (`lvl_*`) |
| :---: | :---: |
| ![Level features by class](figures/lvl_01_by_class.png) | ![Level features correlation](figures/lvl_02_correlation.png) |

*Figures 11 & 12: Class distributions across the 7 `lvl_*` features on log scale (left) and pairwise Spearman correlations (right).*

### 3.4 Category 2: Drop, Recovery, and Seasonality (`drop_*`, 6 Features, v1)
Level statistics alone cannot distinguish a 3-week holiday from a sustained meter bypass because both raise `lvl_std`. Applying relative drop rules to nearly empty residences (`P75 < 1.0` kWh/day) also produces false alarms on vacant apartments. Implemented in `src/features_consumption_drop.py`, the 6 `drop_*` features act as a vacation filter gated on active baseline demand (`P75 >= 1.0` kWh):

| Feature | Mathematical Definition | Theft Signal & Domain Meaning |
| :--- | :--- | :--- |
| `drop_longest_low_run` | Max consecutive streak (days) with `x < 0.25 * P75(x)`, gated on `P75 >= 1.0` kWh | Honest dips are short (median 3 days); sustained bypasses run weeks or months (median 14 days, P75 72 days) |
| `drop_recovery_index` | Ratio `mean_60d_post / (mean_60d_pre + 1e-4)` around longest drop (if `len >= 7d`, `start >= 15`, `pre > 0.5`), clipped to `[0, 5]`; defaults to 1.0 | Vacation filter: honest trips recover near 1.0, permanent bypasses remain below 0.35, erratic tampering rebounds above 1.5 |
| `drop_low_day_ratio` | Fraction of days with `x < 0.25 * P75(x)` (gated on `P75 >= 1.0`) | Total share of history spent in suspected bypass |
| `drop_zero_ratio` | Fraction of cleaned days with reading `<= 0.05` kWh | Quantifies near-zero register shutoffs |
| `drop_summer_winter_ratio` | Ratio `(mean_JunAug + 0.1) / (mean_DecFeb + 0.1)`, clipped to `[0.05, 20.0]` | Flags seasonal AC diversion where cooling months fail to rise as expected |
| `drop_regime_shift` | `abs(log2(clip((mean_half2 + 0.1) / (mean_half1 + 0.1), 0.05, 20.0)))` | Measures structural shift between the first and second half of the series |

| Feature (`drop_*`) | Honest Median [IQR] | Thief Median [IQR] | Mann-Whitney *p* |
| :--- | :---: | :---: | ---: |
| `drop_longest_low_run` | 3.00 [0.00 to 29.00] | **14.00** [1.00 to 72.00] | `0.00e+00` |
| `drop_recovery_index` | 1.00 [1.00 to 1.00] | 1.00 [1.00 to 1.00] | `2.47e-03` |
| `drop_low_day_ratio` | 0.01 [0.00 to 0.09] | **0.06** [0.00 to 0.22] | `0.00e+00` |
| `drop_zero_ratio` | 0.01 [0.00 to 0.20] | 0.00 [0.00 to 0.10] | `6.33e-13` |
| `drop_summer_winter_ratio` | 1.08 [0.91 to 1.45] | **1.18** [0.92 to 1.64] | `1.89e-17` |
| `drop_regime_shift` | 0.31 [0.11 to 0.73] | **0.59** [0.26 to 1.24] | `0.00e+00` |

| Class distributions (`drop_*`) | Pairwise correlation matrix (`drop_*`) |
| :---: | :---: |
| ![Drop feature distributions](figures/features_01_distributions.png) | ![Drop features correlation](figures/features_02_correlation_matrix.png) |

*Figures 13 & 14: Class distributions of the 6 `drop_*` features (left) and low inter-feature correlation structure (right).*

### 3.5 Category 3: Pre-Cleaning Raw Data Quality (`raw_*`, 6 Features, v2)
While `clean()` makes daily consumption matrices continuous for rolling statistics, imputation deliberately masks how the meter failed to report. Because thieves experience nearly twice the post-install gap rate (12.4% vs. 7.4%) as well as distinct reconnection surges, v2 (`src/features_v2.py`) computes 6 `raw_*` features directly from the aligned raw matrix **before** cleaning alters missing values or caps spikes:

| Feature | Mathematical Definition | Theft Signal & Domain Meaning |
| :--- | :--- | :--- |
| `raw_missing_ratio` | Share of calendar days with `NaN` or `< 0` before cleaning | Preserves raw telemetry blackout intensity prior to interpolation |
| `raw_longest_gap` | Longest consecutive missing/negative run divided by `n_days` | Separates isolated 1-day network dropouts from sustained meter unplugging |
| `raw_late_start_ratio` | Index of first valid non-negative reading divided by `n_days` (1.0 if empty) | Prevents late meter installations (e.g. Jan 2016 wave) from looking like mid-life tampering |
| `raw_spike_ratio` | Share of measured valid days reduced by trimmed `3 std` cap (`clean < raw - 1e-9`) | Captures reconnection current surges or anomalous spikes |
| `raw_zero_ratio` | Share of measured raw valid days equal to `0.0` kWh | Exact un-imputed zero rate before edge median filling |
| `raw_missing_trend` | `missing_rate_half2 - missing_rate_half1` across timeline midpoint | Positive shift flags progressive telemetry degradation or signal jamming |

### 3.6 Category 4: Temporal, Spectral, Distribution, and Step-Change (`tmp_*`, 17 Features, v2)
The 13 v1 descriptors lacked awareness of weekly household schedules, frozen/spoofed registers, the exact date and severity of step-down changepoints, and same-month year-over-year comparisons (which automatically remove seasonal weather cycles). Category 4 adds 17 `tmp_*` features in `src/features_v2.py`:

| Feature | Mathematical Definition | Theft Signal & Domain Meaning |
| :--- | :--- | :--- |
| `tmp_weekend_weekday_ratio` | `clip((mean_SatSun + 0.1) / (mean_MonFri + 0.1), 0.1, 10.0)` | Separates residential weekend patterns from hidden commercial usage |
| `tmp_autocorr_lag1` | Lag-1 Pearson autocorrelation between `x[t]` and `x[t+1]` | Measures day-to-day continuity vs. erratic switching |
| `tmp_autocorr_lag7` | Lag-7 Pearson autocorrelation between `x[t]` and `x[t+7]` | Quantifies stability of the 7-day weekly lifestyle cycle |
| `tmp_fft_weekly_ratio` | Share of non-DC `rFFT` power in periods `6.5-7.5d` and `3.3-3.7d` | Frequency-domain regularity of weekly household activity |
| `tmp_flatline_ratio` | Share of days with `abs(x[t] - x[t-1]) < 0.01` while `x[t] > 0.05` kWh | Spots frozen registers, spoofed logs, or long interpolated blocks |
| `tmp_skewness` | Third standardized moment clipped to `[-10, 10]` | Asymmetric load tails caused by floor-clamped partial bypasses |
| `tmp_kurtosis` | Excess fourth standardized moment clipped to `[-10, 50]` | Heavy-tailed spikes from intermittent load toggling |
| `tmp_p90_p50_ratio` | `clip((P90 + 0.1) / (P50 + 0.1), 0.5, 30.0)` | Peak-to-typical load disparity when baseline is bypassed |
| `tmp_max_drop_cusum` | `max_m [(mean_before_m - mean_after_m) / (overall_std + 0.1)]` across monthly splits `m` leaving `>= 2` months each side (`>= 0`) | Changepoint detector measuring permanent step-down severity regardless of date |
| `tmp_max_drop_pos` | Normalized split index `m* / n_months` of strongest CUSUM drop (0.5 if none) | Pinpoints when the steepest consumption collapse began |
| `tmp_post_drop_ratio` | `clip((mean_after_m* + 0.1) / (mean_before_m* + 0.1), 0.0, 5.0)` (1.0 if none) | Measures how deeply usage stayed depressed after onset |
| `tmp_yoy_max_drop` | Worst relative drop across same-calendar-month pairs `(later - earlier) / (earlier + 0.1)` in `[-1, 1]` | Weather-invariant check comparing e.g. July 2016 directly against July 2014/2015 |
| `tmp_yoy_mean_change` | Mean `log2(clip((later + 0.1) / (earlier + 0.1), 0.05, 20.0))` over consecutive same-month pairs | Captures multi-year load erosion independent of season |
| `tmp_trend_slope_norm` | OLS daily slope `* n_days / (mean + 0.1)` clipped to `[-5, 5]` | Identifies steady downward consumption drift |
| `tmp_monthly_cv` | `std(monthly_means, ddof=1) / (mean(monthly_means) + 0.1)` | Overall month-to-month variability across 34 months |
| `tmp_recent_vs_hist_ratio` | `clip((mean_last_90d + 0.1) / (mean_prior + 0.1), 0.05, 20.0)` | Detects newly installed bypasses during the final quarter |
| `tmp_half_vol_shift` | `clip(log2((std_half2 + 0.1) / (std_half1 + 0.1)), -5, 5)` | Detects sudden changes in variance even when average kWh shifts modestly |

### 3.7 Category 5: Deep Behavioral Episodes, Quarters, and Rolling Velocity (`v3_*`, 18 Features, v3)
Post-v2 error analysis exposed two remaining blind spots. First, partial bypasses (such as wiring only an air conditioner before the meter) leave metered usage near 40% to 45% of baseline `P75`, missing v1's < 25% rule, while intermittent tamperers generate **multiple** medium-length dips rather than one longest run. Second, consecutive month-over-month crashes (`MoM`) and 30-day drop velocities sharpen tamper onset much better than half-series means. Implemented in `src/features_v3.py`, Category 5 adds 18 vectorized features, completing the 54-feature live representation:

| Feature | Mathematical Definition | Theft Signal & Domain Meaning |
| :--- | :--- | :--- |
| `v3_n_drop_episodes` | Count of distinct streaks `< 0.25 * P75` lasting `>= 5` consecutive days (`P75 >= 1.0`) | Separates a single holiday from repeated intermittent bypass toggling |
| `v3_mean_drop_episode_len` | Mean duration (days) of qualifying `>= 5d` low-use streaks (0 if none) | Distinguishes brief recurring dips from prolonged tampering blocks |
| `v3_zero_run_max` | Longest consecutive near-zero streak (`<= 0.05` kWh) divided by `n_days` | Normalized duration of maximum full meter blackout |
| `v3_n_zero_episodes` | Count of distinct near-zero streaks (`<= 0.05` kWh) lasting `>= 3` days | Counts repeated meter unplugging or breaker-tripping events |
| `v3_worst_month_drop` | `clip(min_t [(m_t - m_{t-1}) / (m_{t-1} + 0.1)], -1.0, 5.0)` across consecutive months | Captures the sharpest consecutive month-over-month billing cliff |
| `v3_best_month_jump` | `clip(max_t [(m_t - m_{t-1}) / (m_{t-1} + 0.1)], -1.0, 10.0)` across consecutive months | Captures abrupt load restoration after tamper removal or inspection |
| `v3_q1_share` | Share of quarterly means `Q1 / (Q1 + Q2 + Q3 + Q4)` in Jan-Mar (default 0.25) | Winter share; becomes unusually high if summer cooling is stolen |
| `v3_q2_share` | Share of quarterly means consumed in Q2 (Apr-Jun) | Spring shoulder-season load share |
| `v3_q3_share` | Share of quarterly means consumed in Q3 (Jul-Sep) | Peak cooling quarter: abnormally low `Q3` share flags summer AC bypass |
| `v3_q4_share` | Share of quarterly means consumed in Q4 (Oct-Dec) | Autumn and early-winter baseline share |
| `v3_p05_p50_ratio` | `clip((P05 + 0.1) / (P50 + 0.1), 0.0, 2.0)` | Lower-tail floor depth relative to median load |
| `v3_p95_p50_ratio` | `clip((P95 + 0.1) / (P50 + 0.1), 0.5, 40.0)` | Upper-tail peak extremity relative to median load |
| `v3_p75_p25_ratio` | `clip((P75 + 0.1) / (P25 + 0.1), 0.5, 30.0)` | Interquartile dynamic range ratio across bimodal regimes |
| `v3_weekend_shift` | `(weekend/weekday ratio half2) - (ratio half1)` clipped to `[-5, 5]` | Detects mid-series behavioral changes in weekly living schedule |
| `v3_rolling30_min_ratio` | `clip(min(rolling_mean_30d) / (P75 + 0.1), 0.0, 2.0)` | Deepest sustained 30-day consumption trough vs. personal peak |
| `v3_rolling30_max_drop` | `clip(max_t (rm_t - rm_{t+30}) / (mean + 0.1), 0.0, 10.0)` | Velocity of the steepest 1-month rolling consumption collapse |
| `v3_below_half_ratio` | Share of days `< 0.50 * P75` (gated on `P75 >= 1.0` kWh) | Partial-bypass detector: catches ~50% load diversion missed by `< 25%` |
| `v3_day_diff_abs_mean_norm` | `clip(mean(abs(x[t] - x[t-1])) / (mean + 0.1), 0.0, 10.0)` | Normalized day-to-day churn measuring erratic manipulation |

### 3.8 Auxiliary Unlabelled Grid-Geometry Features (`unsup_*`, 9 Features)
To test whether the 24,988 active unlabelled meters carry geometric structure usable without risky pseudo-labelling, `UnsupervisedGridFeaturizer` (`src/unsupervised_features.py`) fits `PowerTransformer` followed by four unsupervised estimators strictly on the active `unlabelled` pool (`FLAG` never seen) and projects any meter onto 9 grid-peer coordinates:

| Feature (`unsup_*`) | Unsupervised Estimator | Geometric Property Measured |
| :--- | :--- | :--- |
| `unsup_iforest_score` | `IsolationForest(200)` | Global tree-isolation anomaly score vs. 24,988 unlabelled peers |
| `unsup_pca_recon_err` | 8-component `PCA` | Euclidean reconstruction error orthogonal to normal grid variance |
| `unsup_pca_1`, `unsup_pca_2`, `unsup_pca_3`, `unsup_pca_4` | 8-component `PCA` (top 4 PCs) | Dominant global consumption and variability manifold coordinates |
| `unsup_kmeans_min_dist` | `MiniBatchKMeans(k=8)` | Scaled distance to nearest unlabelled consumption cluster centroid |
| `unsup_kmeans_dist_ratio` | `MiniBatchKMeans(k=8)` | `d_1 / (d_2 + 1e-6)`: cluster-boundary ambiguity ratio |
| `unsup_knn30_dist` | `NearestNeighbors(k=30)` | Mean scaled distance to 30 closest unlabelled peers (local sparsity) |

Appending these coordinates expands the feature vector from 36 to 45 in v2 and 54 to 63 in v3. As shown in Section 6, the self-contained 54 base features slightly beat the 63-feature vector on 5-fold cross-validation stability, so the live `v3_stacking_54feat` model consumes the 54 base features directly while `unsup_*` supports our anomaly consensus and nearest-twin forensic views.

---

## 4. Semi-Supervised Learning Setup, Data Splitting, and Evaluation

### 4.1 Why Semi-Supervised Learning Fits Utility Operations
In live electricity distribution, verified ground-truth labels exist only for the small subset of subscribers who received a physical crew inspection. Roughly 10% of meters carry confirmed `FLAG` labels, whereas roughly 90% stream consumption data without ever having been audited (`FLAG = -1`).

To test what value the 90% unlabelled stream offers under realistic utility constraints, we structured our modeling study across four tracks:
1. **Supervised learning on 10% labels:** Trains exclusively on the 2,716 active `labelled` meters.
2. **Semi-supervised learning (10% labels + 90% unlabelled):** Combines the 2,716 labelled meters with the 24,988 unlabelled meters via Self-Training, graph Label Spreading, Conservative Weighted SSL, `unsup_*` geometric representations, and Conformal-Filtered SSL.
3. **Unsupervised anomaly detection (0% labels):** Trains Isolation Forest and Local Outlier Factor without any theft labels to establish a cold-start fallback for newly instrumented zones.
4. **100%-labels upper bound:** Trains Random Forest on all 27,704 active training meters (2,493 thieves) solely to measure the performance cost of hiding 90% of labels.

> **Semi-Supervised Learning Framework (10% Labelled + 90% Unlabelled).** Because confirmed `FLAG` labels exist for only 10% of the training fleet (2,716 active meters), our study centers on **Semi-Supervised Learning** across five mechanisms that leverage the 24,988 unlabelled meters: (1) wrapper **Self-Training** (`SelfTrainingClassifier`), (2) graph-based **Label Spreading**, (3) **Conservative Weighted SSL** (sample weight 0.25), (4) **Conformal-Filtered SSL** (`v4_conformal_ssl_stack` at `alpha = 0.05`, halving ECE to 0.0110), and (5) **unlabelled representation & operational intelligence** (`unsup_*` grid geometry, `TheftArchetypeClassifier`, PSI/KS drift baselines, and human-in-the-loop Active Learning).

### 4.2 Stratified Data Splitting and Leakage Hygiene (`src/split.py`)
Calling `make_split(labels, seed=42)` partitions all 42,372 meters into four stratified subsets preserving the ~8.53% theft rate, then filters each subset by `is_active()`. Because all teams share `split.csv`, every model trains on the exact same customers and scores on the exact same validation and test populations.

![Data split architecture](data_split_architecture.png)  
*Figure 15: Four-way stratified split architecture (`seed=42`) mirroring 10% audited utilities alongside 90% uninspected streams.*

| Split Partition | Total | All-Zero | **Active Scorable** | Active Thieves | Strict Operational Role |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `labelled` | 2,966 | 250 | **2,716** | 250 (9.20%) | 10% of train pool; only labels visible during training and 5-fold CV |
| `unlabelled` | 26,693 | 1,705 | **24,988** | Hidden (-1; 2,243 true) | 90% of train pool; used by SSL, `unsup_*`, drift baseline, archetypes |
| `val` | 4,238 | 243 | **3,995** | 361 (9.04%) | Hyperparameter check, threshold freezing, conformal calibration |
| `test` | 8,475 | 561 | **7,914** | 713 (9.01%) | Locked test split; evaluated once per winning generation |
| **Total Fleet** | **42,372** | **2,759** | **39,613** | **3,567** (+48 inactive = 3,615) | Complete SGCC customer population |

### 4.3 Evaluation Metrics, Tie-Inflation Safeguard, and Selection Rules
Accuracy is excluded from all tables because calling every subscriber honest yields 91.5% accuracy while detecting zero theft. Instead, `src/evaluation.py` evaluates predicted theft probabilities using the metrics below, anchored against a simple single-feature reference (`lvl_std` alone, scoring 0.253 PR-AUC and 52% Top-100 on `val`):

| Metric | Meaning | Role in Protocol |
| :--- | :--- | :--- |
| `PR-AUC` / `AP` | Quality of ranking thieves above honest meters (random baseline = 0.090) | Primary selection metric (5-fold CV OOF `AP` in v2-v4; `val` PR-AUC in v1) |
| `top100_hits` | Share of true thieves inside the top-100 highest-probability meters | First tie-breaker and direct utility ROI driver |
| `F1` (at val thr) | Harmonic mean of precision and recall using `val`-frozen threshold | Second tie-breaker (`Watchlist` threshold) |
| `ROC-AUC` | Global rank separation across all thresholds | Reported diagnostic |
| `Brier` & `ECE` | Squared probability error and 10-bin Expected Calibration Error | Verifies predicted probabilities match real odds |
| `VacFA@High` | False-alarm rate on the 518 vacation-like honest meters in `val` (`drop_longest_low_run >= 14d` and `0.75 <= drop_recovery_index <= 1.25`) | Guards customer trust and dispatch quality |

During first-generation model auditing, we discovered that trapezoidal `auc(recall, precision)` (`pr_auc`) artificially inflates scores whenever a predictor emits tied discrete outputs (such as `drop_zero_ratio` alone reaching 0.256 despite 0.500 ROC-AUC, or uniform `k = 5` k-NN inflated by +0.029 to +0.037). Using step-function `average_precision_score` (`AP`) and distance-weighted continuous scores removes tie inflation completely.

---

## 5. First-Generation Models on 13 Features (v1)

The first generation (`notebooks/04` to `10`) evaluated 17 candidate models across three independent modeling tracks (Supervised, Semi-Supervised, and Unsupervised) on the shared 13-feature table (`7 lvl_*` + `6 drop_*`).

### 5.1 Random Forest Baseline
Trained on the 13 v1 features across the 2,716 labelled active meters (`class_weight='balanced'`, 5 seeds `0..4`), Random Forest [2] averages 300 decorrelated bootstrap decision trees without requiring feature scaling. Default fully grown trees (`min_samples_leaf=1`) overfit (`0.2109 +/- 0.0025` PR-AUC, 39.6% Top-100), trailing `lvl_std` alone (0.2527). Heavy leaf smoothing (`min_samples_leaf=50, max_features='sqrt'`) peaked at **0.2528 +/- 0.0033 PR-AUC** (45.4% Top-100, 0.7062 ROC-AUC, `val` F1 threshold 0.5587). Feature-set ablation confirmed both feature families are complementary, while `miss_gap_ratio` added no gain:

| Feature Subset (`Random Forest, tuned`) | Count | Val PR-AUC | Val Top-100 | Val ROC-AUC |
| :--- | :---: | :---: | :---: | :---: |
| `lvl_` features only | 7 | 0.2350 +/- 0.0029 | 43.4% | 0.6852 |
| `drop_` features only | 6 | 0.1421 +/- 0.0008 | 19.4% | 0.6273 |
| **All 13 v1 features (`build_features()`)** | **13** | **0.2528 +/- 0.0033** | **45.4%** | **0.7062** |
| All 13 + `miss_gap_ratio` | 14 | 0.2498 +/- 0.0023 | 45.6% | 0.7147 |

On 13 features with 250 labelled thieves, tuned Random Forest merely ties `lvl_std` alone (0.253), and `class_weight='balanced'` inflates raw probabilities (mean 0.422), causing 41.70% false alarms on vacationing honest meters at cutoff 0.50.

| Tuned Random Forest PR curve vs. `lvl_std` | Gini feature importance (`lvl_*` vs. `drop_*`) |
| :---: | :---: |
| ![PR curve](figures/rf_01_pr_curve.png) | ![Feature importance](figures/rf_02_feature_importance.png) |

*Figures 16 & 17: Tuned Random Forest PR curve vs. `lvl_std` (left) and Gini feature importance: 79% `lvl_*`, 21% `drop_*` led by `drop_regime_shift` (right).*

### 5.2 Self-Training
Wrapping the tuned Random Forest inside scikit-learn's [13] `SelfTrainingClassifier` (`max_iter=10`) on the 2,716 labelled plus 24,988 unlabelled meters [3] degraded validation PR-AUC whenever pseudo-thieves entered training:

| Self-Training Setting | Val PR-AUC | Val Top-100 | Pseudo-Thieves Wrong | Pseudo-Honest Thieves |
| :--- | :---: | :---: | :---: | :---: |
| Baseline (no Self-Training) | **0.2528 +/- 0.0033** | **45.4%** | None | None |
| `threshold = 0.70` | 0.2086 +/- 0.0043 | 34.8% | 3,065 (**75% wrong**) | 21,410 (6.4%) |
| `threshold = 0.85` | 0.2114 +/- 0.0037 | 36.8% | 1,545 (**70% wrong**) | 10,842 (4.0%) |
| `threshold = 0.95` | 0.2528 +/- 0.0033 | 45.4% | 0 added | 0 added |
| Honest-only (`p <= 0.15`) | 0.2493 +/- 0.0025 | 44.8% | 0 added | ~1,390 total (2.3%) |

Auditing hidden ground-truth labels on the unlabelled pool explained the failure: inside the forest's top 0.70-0.85 confidence band, only 33% were actual thieves. From Round 3 onward, retrained trees amplified those early mistakes until 89% (148 of 166) of Round-9 pseudo-thieves were honest customers. Adding clean honest-only pseudo-labels (`p <= 0.15`) scored 0.2493 because easy honest examples carry no boundary signal.

![Pseudo-labels per round](figures/st_01_pseudo_labels_per_round.png)  
*Figure 18: Round-by-round confirmation bias in Self-Training (`threshold = 0.85`, seed 0): false pseudo-thieves surge from Round 3 onward.*

### 5.3 k-Nearest Neighbours Baseline
Because `drop_longest_low_run` spans `[0, 1035]` while `drop_zero_ratio` lies in `[0, 1]` and kWh readings are heavily skewed, feature normalization inside a training-fit pipeline is mandatory before computing Euclidean distances, and `weights='distance'` prevents discrete tie inflation. Sweeping scalers across `k in [5, 300]` raised performance from `StandardScaler, k=5, uniform` (0.1521 PR-AUC, 31% Top-100) through `StandardScaler, k=300, distance` (0.2545 PR-AUC, 57% Top-100) to **`PowerTransformer, k=150, distance` at 0.2678 PR-AUC (`AP = 0.2696`), 58.0% Top-100 hits, and 0.7070 ROC-AUC** (`val` F1 threshold 0.1448, F1 = 0.3007).

| k-NN validation PR-AUC vs. `k` across scalers | PR curve vs. default k-NN and `lvl_std` |
| :---: | :---: |
| ![k-NN tuning curve](figures/knn_01_tuning_curve.png) | ![k-NN PR curve](figures/knn_02_pr_curve.png) |

*Figures 19 & 20: k-NN validation PR-AUC vs. `k` across scalers (left) and precision-recall curve vs. default k-NN and `lvl_std` (right).*

### 5.4 Label Spreading
Label Spreading [4] builds a k-NN affinity graph `W` over all 27,704 active training meters (2,716 labelled, 24,988 unlabelled initialized at 0), forming `S = D^(-1/2) W D^(-1/2)` and iterating `F(t + 1) = alpha * S * F(t) + (1 - alpha) * Y` (`max_iter = 200`). Sweeping `k` and `alpha` peaked at `PowerTransformer, k=20, alpha=0.8` with 0.1943 PR-AUC (34% Top-100), while extending to `k = 100, alpha = 0.5` reached 0.2338 PR-AUC (43% Top-100, 0.6753 ROC-AUC). Because only 250 out of 27,704 nodes (0.90%) begin with label 1 and thieves overlap with honest meters in 13D space, Laplacian diffusion dilutes minority scores toward the 91% honest prior (mean transduced probability 0.076-0.080), leaving 62% to 78% false pseudo-thieves at `k = 20`.

| Label Spreading `k x alpha` heatmap | Transductive score dilution vs. k-NN |
| :---: | :---: |
| ![Label Spreading heatmap](figures/ls_01_grid_heatmap.png) | ![Label Spreading transduction](figures/ls_02_transduction_analysis.png) |

*Figures 21 & 22: Label Spreading validation heatmap across `k` and `alpha` (left) and transductive score dilution vs. k-NN (right).*

### 5.5 Unsupervised Anomaly Detection: Zero-Label Cold Start
Trained across all 27,704 training meters without reading a single label, **Isolation Forest** [5] (`n_estimators=200`) achieved **0.2259 +/- 0.0012 PR-AUC**, **43.4% Top-100 hits**, and **68.0% (34/50) in the Top-50** (7.53x random), proving strong cold-start triage value. By contrast, **Local Outlier Factor** (`novelty=True`, `StandardScaler, k=100`) [6] reached only 0.1427 PR-AUC (25.0% Top-100), and `PowerTransformer` reduced LOF to 0.123-0.126 by compressing extreme consumption outliers into dense regions.

| Isolation Forest grid & tree sensitivity | Isolation Forest vs. LOF comparison |
| :---: | :---: |
| ![Isolation Forest tuning](figures/anom_01_if_tuning.png) | ![Anomaly detection comparison](figures/anom_02_comparison.png) |

*Figures 23 & 24: Isolation Forest tuning sensitivity across 5 seeds (left) and unsupervised PR-AUC / Top-100 comparison (right).*

### 5.6 100%-Labels Upper Bound, v1 Test Run, and Post-Audit Diagnostics
Training tuned Random Forest (`min_samples_leaf=10`) on 100% of training labels (27,704 meters, 2,493 thieves) climbed monotonically across 10%, 25%, 50%, and 100% label budgets (0.2750, 0.3007, 0.3002, and **0.3203 +/- 0.0030** PR-AUC), establishing a +0.067 label-scarcity ceiling on 13 features.

| Random Forest learning curve (10% to 100% labels) | 10% tracks vs. 100%-labels upper bound |
| :---: | :---: |
| ![RF 100% learning curve](figures/rf100_01_learning_curve.png) | ![RF 100% PR curve](figures/rf100_02_pr_curve.png) |

*Figures 25 & 26: Random Forest learning curve from 10% to 100% of labels (left) and PR comparison against 10%-label tracks (right).*

As the v1 winner across 17 models, `k-NN, tuned` achieved **0.2267 PR-AUC**, **50.0% Top-100 hits** (5.55x lift), **0.6958 ROC-AUC**, and **0.2284 F1** (threshold 0.1448) in a single run on the 7,914 active test meters. Post-audit diagnostics in `notebooks/10_calibrated_cv_shap_stats.ipynb` then revealed three decisive lessons: (1) 5-fold CV AP predicts test generalization far better than static `val` (`0.2296 +/- 0.0526` for k-NN vs. 0.2267 test; `PowerTransformer + LogisticRegression` led 13D CV at `0.2514 +/- 0.0506`, `ECE = 0.0078`); (2) sigmoid `CalibratedClassifierCV` reduced ECE from 0.3318 to 0.0094, cut RF vacation false alarms (`p >= 0.20`) from 98.65% to 11.00%, and lowered thresholded vacation false alarms from 40.15% (raw `p >= 0.50`) to 14.86% (sigmoid `p >= 0.1724`, `McNemar exact p = 7.35e-40`); and (3) exact additive SHAP (k-NN Permutation SHAP `err <= 6.1e-16`; RF TreeSHAP `err <= 3.5e-6`) exposed `drop_regime_shift` (`+0.0211` in vacation false positives vs. `+0.0112` in thieves) overpowering `drop_recovery_index`, while paired bootstrap (`B = 2,000`) confirmed statistical significance.

| 5-fold CV & probability calibration | Global SHAP rankings (k-NN & RF) |
| :---: | :---: |
| ![CV & Calibration](figures/diag_01_cv_calibration.png) | ![SHAP Global](figures/diag_02_shap_global.png) |

| Local SHAP case attributions | Paired bootstrap tests (`B=2,000`) |
| :---: | :---: |
| ![SHAP Local](figures/diag_03_shap_local_cases.png) | ![Statistical Tests](figures/diag_04_statistical_comparison.png) |

*Figures 27-30: Post-audit CV calibration, global and local SHAP attributions, and paired bootstrap significance diagnostics.*

---

## 6. Feature Expansion, Gradient Boosting, and Stacking (v2, v3, and v4)

### 6.1 Second Generation (v2): 36 Base and 45 Augmented Features (`src/train_v2.py`)
Joining Category 3 (`raw_*`) and Category 4 (`tmp_*`) onto v1 yielded 36 base features (compared against 45 features with `9 unsup_*`). We evaluated regularized, sigmoid-calibrated LightGBM [8] (`num_leaves=15, max_depth=4, min_child_samples=35, L1=1.0, L2=5.0`), HistGradientBoosting, XGBoost [7], ExtraTrees, PowerTransformed LogisticRegression, a weighted soft-voting ensemble (`2x LGBM + 2x XGB + 1x ET + 1x LogReg + 1x kNN`), and a two-stage conservative SSL ensemble (adding high-confidence unlabelled pseudo-labels at weight 0.25):

| v2 Candidate Model | Feat | CV OOF AP | CV Mean +/- Std | Val AP | Val Top-100 | Val ROC | ECE | VacFA@Hi |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`v2_lgbm_36feat` (v2 Winner)** | **36** | **0.2564** | 0.2859 +/- 0.0781 | 0.3213 | 56.0% | 0.7555 | 0.0130 | 3.28% |
| `v2_hgb_36feat` | 36 | 0.2559 | 0.2902 +/- 0.0759 | 0.3166 | 55.0% | 0.7554 | 0.0139 | **2.90%** |
| `v2_calibrated_ensemble` | 45 | 0.2514 | 0.2868 +/- 0.0698 | 0.3246 | 57.0% | **0.7615** | 0.0141 | 3.09% |
| `v2_logreg_45feat` | 45 | 0.2496 | 0.2720 +/- 0.0647 | 0.3048 | 53.0% | 0.7585 | **0.0081** | 3.09% |
| `v2_xgb_45feat` | 45 | 0.2464 | 0.2711 +/- 0.0615 | 0.3111 | 53.0% | 0.7555 | 0.0135 | 3.28% |
| `v2_hgb_45feat` | 45 | 0.2449 | 0.2798 +/- 0.0729 | 0.3154 | 53.0% | 0.7540 | 0.0145 | 3.47% |
| `v2_lgbm_45feat` | 45 | 0.2411 | 0.2805 +/- 0.0649 | **0.3254** | 56.0% | 0.7571 | 0.0140 | 3.67% |
| `v2_calibrated_ssl_ensemble` | 45 | 0.2365 | 0.2753 +/- 0.0625 | 0.3246 | 55.0% | 0.7584 | 0.0137 | 3.47% |
| `v2_extratrees_45feat` | 45 | 0.2316 | 0.2564 +/- 0.0593 | 0.3032 | 56.0% | 0.7455 | 0.0111 | 3.28% |
| `v1_knn_13feat` (v1 ref.) | 13 | 0.2150 | 0.2296 +/- 0.0526 | 0.2696 | **58.0%** | 0.7070 | 0.0125 | 4.25% |
| `v2_knn_45feat` | 45 | 0.2104 | 0.2379 +/- 0.0675 | 0.2802 | 50.0% | 0.7283 | 0.0110 | 4.44% |

Selected by #1 CV OOF AP (0.2564), `v2_lgbm_36feat` lifted untouched test PR-AUC from 0.2267 to **0.3109** (+37%), Test Top-100 from 50.0% to **69.0%** (7.66x random), Test ROC-AUC to 0.7614, Test ECE to 0.0121, and Test `VacFA@High` down to **2.73%**.

### 6.2 Third Generation (v3): 54 Features, CatBoost, and 5-Model Stacking (`src/train_v3.py`)
Adding Category 5 (`v3_*`) created 54 base features (tested against 63 features with `9 unsup_*`). Two modeling upgrades drove v3: (1) symmetric oblivious trees via **CatBoost** (`iterations=450, depth=4, lr=0.03, l2_leaf_reg=6.0`) [9] delivering strong calibration (`0.3300` Val AP, 61.0% Top-100, `ECE = 0.0122`); and (2) an out-of-fold 5-model **`StackingClassifier`** combining LightGBM, CatBoost, XGBoost, HistGradientBoosting, and `PowerTransformer + LogisticRegression` through a `LogisticRegression(C=0.5)` meta-learner:

| v3 Candidate Model | Feat | CV OOF AP | CV Mean +/- Std | Val AP | Val Top-100 | Val ROC | ECE | VacFA@Hi |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`v3_stacking_54feat` (Live Winner)** | **54** | **0.2542** | 0.2786 +/- **0.0491** | 0.3331 | 60.0% | 0.7697 | 0.0230 | 3.09% |
| `v3_stacking_63feat` (`+ unsup`) | 63 | 0.2526 | **0.2817** +/- 0.0560 | **0.3385** | **62.0%** | **0.7704** | 0.0245 | 3.28% |
| `v3_logreg_63feat` | 63 | 0.2508 | 0.2675 +/- 0.0614 | 0.3139 | 56.0% | 0.7603 | **0.0059** | 3.86% |
| `v3_lgbm_tuned_54feat` (inner CV) | 54 | 0.2450 | 0.2662 +/- 0.0535 | 0.3186 | 57.0% | 0.7636 | 0.0148 | **2.70%** |
| `v2_lgbm_36feat` (v3 pipeline rerun) | 36 | 0.2441 | 0.2714 +/- 0.0708 | 0.3183 | 56.0% | 0.7565 | 0.0170 | **2.70%** |
| `v3_lgbm_54feat` | 54 | 0.2420 | 0.2614 +/- 0.0486 | 0.3239 | 56.0% | 0.7643 | 0.0159 | 2.90% |
| `v3_catboost_63feat` | 63 | 0.2408 | 0.2687 +/- 0.0661 | 0.3216 | **62.0%** | 0.7577 | 0.0101 | 3.09% |
| `v3_catboost_54feat` | 54 | 0.2404 | 0.2639 +/- 0.0678 | 0.3300 | 61.0% | 0.7623 | 0.0122 | 2.90% |
| `v3_lgbm_63feat` | 63 | 0.2397 | 0.2660 +/- 0.0571 | 0.3310 | 55.0% | 0.7660 | 0.0155 | 3.28% |
| `v3_xgb_54feat` | 54 | 0.2396 | 0.2524 +/- **0.0424** | 0.3144 | 59.0% | 0.7629 | 0.0203 | 2.90% |
| `v3_hgb_54feat` | 54 | 0.2385 | 0.2624 +/- 0.0532 | 0.3224 | 56.0% | 0.7638 | 0.0157 | 3.28% |
| `v3_xgb_63feat` | 63 | 0.2313 | 0.2530 +/- 0.0508 | 0.3197 | 56.0% | 0.7675 | 0.0219 | 3.86% |

*(Note: `v2_lgbm_36feat` is rerun inside the unified v3 pipeline yielding 0.2441 CV OOF AP vs. 0.2564 in its standalone v2 script.)* Beating the v2 reference on CV OOF AP (0.2542 vs. 0.2441), `v3_stacking_54feat` earned promotion to `test` (`report/results/v3_final_test_results.csv`), achieving **0.3254 PR-AUC** (`AP = 0.3263`), **0.7693 ROC-AUC**, **68.0% Top-100 hits** (7.55x random), **0.3521 F1** (at threshold 0.1314), **0.0725 Brier score**, **0.0227 ECE**, and **3.01% `VacFA@High`** (at threshold 0.3341).

### 6.3 Fourth-Generation Ablation and Strict Promotion Gate (`src/train_v4.py`)
After v3 deployment, we tested 20 classical v4 architectures combining 14 frozen grid-residual peer features (`src/features_v4.py`, 68D), 1,008 deterministic MiniROCKET PPV features (`src/minirocket_classical.py`) [12], 3-seed bagging, and Conformal-Filtered SSL (`alpha = 0.05`, adding +1,560 Theft and +1,200 Honest pseudo-labels at weight 0.4):

| v4 Ablation Candidate | Feat | CV OOF AP | CV Mean +/- Std | Val AP | Val Top-100 | Val ROC | ECE | VacFA@Hi |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v3_stacking_54feat` (Prod. Ref.) | 54 | 0.2542 | 0.2786 +/- **0.0491** | 0.3331 | 60.0% | 0.7697 | 0.0230 | 3.09% |
| `v4_conformal_ssl_stack` (`alpha=0.05`) | 1,076 | **0.2566** | **0.2885** +/- 0.0735 | 0.3316 | 58.0% | 0.7731 | **0.0110** | 3.09% |
| `v4_catboost_bag3_68` | 68 | 0.2516 | 0.2823 +/- 0.0777 | 0.3296 | 59.0% | 0.7742 | 0.0150 | 3.47% |
| `v4_multiseed_bagged_stack_rocket` | 1,076 | 0.2512 | 0.2831 +/- 0.0654 | 0.3399 | **62.0%** | 0.7822 | 0.0294 | **2.70%** |
| `v4_bagged_stack_77feat_rocket` | 1,085 | 0.2498 | 0.2805 +/- 0.0604 | 0.3399 | 61.0% | **0.7847** | 0.0300 | 3.09% |
| `v4_stack_68feat_rocket` | 1,076 | 0.2478 | 0.2778 +/- 0.0650 | **0.3409** | **62.0%** | 0.7821 | 0.0301 | **2.70%** |
| `v4_minirocket_logreg` (shape only) | 1,008 | 0.1761 | 0.1936 +/- 0.0533 | 0.2154 | 37.0% | 0.6817 | 0.0053 | 5.98% |

Because no single v4 challenger improved on `v3_stacking_54feat` across **both** pooled 5-fold CV OOF AP (0.2542) and Validation AP (0.3331), the strict promotion gate kept `v3_stacking_54feat` in production and left `test` untouched by v4.

---

## 7. Master Model Comparison and Winner Selection

![All 17 v1 candidates](figures/day8_01_model_comparison.png)  
*Figure 31: First-generation validation leaderboard across all 17 unique candidate models on 13 features (`09_model_comparison.ipynb`).*

| Model & Version | Paradigm | Feat | CV OOF AP | Val PR-AUC | Val Top-100 | **Test PR-AUC** | **Test Top-100** | **Test ROC** | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `lvl_std` alone | Single-feature floor | 1 | n/a | 0.2527 | 52.0% | n/a | n/a | n/a | Floor |
| `Isolation Forest, tuned` | Unsup. (0 labels) | 13 | n/a | 0.2259 | 43.4% | n/a | n/a | n/a | Cold-start |
| `Self-Training` (0.85) | SSL pseudo-labels | 13 | n/a | 0.2114 | 36.8% | n/a | n/a | n/a | Rejected |
| `Label Spreading` (k=100) | SSL graph diffusion | 13 | n/a | 0.2338 | 43.0% | n/a | n/a | n/a | Rejected |
| `Random Forest, 100%` | Oracle (all labels) | 13 | n/a | 0.3203 | 56.4% | n/a | n/a | n/a | Ceiling |
| `v1 k-NN, tuned` | Supervised (`PowerTr.`) | 13 | 0.2150 | 0.2678 | 58.0% | 0.2267 | 50.0% (5.55x) | 0.6958 | v1 fallback |
| `v2_lgbm_36feat` | Calibrated LightGBM | 36 | 0.2564 / 0.2441 | 0.3201 | 56.0% | 0.3109 | **69.0%** (7.66x) | 0.7614 | v2 fallback |
| **`v3_stacking_54feat`** | **5-Model Stacking** | **54** | **0.2542** | **0.3319** | **60.0%** | **0.3254** | **68.0%** (7.55x) | **0.7693** | **LIVE PROD** |
| `v4_stack_68feat_rocket` | Grid + MiniROCKET | 1,076 | 0.2478 | **0.3395** | **62.0%** | Locked | Locked | Locked | Held at gate |
| `v4_conformal_ssl_stack` | Conformal SSL Stack | 1,076 | **0.2566** | 0.3302 | 58.0% | Locked | Locked | Locked | Held at gate |

Four conclusions explain the final winner:
1. **Feature engineering drove the biggest gain:** Expanding from 13 to 36 to 54 behavioral features raised untouched Test PR-AUC by +43.5% (0.2267 to 0.3254) and Test Top-100 precision by +18 thieves per 100 visits (50 to 68), lifting 100-visit net ROI from +92.6% to +161.9%.
2. **Hard pseudo-labelling failed under overlap while indirect SSL succeeded:** Naive Self-Training and Label Spreading generated 62% to 78% false pseudo-thieves under 9% minority prevalence, whereas using the 24,988 unlabelled meters in cold-start Isolation Forest scoring, drift baselines, theft archetypes, and Conformal SSL (`ECE 0.0110` in v4) proved reliable.
3. **54 base features beat 63 in live Stacking:** Adding 9 `unsup_*` features nudged validation AP up slightly (0.3385 vs. 0.3331) but lowered 5-fold CV OOF AP (0.2526 vs. 0.2542) and increased fold variance (+/-0.0560 vs. +/-0.0491).
4. **Stacking outperformed single learners:** Blending leaf-wise, symmetric oblivious, depth-wise, histogram, and linear estimators lowered fold variance (+/-0.0491) while delivering the highest Test PR-AUC (0.3254) and Test ROC-AUC (0.7693).

---

## 8. Operational Intelligence and Field Safeguards

### 8.1 Calibrated Risk Tiers and Mondrian Conformal Guarantees (`src/conformal.py`)
Production probabilities are split at validation-frozen cutoffs: **Low** (< 0.1314), **Watchlist** ([0.1314, 0.3341), the `val` F1-optimal threshold giving 0.3646 F1 on `val` and 0.3521 on `test`), and **High** (>= 0.3341, holding test vacation false alarms at 3.01%). Using `MondrianConformalClassifier` (`alpha = 0.10`, calibrated on `val` [11]), empirical coverage reaches **90.04%** on honest meters and **90.30%** on thieves (**90.06%** overall), categorizing predictions into *Certain Honest* (36.07%), *Certain Theft* (12.92%), and *Uncertain* (51.01%).

### 8.2 Forensic Explainability, Archetypes, and Counterfactuals
Each suspect meter receives four field-ready diagnostics (`src/forensics.py`, `src/archetypes.py`, `src/counterfactuals.py`): (1) a **tamper-onset changepoint and DZD loss estimator** (`pre_mean >= 1.0`, `post_mean <= 0.72 * pre_mean`, billed at 5.35 DZD/kWh); (2) exact **TreeSHAP drivers** [10], **Nearest-Twin curve overlays**, and **3-model consensus** (Stacking v3 + calibrated k-NN + Isolation Forest percentile); (3) **4 K-Means theft archetypes** (*Sustained Line Bypass*, *Seasonal / Summer AC Tampering*, *Meter Unplugging & Reporting Gaps*, *Erratic / Intermittent Toggling*); and (4) **1-2 feature counterfactual recourse** showing what minimal change brings risk below threshold.

### 8.3 Audit Budget Efficiency and Vacation Protection

| Budget | Model | Thieves | Hit Rate | Lift vs. Random | Fleet Recall |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Top 50 (1.3%) | Random inspection | 4.5 | 9.0% | 1.00x | 1.3% |
| Top 50 (1.3%) | `Isolation Forest, tuned` (0 labels) | **34** | **68.0%** | **7.53x** | **9.4%** |
| Top 50 (1.3%) | `k-NN, tuned` (v1 val) | 30 | 60.0% | 6.64x | 8.3% |
| Top 100 (2.5%) | Random inspection | 9.0 | 9.0% | 1.00x | 2.5% |
| Top 100 (2.5%) | `k-NN, tuned` (v1 val / test) | 58 / 50 | 58.0% / 50.0% | 6.42x / 5.55x | 16.1% (val) |
| Top 100 (2.5%) | `v2_lgbm_36feat` (val / test) | 56 / **69** | 56.0% / **69.0%** | 6.20x / **7.66x** | 15.5% (val) |
| Top 100 (2.5%) | **`v3_stacking_54feat` (val / test)** | **60** / **68** | **60.0%** / **68.0%** | **6.64x** / **7.55x** | **16.6%** (val) |
| Top 500 (12.5%) | Random inspection | 45.2 | 9.0% | 1.00x | 12.5% |
| Top 500 (12.5%) | `k-NN, tuned` (v1 val) | **128** | **25.6%** | **2.83x** | **35.5%** |

| Audit yield across budgets (50-500) | Vacation vs. all-honest false alarms |
| :---: | :---: |
| ![Audit budget efficiency](figures/audit_01_budget_efficiency.png) | ![Vacation false alarms](figures/audit_02_vacation_false_alarms.png) |

*Figures 32 & 33: Thieves found across 50-500 visit budgets (left) and false-alarm rates on honest vs. vacation-like meters (right).*

### 8.4 Early Detection, Active Learning, and Drift Monitoring
- **Early detection horizons (`src/early_detection.py`):** Benchmarking truncated histories shows strong predictive utility long before 34 months accumulate:

| Horizon | Months | LightGBM Val AP (`Top-100`) | CatBoost Val AP (`Top-100`) | Operational Implication |
| :---: | :---: | :---: | :---: | :--- |
| 180 days | 5.9 | 0.2095 (40%) | **0.2217 (44%)** | Nearly 5x random lift within 6 months |
| 365 days | 12.0 | **0.2488 (55%)** | 0.2361 (50%) | Well above breakeven after 1 full year |
| 730 days | 24.0 | **0.2788 (59%)** | 0.2726 (58%) | YoY comparison unlocks near-full accuracy |
| 1,034 days | 34.0 | 0.3239 (56%) | **0.3300 (61%)** | Full multi-year benchmark |

- **Active learning (`src/active_learning.py`):** Over 6 rounds adding 25 audits per round (+150 labels from `Val AP = 0.3125`), random sampling uncovered only 11 thieves (`Val AP -> 0.3211`), `high_risk` recovered **110 thieves** (`Val AP -> 0.3388`), and `uncertainty` recovered **78 thieves** while lifting validation AP to **0.3401** (+0.0276, 61% Top-100 at Round 5) with under-1-second retraining.
- **Drift monitor (`src/monitoring.py`):** `detect_batch_drift()` computes per-feature `PSI` (< 0.10 Healthy, 0.10-0.25 Moderate, >= 0.25 Severe) and two-sample Kolmogorov-Smirnov tests against a 2,000-meter training baseline.

---

## 9. Deployed System and Field Workflow

### 9.1 Production Inference Contract (`src/predict.py`)
Every UI page and REST endpoint invokes `predict()` (`model_v3_bundle.joblib`, falling back `v3 -> v2 -> v1`), stripping `FLAG` automatically, preserving exact single-meter versus batch parity, and marking inactive all-zero meters `Not scorable`. Automated verification runs through `pytest` (`tests/test_ml_pipeline.py`, `tests/test_api.py`).

### 9.2 FastAPI and Next.js Control Room (`backend/`, `frontend/`)
The production web platform exposes 18 FastAPI endpoints (`backend/main.py`) consumed by a Next.js 15 + Tailwind + Recharts interface across `/` (Grid Overview), `/queue` (Batch Ranking, ROI optimizer, CSV/Excel export), `/inspector` (Forensics, Twin Overlay, Tamper Lab, PDF ticket, and SQLite persistent case tracker in `backend/case_store.py`), `/active-learning`, `/models`, and `/grid-3d`.

### 9.3 Legacy Streamlit App and Printable Inspection Ticket (`app/`)
The original multi-page Streamlit UI and shared ReportLab A4 PDF Inspection Ticket (`app/ticket.py`) remain preserved, and all source modules, notebooks, trained model bundles, tests, and deployment services are hosted in the project GitHub repository (Section 11):

| Deployed Home leaderboard | Single-meter Inspector |
| :---: | :---: |
| ![Home overview](figures/home_overview_clean.png) | ![Meter Inspector](../docs/images/meter_inspector_overview.png) |

| Month-by-month YoY & data quality | Ranked Batch Audit queue |
| :---: | :---: |
| ![Month by month](../docs/images/meter_inspector_month_and_quality.png) | ![Batch ranking](../docs/images/batch_ranking_overview.png) |

*Figures 34-37: Deployed interfaces covering fleet overview, meter diagnostics, seasonal/missingness checks, and ranked field dispatch queues.*

---

## 10. Conclusion, Limitations, and Utility Rollout Roadmap

### 10.1 Summary of Results
Under a realistic semi-supervised regime (10% labelled audits alongside 90% unlabelled streams), converting 42,372 noisy daily smart-meter series into 54 strictly per-customer behavioral features and training a calibrated 5-model `StackingClassifier` (`v3_stacking_54feat`) improved untouched test PR-AUC from 0.2267 (v1) to 0.3109 (v2) to **0.3254 (v3)**. On a 100-meter inspection queue, precision reaches **68.0%** (7.55x random checks), turning utility field audit economics from a -65.3% loss into a +161.9% net gain while restricting High-tier false alarms on vacationing honest subscribers to **3.01%**. Meanwhile, label-free Isolation Forest reaches 68.0% precision in the Top-50 without a single audit label, offering immediate cold-start utility.

### 10.2 Honest Limitations and Next Steps for Utility Deployment
1. **Regional tariff and baseline recalibration:** SGCC originates from China (2014-2016). Before deploying on any new regional distribution grid, fixed kWh parameters (such as the `P75 >= 1.0` kWh/day activity gate) and local tariff/visit costs must be calibrated on local pilot feeds via the active-learning loop.
2. **Unscoreable all-zero meters (6.51%):** The 2,759 identically zero meters cannot be ranked from kWh curves alone and still require routine administrative verification to distinguish vacant residences from total meter disconnections.
3. **Daily resolution vs. transformer feeder balance:** Daily kWh totals miss intra-day voltage sags, power factor (cos phi), and feeder energy balance (MV/LV substation meter minus sum of downstream subscriber meters). Combining utility feeder-balance residuals with our 54 behavioral features is the natural next upgrade to expose constant-fraction bypasses.
4. **Residual Watchlist vacation overlap:** While High-tier alerts hold vacation false alarms at 3.01%, Watchlist alerts (14.09% on `val`) still call for the on-site residency verification built into our PDF dispatch ticket.

---

## 11. GitHub Repository

The complete source code, Jupyter notebooks, feature-engineering modules, training scripts, FastAPI/Next.js Control Room, Streamlit prototype, automated test suite, and technical documentation are available on GitHub:

- **GitHub Repository:** [https://github.com/habdeselam/smart-meter-theft-watchdog](https://github.com/habdeselam/smart-meter-theft-watchdog)

| Directory | Contents & Reproducibility Role |
| :--- | :--- |
| `src/` | Deterministic `clean()`, `is_active()`, feature extractors (`v1`-`v4`, `unsup_*`), split/evaluation contracts, training pipelines (`train_v2.py` to `train_v4.py`), conformal, SHAP, archetypes, counterfactuals, drift/ROI monitoring, and unified `predict()` inference |
| `notebooks/` | End-to-end exploratory, cleaning, behavioral, semi-supervised (`04`-`08`), comparison (`09`), and post-audit diagnostic (`10`) Jupyter notebooks |
| `backend/` & `frontend/` | 18-endpoint FastAPI REST server (`backend/main.py`), SQLite audit case tracker (`backend/case_store.py`), and Next.js 15 + Tailwind + Recharts Control Room |
| `app/` | Streamlit multi-page field console (`Home`, `Meter Inspector`, `Batch Ranking`) and ReportLab A4 PDF inspection ticket generator (`app/ticket.py`) |
| `tests/` | Automated `pytest` ML contract and FastAPI `TestClient` integration tests (`test_ml_pipeline.py`, `test_api.py`) |
| `report/` | Typst source (`report.typ`), Markdown companion (`report.md`), verified metrics CSVs (`report/results/`), and publication figures (`report/figures/`) |

---

## 12. References

1. Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for Electricity-Theft Detection to Secure Smart Grids", *IEEE Transactions on Industrial Informatics*, 14(4), pp. 1606-1615, 2018.
2. L. Breiman, "Random Forests", *Machine Learning*, 45(1), pp. 5-32, 2001.
3. D. Yarowsky, "Unsupervised Word Sense Disambiguation Rivaling Supervised Methods", *Proceedings of ACL*, pp. 189-196, 1995.
4. D. Zhou, O. Bousquet, T. N. Lal, J. Weston, B. Schölkopf, "Learning with Local and Global Consistency", *Advances in Neural Information Processing Systems 16 (NeurIPS)*, 2004.
5. F. T. Liu, K. M. Ting, Z.-H. Zhou, "Isolation Forest", *Proceedings of IEEE ICDM*, pp. 413-422, 2008.
6. M. M. Breunig, H.-P. Kriegel, R. T. Ng, J. Sander, "LOF: Identifying Density-Based Local Outliers", *Proceedings of ACM SIGMOD*, pp. 93-104, 2000.
7. T. Chen, C. Guestrin, "XGBoost: A Scalable Tree Boosting System", *Proceedings of ACM SIGKDD*, pp. 785-794, 2016.
8. G. Ke et al., "LightGBM: A Highly Efficient Gradient Boosting Decision Tree", *Advances in Neural Information Processing Systems 30 (NeurIPS)*, 2017.
9. L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, A. Gulin, "CatBoost: unbiased boosting with categorical features", *Advances in Neural Information Processing Systems 31 (NeurIPS)*, 2018.
10. S. M. Lundberg, S.-I. Lee, "A Unified Approach to Interpreting Model Predictions (SHAP)", *Advances in Neural Information Processing Systems 30 (NeurIPS)*, 2017.
11. V. Vovk, A. Gammerman, G. Shafer, *Algorithmic Learning in a Random World*, Springer, 2005.
12. A. Dempster, D. F. Schmidt, G. I. Webb, "MiniRocket: A Very Fast (Almost) Deterministic Transform for Time Series Classification", *Proceedings of ACM SIGKDD*, pp. 248-257, 2021.
13. F. Pedregosa et al., "Scikit-learn: Machine Learning in Python", *Journal of Machine Learning Research*, 12, pp. 2825-2830, 2011.
