# Smart Meter Electricity Theft & Consumption Anomaly Watchdog

### A semi-supervised machine learning system for field audit optimisation

**Machine Learning Mini-Project** · ESI-SBA (École Supérieure en Informatique 08-Mai-1945, Sidi Bel Abbès)
**Supervisor:** Dr. N. DIF
**Team:** Nefsi Abdelouahab · Hathout Abdeslam · Kebouchi Imad

> **Final Report.** This file is the single source of the report (`ROADMAP.md`). Numbers come directly from
> the executed notebooks named in each section (`01`–`09`), and figures live in `report/figures/` and
> `docs/images/`. Exported to `report/Smart_Meter_Watchdog_Report.pdf`.

---

## Contents

1. Introduction and motivation · Hathout Abdeslam ✅
2. Dataset · Nefsi Abdelouahab ✅
3. Data quality and preprocessing · Nefsi Abdelouahab ✅
4. Behaviour analysis · Hathout Abdeslam ✅
5. Features · Nefsi Abdelouahab ✅ (level) · Hathout Abdeslam ✅ (drop & recovery)
6. Evaluation protocol and model selection rule · together (draft by Nefsi Abdelouahab) ✅
7. Theory · Nefsi Abdelouahab ✅ (Random Forest, Self-Training) · Hathout Abdeslam ✅ (k-NN, Label Spreading) · Kebouchi Imad ✅ (Isolation Forest, LOF)
8. Results · Nefsi Abdelouahab ✅ · Hathout Abdeslam ✅ · Kebouchi Imad ✅
9. Audit impact · Kebouchi Imad ✅
10. Comparative study, best model and selection criteria · together ✅
11. Deployment: the web application · Nefsi Abdelouahab ✅ (meter inspector) · Hathout Abdeslam ✅ (batch ranking, home page) · Kebouchi Imad ✅ (model connection, PDF ticket)
12. Conclusion and limitations · together ✅
13. References ✅

---

## 1. Introduction and motivation

_Owner: Hathout Abdeslam_ ✅

Electricity theft and illegal line tapping impose severe technical, safety, and economic losses on distribution networks worldwide—and notably in Algeria under Sonelgaz:

- **Transformer overloads and summer blackouts:** Bypassed households run heavy loads (such as air conditioners during July–August heatwaves in Sidi Bel Abbès, Oran, or Biskra) without being billed, overloading neighborhood distribution transformers.
- **Fire and electrocution hazards:** Amateur bypass wiring frequently defeats circuit breakers and grounding, creating lethal risks for residents and utility technicians.
- **Under-voltage (_sous-tension_) and energy waste:** Unmetered taps degrade power quality for paying subscribers—damaging domestic appliances—and waste natural gas burned in power stations.
- **Prohibitive field audit costs:** Smart meters stream millions of daily readings, yet physical door-to-door inspections are slow and expensive, typically covering only ~10% of subscribers and catching fewer than 10% thieves when chosen at random (8.53% in the SGCC benchmark).

**Why semi-supervised learning fits.** A distribution utility has verified inspection labels (`FLAG`) for only a small fraction of meters (~10%) alongside a large pool of uninspected meters (~90%). Semi-supervised learning aims to exploit the geometry of the 90% unlabelled streams together with the 10% verified audits to rank suspicious meters for targeted field checks.

**The "vacation vs. bypass" trap.** A naive detector that flags any sharp drop in consumption wrongly accuses honest citizens who travel or leave their homes during summer holidays. Effective detection must separate **temporary drops that recover** from **prolonged bypasses that stay low**—what we design as the _vacation filter_.

**Project goal.** We build an end-to-end, leakage-free pipeline comparing three independent detection tracks under a single pre-agreed evaluation protocol and selection rule:

1. **Self-Training** (Nefsi Abdelouahab, built on Random Forest);
2. **Label Spreading** (Hathout Abdeslam, graph-based diffusion compared against a scaled k-NN baseline and a 100%-labels upper bound);
3. **Unsupervised Anomaly Detection** (Kebouchi Imad, Isolation Forest and Local Outlier Factor trained without labels).

The winning model powers a multi-page Streamlit web application featuring a **Home page**, **Batch Ranking** queue, and single-meter **Meter Inspector**.

---

## 2. Dataset

_Owner: Nefsi Abdelouahab_ ✅

We use the **SGCC dataset** (State Grid Corporation of China), published with Zheng et al. [1]: **42,372 customers**,
one electricity reading in kWh per day for **1,034 days** (1 January 2014 – 31 October 2016), and a label `FLAG`
(1 = theft confirmed by an inspection, 0 = honest). **3,615 customers are thieves (8.53%)**: about one thief for
every 10.7 honest customers (Figure 2.1).

| Property                          | Value                                           |
| :-------------------------------- | :---------------------------------------------- |
| Customers (`CONS_NO`, all unique) | 42,372                                          |
| Daily readings per customer       | 1,034 (one calendar day, 2016-09-18, is absent) |
| Thieves / honest                  | 3,615 (8.53%) / 38,757 (91.47%)                 |
| Missing readings                  | 25.7%                                           |

![Class balance](figures/dq_04_class_balance.png)
_Figure 2.1: class balance. A model that calls every customer honest is 91.5% accurate and catches no thief._

**Which copy.** We use the original `data.csv` published by the authors, checked with its SHA-256 hash. A
popular Kaggle re-upload attaches 6,190 customer IDs to the wrong rows; since our application searches meters by
ID, that copy would silently show another customer's readings (README, "Which copy we use").

**Consequence of the imbalance.** Accuracy is never reported. We use PR-AUC, F1, ROC-AUC and the number of
thieves among the 100 meters flagged first (Section 6), a stratified split, and `class_weight='balanced'`.

---

## 3. Data quality and preprocessing

_Owner: Nefsi Abdelouahab_ ✅ · _Notebook: `01_eda_and_cleaning.ipynb` · Code: `src/preprocessing.py`_

The raw table has five problems. For each one we measured its size, checked whether it differs between thieves
and honest customers (so that cleaning never erases a theft signal), and fixed one rule of `clean()`.

### 3.1 Date order

The 1,034 date columns are sorted as **text** (`2014/1/1`, `2014/1/10`, `2014/1/11`, …), which breaks every
time-based computation. One day, 2016-09-18, is absent for every customer.
**Rule:** convert the column names to dates, sort them, and reindex to the full calendar (1,035 days, the
absent day becomes a gap).

### 3.2 Missing readings

**25.7% of the readings are missing**, but they are of two different kinds (Figures 3.1 and 3.2):

| Kind                                              | Share of all cells | Cause                                                                                                        |
| :------------------------------------------------ | -----------------: | :----------------------------------------------------------------------------------------------------------- |
| Late starts (before the customer's first reading) |             18.55% | the meter was installed later: one wave in January 2014, a second of more than 12,000 meters in January 2016 |
| Real gaps (after the first reading)               |              7.16% | transmission failures; three bad days: 2016-09-18 (100%), 2014-10-03 (99.96%), 2014-03-19 (50.75%)           |
| No reading at all                                 |        5 customers | —                                                                                                            |

![First reading dates](figures/dq_01_first_reading_dates.png)
_Figure 3.1: date of each customer's first reading: two installation waves, January 2014 and January 2016._

![Missing per day](figures/dq_02_missing_per_day.png)
_Figure 3.2: share of customers missing each day._

Thieves have **more real gaps** than honest customers (12.4% vs 7.4% of their days), so missing data is itself a
clue about theft.
**Rules:** gaps **between two real readings** are filled by **linear interpolation** (the consumption is
continuous on both sides). Gaps with no reading on one side (late starts, trailing gaps) get the **customer's
median**: filling them with 0 would pull the customer's mean down and create artificial "drops" at the
installation date, exactly the pattern a theft model learns. A customer with no reading at all gets 0.

### 3.3 Zeros

**17.8% of the real readings are exactly 0.** 2,109 customers are always 0; 14,504 never are. Zeros peak in
January–February 2014 (32.7% on 2014-01-31, the Chinese New Year, when people leave their homes).
Thieves have **fewer** zeros than honest customers (12.0% vs 18.5%), and only 1.6% of the always-zero customers
are thieves: a zero is mostly an empty house, not a bypass.
**Rule:** zeros are real readings and are **kept**.

### 3.4 Negative readings

The dataset has none, but an uploaded file in the application may.
**Rule:** a negative reading becomes a gap, then is filled like one. It is applied **first**, so that a negative
value never reaches the capping or the filling.

### 3.5 Spikes

The largest reading is **800,003 kWh** while 99% of the readings are below 69.8 kWh: 5,571 customers have a
maximum above 10 times their median, 1,214 above 100 times. We compared three caps per customer:

| Cap (per customer)                                                            | Readings capped | Worst customer (median 3.55 kWh) capped at |
| :---------------------------------------------------------------------------- | --------------: | -----------------------------------------: |
| mean + 2·std                                                                  |           3.87% |                                 56,889 kWh |
| mean + 3·std                                                                  |           1.20% |                           about 84,800 kWh |
| **robust mean + 3·std** (mean and std computed without the customer's top 1%) |       **1.82%** |                                **8.1 kWh** |

A plain mean + k·std fails exactly where it is needed: the spike inflates the std, so the cap stays absurd and
the spike survives (mean + 3·std even caps _fewer_ readings than the robust rule, because it leaves the big
spikes in place). The robust version ignores the top 1% when computing the statistics (Figure 3.3). Thieves and honest customers are
capped almost equally (1.83% vs 1.79%), so the cap removes no theft signal.
**Rule:** cap each customer at their own robust mean + 3·std, **before** filling, so a gap next to a spike is
never filled from an absurd value.

![Spike capping](figures/dq_03_spike_capping.png)
_Figure 3.3: the three customers with the largest spikes, before and after the robust cap._

### 3.6 The `clean()` contract

1. Each rule uses **only the customer's own readings**, never statistics across customers. Cross-customer
   statistics would leak validation and test data into training, and the application cleans **one** uploaded
   meter, where they don't exist. Checked: one meter cleaned alone gives exactly the same result as in the full
   table.
2. `FLAG` is dropped, so no feature can see the label.
3. The order is fixed: dates → negatives → cap → interpolation → median → 0.
4. No scaling: the Random Forest doesn't need it; models that do (k-NN, Label Spreading) scale inside their own
   pipeline.

### 3.7 Before and after

`clean()` returns 42,372 customers × 1,035 sorted days with no missing value and no negative value, in about
20 seconds. 7.06% of the cells are interpolated, 18.64% receive the customer's median and 0.01% receive 0;
1.82% of the real readings are capped, and the maximum drops from 800,003 to 27,180 kWh (a genuinely large
consumer whose median is 14,880 kWh). Figure 3.4 shows one customer per problem, before and after.

![Before cleaning](figures/dq_05_before_cleaning.png)
_Figure 3.4a: one customer per problem, before cleaning (late start, internal gaps, zeros, spike)._

![Before and after cleaning](figures/dq_06_before_after_cleaning.png)
_Figure 3.4b: the same customers before (left) and after (right) `clean()`._

### 3.8 All-zero customers

After cleaning, **2,759 customers are all zeros**: the 2,109 always-zero customers, the 5 empty ones, and 645
near-empty meters whose few readings (usually below 0.2 kWh) fall under their own cap. Their rows are identical,
so no model can separate their thieves (1.74%) from their honest customers. `clean()` keeps them, so the output
has the same customers as the input, and `is_active()` marks them: **every model is trained and evaluated on
active customers only**, so all scores are computed on the same population.

---

## 4. Behaviour analysis

_Owner: Hathout Abdeslam_ ✅ · _Notebook: `01b_behaviour_analysis.ipynb`_

To design features grounded in real meter behaviour without touching the held-out test set, all exploratory analysis was restricted to the **33,897 non-test customers** (31,005 honest = 91.47%; 2,892 thieves = 8.53%; 8,475 test customers locked).

### 4.1 Real customer profiles: vacation vs. bypass

Inspecting individual 1,034-day series reveals four distinct archetypes (Figure 4.1):

- **Honest steady household:** consistent daily baseline without prolonged anomalies.
- **Honest vacationer ("false alarm trap"):** drops sharply below 25% of its 75th-percentile baseline for a short stretch, then recovers back near its pre-drop mean (`recovery_index ≈ 1.0`).
- **Bypass thief:** drops abruptly into a prolonged low-consumption plateau and stays depressed (`recovery_index < 0.35`).
- **High-volatility / intermittent thief:** alternates between low usage and sharp consumption rebounds (`recovery_index > 1.5`).

![Behaviour profiles](figures/behaviour_01_examples_4_profiles.png)
_Figure 4.1: four real SGCC meter profiles illustrating steady usage, a temporary vacation drop that recovers, a sustained bypass drop, and an erratic tamperer._

### 4.2 Quantitative differences (honest vs. thieves)

Every behavioural indicator below differs significantly between honest customers and thieves (`p < 1e-7`, two-sided Mann–Whitney U tests; Figures 4.2–4.4):

| Behavioural indicator (non-test pool)      | Honest median [IQR]   | Thief median [IQR]    | Mann–Whitney _p_ |
| :----------------------------------------- | :-------------------- | :-------------------- | ---------------: |
| Mean daily usage (kWh)                     | 5.30 [1.65 – 9.68]    | 8.43 [4.18 – 16.54]   |         0.00e+00 |
| Missing (NaN) rate                         | 0.095 [0.013 – 0.579] | 0.215 [0.022 – 0.706] |         4.64e-35 |
| Raw zero-reading rate                      | 0.006 [0.000 – 0.127] | 0.003 [0.000 – 0.071] |         5.58e-13 |
| Volatility CV (`std / mean`, active)       | 0.508 [0.348 – 0.824] | 0.657 [0.449 – 0.974] |         0.00e+00 |
| Low-day share (`< 25%` p75, active)        | 0.014 [0.000 – 0.103] | 0.059 [0.002 – 0.219] |         8.97e-63 |
| Longest low-use run (days, active)         | 4.0 [0.0 – 33.0]      | 15.0 [1.0 – 73.0]     |         9.35e-53 |
| Recovery index (post/pre 60d, `≥ 7d` drop) | 0.835 [0.383 – 1.280] | 0.929 [0.507 – 1.522] |         6.77e-08 |
| 2nd-half / 1st-half ratio (active)         | 1.084 [0.872 – 1.364] | 1.332 [0.958 – 2.114] |         0.00e+00 |
| Summer / winter ratio (active)             | 1.138 [0.905 – 1.511] | 1.197 [0.926 – 1.671] |         7.23e-10 |

![Level, volatility and zeros](figures/behaviour_02_level_volatility_zeros.png)
_Figure 4.2: consumption level, relative volatility (CV), and zero-reading differences on the non-test pool._

![Drops and recovery](figures/behaviour_03_drops_and_recovery.png)
_Figure 4.3: low-day share, longest consecutive low-use streak, and post-drop recovery behaviour._

![Seasonality and trend](figures/behaviour_04_seasonality_and_trend.png)
_Figure 4.4: normalized seasonal cycle and multi-year regime shifts._

### 4.3 Design implications

1. **High-load financial incentive:** Thieves consume noticeably more overall (median 8.43 vs 5.30 kWh/day) and exhibit higher relative volatility (CV 0.657 vs 0.508).
2. **The vacant-house trap:** All-zero / inactive meters are 98.3% honest (1,661 honest vs 29 thieves in the non-test pool). A drop detector must gate on active consumption (`p75 >= 1.0 kWh`) so empty apartments are never flagged as bypasses.
3. **Why the vacation filter works:** Among active meters, honest customers' median longest low-use streak is just 4 days, whereas thieves reach 15 days at the median and 73+ days at the 75th percentile—accompanied by stronger multi-year regime shifts (1.332 vs 1.084) and summer/winter distortions.

---

## 5. Features

The 13 features turn each customer's 1,035 daily readings into one row of numbers. They are computed by
`build_features()` after `clean()`, saved once to `data/processed/features.csv`, and shared by every model, so
differences between models come from the models, not from the inputs.

### 5.1 Level and volatility features

_Owner: Nefsi Abdelouahab_ ✅ · _Notebook: `02_features_level.ipynb` · Code: `src/features_level.py`_

| Feature       | Meaning                                                               |
| :------------ | :-------------------------------------------------------------------- |
| `lvl_mean`    | average daily consumption (kWh)                                       |
| `lvl_median`  | typical daily consumption, not moved by rare high days                |
| `lvl_std`     | spread of the daily readings                                          |
| `lvl_iqr`     | spread of the middle 50% of days (75th − 25th percentile)             |
| `lvl_cv`      | `lvl_std / lvl_mean`: volatility relative to the customer's own level |
| `lvl_vol_7d`  | short-term jitter: mean standard deviation inside 7-day windows       |
| `lvl_vol_30d` | long-term swings: standard deviation of the 30-day moving average     |

Each feature uses only the customer's own readings, and the rolling windows shrink for an upload shorter than a
window, so the application can compute them on a single meter. On the 31,699 training and validation customers
(test set and all-zero meters excluded, 9.0% thieves):

- **Thieves consume more and vary more** (Figure 5.1): median daily consumption 8.5 vs 5.7 kWh, standard
  deviation 4.9 vs 2.6 kWh.
- **The strongest are `lvl_std` and `lvl_vol_30d`** (ROC-AUC 0.69 alone, PR-AUC 0.24 vs 0.09 for random), then
  `lvl_iqr`, `lvl_mean`, `lvl_median` and `lvl_vol_7d` (PR-AUC 0.18–0.20).
- `lvl_cv` is the weakest alone (ROC-AUC 0.56) but the only one not tied to the consumption level (correlation
  −0.47 with `lvl_mean`).
- Two pairs are almost duplicates (Figure 5.2): `lvl_std` / `lvl_vol_30d` (0.99) and `lvl_mean` / `lvl_median`
  (0.97). All seven are kept: a Random Forest is not hurt by correlated features, and feature importance later
  confirmed both members of the first pair are used.

![Level features by class](figures/lvl_01_by_class.png)
_Figure 5.1: the level features of honest customers and thieves (log scale)._

![Level features correlation](figures/lvl_02_correlation.png)
_Figure 5.2: Spearman correlation between the level features._

### 5.2 Drop, recovery and seasonality features

_Owner: Hathout Abdeslam_ ✅ · _Notebook: `02_features_consumption_drop.ipynb` · Code: `src/features_consumption_drop.py`_

Six `drop_` features operationalise the behavioural findings of Section 4 using strictly per-customer statistics (so single-meter inference in the web app matches batch extraction identically, with zero cross-customer leakage):

| Feature                    | Meaning                                                                                                                                                                                                 |
| :------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `drop_longest_low_run`     | Maximum consecutive streak (in days) below 25% of the customer's 75th-percentile baseline (computed only when `p75 >= 1.0 kWh`)                                                                         |
| `drop_recovery_index`      | Ratio of 60-day post-drop mean to 60-day pre-drop mean around the longest low-use run (when `run_len >= 7` days and `pre > 0.5 kWh`), clipped to `[0, 5]`; defaults to `1.0` when no `≥ 7d` drop occurs |
| `drop_low_day_ratio`       | Fraction of days below 25% of `p75` (active meters only, avoiding the vacant-house trap)                                                                                                                |
| `drop_zero_ratio`          | Fraction of days with reading `<= 0.05` kWh                                                                                                                                                             |
| `drop_summer_winter_ratio` | Ratio of summer (Jun–Aug) mean to winter (Dec–Feb) mean, smoothed with `+0.1` and clipped to `[0.05, 20.0]`                                                                                             |
| `drop_regime_shift`        | Absolute `log2` ratio between the second-half and first-half mean consumption (detecting mid-series permanent tampering)                                                                                |

Extraction runs in **1.33 seconds** on 33,897 customers (0 missing values, 0 infinite values). On the 33,897 non-test customers, five of the six features separate honest customers and thieves at `p < 1e-12` (Figure 5.3):

| Feature                    | Honest median [IQR] | Thief median [IQR]   | Mann–Whitney _p_ |
| :------------------------- | :------------------ | :------------------- | ---------------: |
| `drop_longest_low_run`     | 3.00 [0.00 – 29.00] | 14.00 [1.00 – 72.00] |         0.00e+00 |
| `drop_recovery_index`      | 1.00 [1.00 – 1.00]  | 1.00 [1.00 – 1.00]   |         2.47e-03 |
| `drop_low_day_ratio`       | 0.01 [0.00 – 0.09]  | 0.06 [0.00 – 0.22]   |         0.00e+00 |
| `drop_zero_ratio`          | 0.01 [0.00 – 0.20]  | 0.00 [0.00 – 0.10]   |         6.33e-13 |
| `drop_summer_winter_ratio` | 1.08 [0.91 – 1.45]  | 1.18 [0.92 – 1.64]   |         1.89e-17 |
| `drop_regime_shift`        | 0.31 [0.11 – 0.73]  | 0.59 [0.26 – 1.24]   |         0.00e+00 |

_(Note: `drop_recovery_index` shows identical medians `[1.00, 1.00]` across all meters because customers without a `≥ 7d` drop default to `1.0`; its separation appears on the subset that experiences prolonged drops, Section 4.2.)_ Pairwise correlations across the six features remain moderate to low (Figure 5.4), preventing redundant dimensions from distorting Euclidean distances in k-NN and Label Spreading.

![Drop feature distributions](figures/features_01_distributions.png)
_Figure 5.3: distributions of the six `drop_` features across honest customers and thieves (non-test pool).\_

![Drop features correlation](figures/features_02_correlation_matrix.png)
_Figure 5.4: correlation matrix of the six `drop_` features.\_

### 5.3 The shared feature table

_Owner: Nefsi Abdelouahab_ ✅ · _Notebook: `03_feature_table.ipynb`_

`build_features()` joins the two families into **42,372 × 13** values, checked for missing and infinite values.
`split.csv` stores, for each customer, its part of the split and its `active` flag. One candidate feature,
`miss_gap_ratio` (the share of real gaps, Section 3.2), scored well alone (PR-AUC 0.147, 7th of 14) and was
almost independent of the 13 others, so it was kept as a candidate and tested inside a model (Section 8.1.4).

---

## 6. Evaluation protocol and model selection rule

_Owner: together · draft by Nefsi Abdelouahab_ ✅ · _Code: `src/split.py`, `src/evaluation.py`_

**The split** (`make_split()`, seed 42, stratified so every part keeps about 8.5% thieves): 20% **test**, closed
until Day 8; 10% **validation**, for every score and every choice; the remaining 70% split into 10% **labelled**
and 90% **unlabelled** (7% and 63% of all customers; labels hidden, set to −1 for the semi-supervised models). This reproduces the real
situation: few verified audits, many uninspected meters. All parts are then filtered with `active`.

**The metrics** (`evaluate()`):

| Metric        | Meaning                                                                                          | Role               |
| :------------ | :----------------------------------------------------------------------------------------------- | :----------------- |
| `pr_auc`      | how well thieves are ranked above honest customers (random = the thief rate, 0.09)               | **main metric**    |
| `top100_hits` | share of thieves among the 100 meters flagged first: what an inspector visiting 100 meters finds | first tie-breaker  |
| `f1`          | balance of precision and recall at a threshold chosen on validation                              | second tie-breaker |
| `roc_auc`     | ranking quality over all thresholds                                                              | reported only      |

**Randomness.** A model with randomness is trained with 5 seeds and reported as mean ± std; with about 250
labelled thieves one run moves by several thousandths, so a gap smaller than about 2 std is not a real
difference.

**A simple reference.** Every table includes `lvl_std` used alone as a ranking (PR-AUC 0.253): a model is only
useful if it beats it.

**The selection rule, written on Day 5 before any model was trained:** (1) highest validation PR-AUC;
(2) ties broken by `top100_hits`, then F1; (3) the F1 threshold is chosen on validation; (4) the test set is used
**once**, for the chosen model only; (5) every model is trained and scored on active customers. Writing the rule
before any result exists means no one can choose a rule that favours their own model.
`notebooks/09_model_comparison.ipynb` applies it automatically to every results file.

---

## 7. Theory

### 7.1 Random Forest (baseline)

_Owner: Nefsi Abdelouahab_ ✅

A Random Forest [2] averages many decision trees, each trained on a bootstrap sample of the customers and
choosing each split among a random subset of the features (`max_features`). Averaging decorrelated trees
reduces variance without increasing bias. Two settings control overfitting: `min_samples_leaf` (a leaf must
average at least that many customers instead of memorising one) and `max_features`. The number of trees only
stabilises the average and does not overfit. With `class_weight='balanced'`, each thief weighs about ten times
an honest customer, so the trees don't simply predict "honest". It needs no feature scaling and outputs a
probability (`predict_proba`), which Self-Training requires.

### 7.2 Self-Training

_Owner: Nefsi Abdelouahab_ ✅

Self-Training [3] wraps a supervised classifier and uses the unlabelled data in rounds:

1. train the classifier on the labelled customers;
2. predict the unlabelled ones; every prediction whose probability exceeds a **confidence threshold** τ
   (for either class) becomes a **pseudo-label**;
3. add those customers to the training set and retrain; repeat until no new prediction passes τ, or a maximum
   number of rounds (10 in scikit-learn's `SelfTrainingClassifier`).

The idea: confident predictions are probably right, and each round the model sees more data. Its weakness is
the same idea: **a wrong pseudo-label is never corrected**. The next model learns from it and becomes confident
about similar customers, so errors can grow round after round (_confirmation bias_). The threshold sets the
trade-off: a low τ adds many customers and many mistakes, a high τ adds few. Self-Training therefore helps only
when the first model's confident predictions are mostly right, which we measure directly in Section 8.1.3,
because the hidden labels of the unlabelled customers are known to us.

### 7.3 k-Nearest Neighbours and Label Spreading

_Owner: Hathout Abdeslam_ ✅

**k-Nearest Neighbours (supervised baseline).** k-NN predicts a meter's theft probability from the labels of its `k` closest labelled neighbours in the 13-dimensional feature space:

- **Neighbourhood size `k`:** Under sparse supervision (only 250 labelled thieves), small `k` (such as default `k = 5`) tracks local label noise and produces only `k + 1` discrete probability levels—creating ties that artificially inflate trapezoidal PR-AUC (Section 8.1.1). Larger `k` smooths the local theft-rate estimate.
- **Distance weighting (`weights='distance'`):** Weighting each neighbour by $1 / d(x, x_i)$ prioritizes closer matches and yields continuous probabilities across meters, eliminating discrete probability ties.
- **Mandatory scaling:** Because `drop_longest_low_run` spans `[0, 1035]` while `drop_zero_ratio` lies in `[0, 1]` and consumption levels are strongly right-skewed, unscaled Euclidean distance is dominated by a few raw-scale columns. Fitting the scaler (`StandardScaler`, `RobustScaler`, or Yeo-Johnson `PowerTransformer`) strictly on training data inside a scikit-learn `Pipeline` avoids leakage and ensures identical scaling at deployment.

**Label Spreading (graph-based semi-supervised model).** Label Spreading [4] builds a weighted k-NN affinity graph $W$ over **all** active training meters—both the 10% labelled nodes ($Y \in \{0, 1\}$) and the 90% unlabelled nodes ($Y = -1$, initialised to zero mass)—then forms the symmetrically normalised graph operator $S = D^{-1/2} W D^{-1/2}$, where $D_{ii} = \sum_j W_{ij}$. At each iteration:

$$F(t + 1) = \alpha\, S\, F(t) + (1 - \alpha)\, Y$$

- **Graph degree `k` (`n_neighbors`):** controls how locally or broadly labels diffuse across the 27,704-node graph.
- **Clamping / propagation factor $\alpha \in (0, 1)$:** governs the balance between neighbour diffusion ($\alpha$) and anchoring to the initial labels ($1 - \alpha$). Higher $\alpha$ propagates further across unlabelled nodes and requires more iterations to converge (`max_iter = 200` at $\alpha = 0.8$).
- **Inductive scoring and cluster assumption:** Validation meters are scored via `predict_proba()` from their `k` nearest transduced nodes in the graph. Label Spreading improves over supervised k-NN only when classes occupy well-separated dense clusters; when minority-class thieves overlap heavily with the 91% honest majority, graph diffusion risks diluting theft mass toward the background prior.

### 7.4 Unsupervised anomaly detection: Isolation Forest and Local Outlier Factor

_Owner: Kebouchi Imad_ ✅

Unsupervised anomaly detection asks how effectively meter thieves can be prioritised using **zero theft labels**, treating illicit behaviour as structural deviation from normal residential usage across the 27,704 active training profiles (`labelled` + `unlabelled`). Even when surpassed by supervised models, a label-free model establishes a crucial reference baseline whenever verified field audits are absent or delayed.

- **Isolation Forest [5]:** Builds an ensemble of random binary isolation trees (`iTree`) over feature subsamples of size $\psi$ (`max_samples`, default $256$). Each split selects a random feature and split point within its range. Points that lie far from dense residential clusters isolate near the root with short expected path length $E(h(x))$, which maps monotonically to a bounded anomaly score $s(x, \psi) = 2^{-E(h(x)) / c(\psi)} = -\text{score\_samples}(x) \in [0, 1]$, where $c(\psi)$ is the average path length of an unsuccessful BST search. Because splits act independently per axis, Isolation Forest is scale-invariant.
- **Local Outlier Factor (LOF, `novelty=True`) [6]:** Compares the local reachability density ($\mathrm{lrd}_k$) of a query meter $x$ against the densities of its $k$ nearest training neighbours: $\mathrm{LOF}_k(x) = \frac{1}{k}\sum_{o \in N_k(x)} \mathrm{lrd}_k(o)/\mathrm{lrd}_k(x)$. Values near $1$ indicate uniform density, whereas values $\gg 1$ signal sparse regions. Because `-lof.score_samples(x)` equals $\mathrm{LOF}_k(x) \in [1, \infty)$, we convert it monotonically into $[0, 1)$ via $1 - 1 / \max(\mathrm{LOF}_k(x), 1)$ so `PR-AUC`, `ROC-AUC`, and `top100_hits` remain exact while thresholded `evaluate()` inputs stay bounded. Unlike Isolation Forest, LOF relies on Euclidean distances in $\mathbb{R}^{13}$ and is sensitive to feature scaling (`StandardScaler` vs `PowerTransformer`).

---

## 8. Results (validation set)

### 8.1 Random Forest and Self-Training

_Owner: Nefsi Abdelouahab_ ✅ · _Notebooks: `04_random_forest_baseline.ipynb`, `05_self_training.ipynb`, `06_features_comparison.ipynb`_

Training: 2,716 labelled active customers (250 thieves). Validation: 3,995 active customers (361 thieves, random
PR-AUC 0.090).

#### 8.1.1 Random Forest baseline

| Model                                                                   | PR-AUC            | top100_hits | ROC-AUC |
| :---------------------------------------------------------------------- | :---------------- | ----------: | ------: |
| `lvl_std` alone (reference)                                             | 0.253             |        0.52 |   0.689 |
| Random Forest, default (fully grown trees)                              | 0.211 ± 0.003     |        0.40 |   0.695 |
| **Random Forest, tuned** (`min_samples_leaf=50`, `max_features='sqrt'`) | **0.253 ± 0.003** |        0.45 |   0.706 |

- **The default forest overfits:** with only 250 thieves, fully grown trees memorise the training customers and
  score worse than one feature alone.
- **Tuning** (`min_samples_leaf` 1/5/20/50 × `max_features` sqrt/0.5/1.0, 5 seeds each): larger leaves help
  steadily (0.211 → 0.253) and `sqrt` wins at every leaf size. 20 was at the edge of the first grid, so 50 was
  added; a check at 100 fell to 0.232. Leaf 20 is 0.004 lower (about 1.5 std) with more thieves in the top 100
  (0.51 vs 0.45); the rule puts PR-AUC first, so 50 is kept.
- **300 trees**, a common starting point, was then checked: 50 / 100 trees score lower and less stably
  (0.244 / 0.248), and 500 / 1,000 trees no higher (0.252) while training takes 1.6 / 3.4 times longer.
- **The F1 threshold** chosen on validation is 0.56 (F1 0.29, precision 0.21, recall 0.46): one flag in five is a
  thief, and almost half of the thieves are caught.
- **Feature importance** (Figure 8.2): the level features take 79% of the importance, `lvl_vol_30d` (0.18) and
  `lvl_std` (0.17) first; the best drop feature is `drop_regime_shift` (0.056).

**Key finding: with 10% of the labels, the tuned forest only matches the best single feature (0.253).** This is
the bar Self-Training must beat by using the 90% unlabelled customers.

**Why `lvl_std` is the reference.** Scored alone, `drop_zero_ratio` seems slightly better (PR-AUC 0.256), but
its ROC-AUC is 0.500 (chance): 35% of the validation customers share the value 0, and the trapezoidal PR-AUC
draws a straight line across that tie, adding area that isn't real. Without interpolation
(`average_precision_score`) it scores 0.092, the same as random, while `lvl_std` keeps 0.255. The same tie effect
can inflate the PR-AUC of k-NN, whose probabilities take only k + 1 values.

![PR curve](figures/rf_01_pr_curve.png)
_Figure 8.1: precision–recall curve of the tuned Random Forest (seed 42) against `lvl_std` alone, with the chosen F1 threshold._

![Feature importance](figures/rf_02_feature_importance.png)
_Figure 8.2: feature importance of the tuned Random Forest (blue: level, orange: drop)._

#### 8.1.2 Self-Training

The tuned forest, unchanged, inside `SelfTrainingClassifier`, trained on the labelled + 24,988 unlabelled active
customers, 5 seeds per threshold:

| Threshold τ                 | PR-AUC            | top100_hits | Pseudo-labelled as thief (wrong) | Pseudo-labelled as honest (actually thieves) |
| :-------------------------- | :---------------- | ----------: | :------------------------------- | :------------------------------------------- |
| Baseline (no Self-Training) | **0.253 ± 0.003** |       0.454 | –                                | –                                            |
| 0.70                        | 0.209 ± 0.004     |       0.348 | 3,065 (**75%**)                  | 21,410 (6.4%)                                |
| 0.85                        | 0.211 ± 0.004     |       0.368 | 1,545 (**70%**)                  | 10,842 (4.0%)                                |
| 0.95                        | 0.253 ± 0.003     |       0.454 | 0                                | 0                                            |

At 0.70 and 0.85 Self-Training is **clearly worse** (about 0.04 lower, more than 10 std). At 0.95 it adds no
customer and is the baseline itself.

#### 8.1.3 Why the pseudo-labels go wrong

- **The forest is never very sure.** In round 1 its theft probabilities on the unlabelled customers range only
  from 0.10 to 0.84, so τ = 0.95 never fires.
- **Its confidence is unreliable on the theft side.** Among validation customers it scores 0.70–0.85, its most
  confident band, only **33%** are thieves; below 0.30, only 3.2% are (random 9.0%). It recognises clear honest
  customers, not thieves.
- **Confirmation bias, round by round** (τ = 0.85, Figure 8.3): rounds 1–2 add only honest customers, 98.5%
  correctly. From round 3 the forest, retrained on its own labels, grows over-confident and starts labelling
  thieves: 140 of 272 wrong in round 3, up to 148 of 166 (89%) in round 9. Each wrong pseudo-thief teaches the
  next forest that an honest profile is theft.
- **Clean pseudo-labels don't help either.** A variant that adds only honest pseudo-labels (probability ≤ 0.15)
  adds about 1,390 customers, only 2.3% of them hidden thieves, yet scores 0.249 ± 0.003, within 2 std of the
  baseline: those customers are the easy, low-probability ones and teach nothing about the border between
  thieves and honest customers.

![Pseudo-labels per round](figures/st_01_pseudo_labels_per_round.png)
_Figure 8.3: pseudo-labels added per round (τ = 0.85, seed 0), right vs wrong, for each class._

**Conclusion.** Self-Training does not beat the Random Forest on this data: with 250 labelled thieves and
features whose best single member is as good as the forest, the first model's confident predictions are right
only about one time in three for thieves, and the model teaches itself its own mistakes.

#### 8.1.4 Features comparison

The tuned forest on four feature sets (5 seeds each):

| Features                  |   n | PR-AUC            | top100_hits | ROC-AUC |
| :------------------------ | --: | :---------------- | ----------: | ------: |
| level only                |   7 | 0.235 ± 0.003     |       0.434 |   0.685 |
| drop only                 |   6 | 0.142 ± 0.001     |       0.194 |   0.627 |
| **all 13**                |  13 | **0.253 ± 0.003** |       0.454 |   0.706 |
| all 13 + `miss_gap_ratio` |  14 | 0.250 ± 0.002     |       0.456 |   0.715 |

- **The two families are complementary**: removing the drop features costs 0.018 (about 6 std), although they
  carry only 21% of the importance; alone they are weak (0.142). Level says how much a customer consumes, drop
  says how the consumption changes.
- The forest on the 7 level features (0.235) is **below `lvl_std` used alone** (0.253): with 250 thieves, the
  correlated level features add more noise than signal.
- **`miss_gap_ratio` brings nothing inside the model** (−0.003, about 1 std; 0.2525 even after retuning), so the
  shared table stays at 13 features.
- Retuning each set with a small grid changes none of these conclusions.

### 8.2 k-NN, Label Spreading and the 100%-labels upper bound

_Owner: Hathout Abdeslam_ ✅ · _Notebooks: `04b_knn_baseline.ipynb`, `05b_label_spreading.ipynb`, `06b_rf_100pct_upper_bound.ipynb` · Results: `report/results/student*b*_\_val.csv`\*

All models below are fit strictly on active customers (`2,716` labelled with `250` thieves; `24,988` unlabelled) and scored on the `3,995` active validation customers (`361` thieves, random PR-AUC `0.0904`). Deterministic models (`k-NN`, `Label Spreading`) have zero seed variance (`std = 0.0`).

#### 8.2.1 k-NN baseline

We swept `scaler ∈ {StandardScaler, RobustScaler, PowerTransformer}` × `k ∈ [5..300]` × `weights ∈ {'uniform', 'distance'}`:

| Model                          | Settings                                |   PR-AUC   |     AP     | `top100_hits` |  ROC-AUC   | F1 @ 0.5 |
| :----------------------------- | :-------------------------------------- | :--------: | :--------: | ------------: | :--------: | :------: |
| `lvl_std` alone (reference)    | —                                       |   0.2527   |   0.255    |         0.520 |   0.6894   |  0.1772  |
| `k-NN, default`                | `StandardScaler, k=5, uniform`          |   0.1521   |   0.1230   |         0.310 |   0.5710   |  0.0823  |
| `k-NN, tuned (StandardScaler)` | `StandardScaler, k=300, distance`       |   0.2545   |   0.2566   |         0.570 |   0.6768   |  0.0000  |
| **`k-NN, tuned`**              | **`PowerTransformer, k=150, distance`** | **0.2678** | **0.2696** |     **0.580** | **0.7070** |  0.0000  |

- **Scaling & neighbourhood size matter:** Yeo-Johnson `PowerTransformer` normalises the heavily skewed consumption features, and smoothing over `k = 150` distance-weighted neighbours reaches **0.2678 PR-AUC** and **58 thieves in the top 100**—beating both `lvl_std` alone (`0.2527`) and Student A's tuned Random Forest (`0.2528 ± 0.0033`).
- **Tie-inflation audit (Section 8.1.1):** At `k = 5` with `weights='uniform'`, outputs take only 6 discrete values, inflating trapezoidal `pr_auc` above `average_precision_score` (`AP`) by `+0.0291` to `+0.0368` across scalers (`0.1521` vs `0.1230` for `StandardScaler`). Switching to `weights='distance'` gives `3,995` distinct scores and removes tie inflation (`tie_gap = -0.0018` at `k = 150`).
- **Why `F1 @ 0.5` is `0.000` at large `k`:** With 9.2% thieves in training, averaging over 150 neighbours keeps predicted probabilities centred near `0.09`, below `0.5`. The validation-chosen F1 threshold is **`0.1448`** (`F1 = 0.3034`, precision `0.369`, recall `0.258`).

|              k-NN tuning across scalers               | PR curves: tuned k-NN vs default & `lvl_std`  |
| :---------------------------------------------------: | :-------------------------------------------: |
| ![k-NN tuning curve](figures/knn_01_tuning_curve.png) | ![k-NN PR curve](figures/knn_02_pr_curve.png) |

_Figures 8.4 & 8.5: k-NN validation PR-AUC vs `k` across scalers (left) and precision–recall curve with optimal validation threshold `0.1448` (right)._

#### 8.2.2 Label Spreading

Using `LabelSpreading(kernel='knn', max_iter=200)` on the `27,704` active training meters (`2,716` labelled + `24,988` with `-1`), we evaluated the roadmap grid `k ∈ {10, 20, 30}` × `α ∈ {0.2, 0.5, 0.8}` (with scalers fit only on the `27,704` training meters), plus an extended-`k` check (`k ∈ {50, 100}`) to isolate small-`k` neighbourhood noise from graph diffusion itself:

| Model                                            | Settings                            |   PR-AUC   | `top100_hits` |  ROC-AUC   | F1 @ 0.5 |
| :----------------------------------------------- | :---------------------------------- | :--------: | ------------: | :--------: | :------: |
| `Label Spreading, StandardScaler` (best roadmap) | `StandardScaler, k=30, α=0.5`       |   0.1510   |         0.310 |   0.6131   |  0.0055  |
| `Label Spreading` (roadmap `k=10`)               | `PowerTransformer, k=10, α=0.8`     |   0.1778   |         0.320 |   0.6584   |  0.0109  |
| **`Label Spreading` (best roadmap)**             | **`PowerTransformer, k=20, α=0.8`** | **0.1943** |         0.340 | **0.6652** |  0.0055  |
| `Label Spreading` (roadmap `k=30`)               | `PowerTransformer, k=30, α=0.8`     |   0.1910   |         0.380 |   0.6641   |  0.0000  |
| `Label Spreading, extended k`                    | `PowerTransformer, k=100, α=0.5`    |   0.2338   |         0.430 |   0.6753   |  0.0000  |

_(All 18 roadmap runs converged within 8–52 iterations; `StandardScaler, k=10` produced 4 `NaN` predictions on isolated validation nodes, replaced with `0.0`, whereas `PowerTransformer` produced 0 `NaN`s. Validation F1 threshold for `k=100, α=0.5` is `0.1277`, `F1 = 0.2643`.)_

**Why Label Spreading fails to beat k-NN.** Auditing `ls.label_distributions_` on the `24,988` unlabelled training nodes against their hidden ground truth (`k = 20`) explains the drop:

- At `α = 0.2 / 0.5 / 0.8`, the model labels `1,076 / 635 / 66` unlabelled meters as thieves (`p >= 0.5`), of which **`842 (78%) / 473 (74%) / 41 (62%)`** are false alarms.
- Mean transduced theft probability across the `24,988` unlabelled nodes is pulled down to **`0.080 → 0.076`**, yielding a transductive PR-AUC of only `0.162 → 0.177`.
- Because only `250 / 27,704` (`0.90%`) of graph nodes start with label `1` and honest and thief profiles overlap in 13D space, iterative Laplacian diffusion washes out the minority thief signal toward the 91% honest majority. Even at `k = 100`, Label Spreading (`0.2338`) trails supervised `k-NN, tuned` (`0.2678`).

|   Roadmap grid (`StandardScaler` vs `PowerTransformer`)    |                     Transductive scores & `α` sweep                      |
| :--------------------------------------------------------: | :----------------------------------------------------------------------: |
| ![Label Spreading heatmap](figures/ls_01_grid_heatmap.png) | ![Label Spreading transduction](figures/ls_02_transduction_analysis.png) |

_Figures 8.6 & 8.7: Label Spreading validation PR-AUC heatmap (left) and transductive score overlap vs supervised k-NN baseline (right)._

#### 8.2.3 Random Forest on 100% of labels (upper bound)

To measure the exact cost of hiding 90% of the labels, we trained `RandomForestClassifier` (`300` trees, `class_weight='balanced'`, 5 seeds `0..4`) on **all 27,704 active training meters** (`2,493` thieves — 10× more verified audits):

| Experiment (`100%` labels)                    | Settings                                     |       PR-AUC        | `top100_hits` |  ROC-AUC   |
| :-------------------------------------------- | :------------------------------------------- | :-----------------: | ------------: | :--------: |
| `Random Forest, 100% labels (default)`        | `min_samples_leaf=1, max_features=sqrt`      |   0.3015 ± 0.0057   |         0.580 |   0.7386   |
| `Random Forest, 100% labels (Day 6 settings)` | `min_samples_leaf=50, max_features=sqrt`     |   0.3027 ± 0.0013   |         0.588 |   0.7451   |
| **`Random Forest, 100% labels (tuned)`**      | **`min_samples_leaf=10, max_features=sqrt`** | **0.3203 ± 0.0030** |         0.564 | **0.7494** |

- With 2,493 thieves instead of 250, trees no longer need `leaf = 50` to avoid overfitting; tuning down to `min_samples_leaf = 10` raises validation PR-AUC to **`0.3203 ± 0.0030`** (validation F1 threshold `0.5971`, `F1 = 0.3487`).
- Across label budgets `10% → 25% → 50% → 100%` (`leaf = 10`), PR-AUC climbs steadily (`0.2750 → 0.3007 → 0.3002 → 0.3203`), establishing a **`+0.067` PR-AUC ceiling** over the 10%-label forest (`0.2528`) that neither Self-Training nor Label Spreading could bridge without real audit labels.

|            Label-budget learning curve (10% → 100%)            |     PR curves: 10% models vs 100% upper bound      |
| :------------------------------------------------------------: | :------------------------------------------------: |
| ![RF 100% learning curve](figures/rf100_01_learning_curve.png) | ![RF 100% PR curve](figures/rf100_02_pr_curve.png) |

_Figures 8.8 & 8.9: validation PR-AUC as verified training labels increase from 10% to 100% (left) and precision–recall curves against the 100%-labels upper bound (right)._

### 8.3 Unsupervised anomaly detection

_Owner: Kebouchi Imad_ ✅ · _Notebook: `07_anomaly_detection.ipynb` · Results: `report/results/student_c_anomaly_detection_val.csv`_

Both unsupervised detectors were trained on the 27,704 active meters in `labelled + unlabelled` **without accessing a single label**, then scored on the 3,995 active validation meters (`361` thieves, `0.0904` random baseline):

| Model                             | Settings                                                             |     Val PR-AUC      | Top-100 hits |  F1 @ 0.5  | Val ROC-AUC |
| :-------------------------------- | :------------------------------------------------------------------- | :-----------------: | :----------: | :--------: | :---------: |
| **Isolation Forest, tuned**       | `n_estimators=200`, `max_samples=auto`, `max_features=1.0` (5 seeds) | **0.2259 ± 0.0012** |  **0.434**   | **0.2605** | **0.6398**  |
| **Isolation Forest, default**     | `n_estimators=100`, `max_samples=auto`, `max_features=1.0` (5 seeds) |   0.2245 ± 0.0033   |    0.436     |   0.2605   |   0.6377    |
| **Local Outlier Factor, tuned**   | `StandardScaler`, `n_neighbors=100`, `novelty=True`                  |       0.1427        |    0.250     |   0.0366   |   0.6136    |
| **Local Outlier Factor, default** | `StandardScaler`, `n_neighbors=20`, `novelty=True`                   |       0.1300        |    0.200     |   0.0215   |   0.5947    |

![Isolation Forest grid search and tree sensitivity](figures/anom_01_if_tuning.png)
_Figure 8.10: Validation PR-AUC across the Isolation Forest (`max_samples × max_features`) grid (left) and `n_estimators` sensitivity with 5-seed error bars (right)._

![Unsupervised anomaly detection comparison](figures/anom_02_comparison.png)
_Figure 8.11: Unsupervised validation PR-AUC (left) and Top-100 inspector hit rate (right) against the 9.0% random baseline._

Key findings from the label-free track:

- **Nearly 5× lift with zero labels:** Default Isolation Forest achieves `0.2245 ± 0.0033` PR-AUC and `43.6%` Top-100 hits (`4.8×` random). Doubling `n_estimators` to `200` trims cross-seed variance nearly threefold (`0.0033 → 0.0012`) and nudges PR-AUC to `0.2259` (`ROC-AUC 0.6398`, best val F1 `0.2685` at threshold `0.508`). Fitting default IF on just the 2,716 labelled meters without reading labels yields `0.2241 ± 0.0028`, showing tree subsampling ($\psi = 256$) saturates quickly.
- **Why LOF trails Isolation Forest (`0.1427` vs `0.2259`):** Power-transforming features (`0.123–0.126` PR-AUC) compresses heavy-tailed kWh outliers into dense Gaussian regions where high-consuming suspects look locally normal, whereas `StandardScaler` with wider neighbourhoods (`k = 100`) reaches `0.1427`. Global tree isolation handles skewed 13D commercial/residential consumption extremes far better than local Euclidean density.
- **Label gap vs supervised models:** Tuned Isolation Forest stays `0.042` PR-AUC below tuned supervised `k-NN` (`0.2678`), confirming that verified field labels provide decisive separation inside moderate-consumption regions where thieves resemble normal households.

---

## 9. Audit impact

_Owner: Kebouchi Imad_ ✅ · _Notebook: `08_audit_impact.ipynb` · Results: `report/results/audit_impact_val.csv`_

To translate validation scores into operational utility-crew ROI, we compare four models spanning all three learning paradigms against random door-to-door checks across realistic field inspection budgets (`50`, `100`, and `500` visits out of `3,995` active `val` meters, `361` thieves):

| Budget (% of fleet) | Model                                | Thieves found | Hit rate (%) | Lift vs random | Thieves recovered (%) |
| :-----------------: | :----------------------------------- | :-----------: | :----------: | :------------: | :-------------------: |
|  **Top 50** (1.3%)  | Random inspection                    |      4.5      |     9.0%     |     1.00×      |         1.3%          |
|                     | `k-NN, tuned` (Winner)               |      30       |    60.0%     |     6.64×      |         8.3%          |
|                     | `Isolation Forest, tuned` (0 labels) |    **34**     |  **68.0%**   |   **7.53×**    |       **9.4%**        |
|                     | `Label Spreading, k=100`             |      30       |    60.0%     |     6.64×      |         8.3%          |
|                     | `Random Forest, tuned`               |      27       |    54.0%     |     5.98×      |         7.5%          |
| **Top 100** (2.5%)  | Random inspection                    |      9.0      |     9.0%     |     1.00×      |         2.5%          |
|                     | **`k-NN, tuned` (Winner)**           |    **58**     |  **58.0%**   |   **6.42×**    |       **16.1%**       |
|                     | `Random Forest, tuned`               |      44       |    44.0%     |     4.87×      |         12.2%         |
|                     | `Isolation Forest, tuned` (0 labels) |      44       |    44.0%     |     4.87×      |         12.2%         |
|                     | `Label Spreading, k=100`             |      43       |    43.0%     |     4.76×      |         11.9%         |
| **Top 500** (12.5%) | Random inspection                    |     45.2      |     9.0%     |     1.00×      |         12.5%         |
|                     | **`k-NN, tuned` (Winner)**           |    **128**    |  **25.6%**   |   **2.83×**    |       **35.5%**       |
|                     | `Random Forest, tuned`               |      121      |    24.2%     |     2.68×      |         33.5%         |
|                     | `Label Spreading, k=100`             |      109      |    21.8%     |     2.41×      |         30.2%         |
|                     | `Isolation Forest, tuned` (0 labels) |      107      |    21.4%     |     2.37×      |         29.6%         |

![Inspection hit rate by field budget](figures/audit_01_budget_efficiency.png)
_Figure 9.1: Audit hit rate and thieves recovered across inspection budgets of 50, 100, and 500 meters on the active validation split._

Visiting the **Top 100** meters ranked by `k-NN, tuned` (`2.5%` of active validation meters) catches **58 thieves vs 9 by chance** (`6.4×` lift, recovering `16.1%` of all thieves), outperforming every alternative model by 14–15 detections at the `100`-visit operating point. Notably, label-free Isolation Forest dominates the extreme tail (`34 / 50` thieves at budget `50`), reinforcing its value as a cold-start pre-filter before labels accrue.

We also test our Section 4 holiday hazard on the **518 vacation-like honest meters** in active `val` (`drop_longest_low_run >= 14` days and recovery ratio `0.75 <= drop_recovery_index <= 1.25`, `14.3%` of all 3,634 honest meters):

| Alert Rule                                                    | All honest false-alarm rate | Vacation-like honest false alarms | Strict recovery `[0.80, 1.20]` (`n=474`) |
| :------------------------------------------------------------ | :-------------------------: | :-------------------------------: | :--------------------------------------: |
| **`k-NN, tuned` High (`>= 0.1724`, Top-100 tier)**            |  **1.16%** (`42 / 3,634`)   |      **4.25%** (`22 / 518`)       |                **3.80%**                 |
| **`k-NN, tuned` Watchlist (`>= 0.1448`, F1 tier)**            |    4.38% (`159 / 3,634`)    |        9.07% (`47 / 518`)         |                  8.86%                   |
| `Isolation Forest, tuned` (`>= 0.508`)                        |    5.50% (`200 / 3,634`)    |        12.55% (`65 / 518`)        |                  13.08%                  |
| `Random Forest, tuned` (`class_weight="balanced"`, `>= 0.50`) |  29.25% (`1,063 / 3,634`)   |       41.70% (`216 / 518`)        |                  40.51%                  |

![False-alarm rate on all honest vs vacation-like honest meters](figures/audit_02_vacation_false_alarms.png)
_Figure 9.2: False-alarm rates across all 3,634 honest validation meters versus the 518 vacation-like honest meters._

At the `High` dispatch cutoff (`>= 0.1724`), `k-NN, tuned` misflags only **4.25%** (`22 / 518`) of vacationing customers compared with `12.55%` for Isolation Forest and `41.70%` for class-balanced Random Forest (`>= 0.50`), because `drop_recovery_index` distinguishes recovered trips from permanent meter bypasses. Even so, vacation-like meters still remain ~2–3× more likely than average honest meters to enter the `Watchlist`, directly motivating the on-site holiday check in Section 11.

---

## 10. Comparative study, best model and selection criteria

_Owner: together_ ✅ · _Notebook: `09_model_comparison.ipynb` · Results: `report/results/model_comparison_val.csv`, `report/results/final_test_results.csv`_

All seven validation result files (`student_a_*`, `student_b_*`, `student_c_*`) were consolidated in `notebooks/09_model_comparison.ipynb` (`27` rows total: `1` single-feature reference, `7` ablation/upper-bound experiments, and `19` candidate rows collapsing to `17` unique candidate models after exact-score deduplication).

![Final model comparison across all tracks on the validation set](figures/day8_01_model_comparison.png)
_Figure 10.1: All 17 unique candidate models across the supervised, semi-supervised, and unsupervised tracks on the active validation split (`3,995` meters)._

Applying the Section 6 selection rule gives an unambiguous verdict:

- **Strict reading:** **`k-NN, tuned`** (`PowerTransformer, k=150, weights=distance`, Hathout Abdeslam) ranks #1 at **PR-AUC `0.2678`** (`top100_hits = 0.580`, `roc_auc = 0.7070`, `F1 = 0.3007` at val threshold `0.1448`).
- **Noise (`2 std`) reading:** `k-NN, tuned` is deterministic (`std = 0.0`). Its gap to #2 (`k-NN, tuned (StandardScaler)`, `0.2545`, gap `0.0133 > 0.0`) and #3 (`Random Forest, tuned`, `0.2528 ± 0.0033`, gap `0.0150 > 2 std = 0.0065`) exceeds noise, so `k-NN, tuned` stands **alone** as the unique `tied with best = True` winner. No model triggers the tie-inflation flag (`check ties = False` throughout).

The winning pipeline (`PowerTransformer() -> KNeighborsClassifier(n_neighbors=150, weights="distance")`) was fitted strictly on the `2,716` active `labelled` meters, exported to `models/winning_model.joblib` (with `.npz` cross-version training data), wired into `src/predict.py`, and evaluated **exactly once** end-to-end on the untouched active `test` split (`7,914` meters, `713` thieves, `9.01%` base rate) using the validation threshold `0.1448`:

| Split                 | Active meters | Thieves (base rate) | Model & Settings                                    | Decision threshold |   PR-AUC   | F1 @ val thr |  ROC-AUC   |     Top-100 hits     |
| :-------------------- | :-----------: | :-----------------: | :-------------------------------------------------- | :----------------: | :--------: | :----------: | :--------: | :------------------: |
| **Validation**        |     3,995     |     361 (9.04%)     | `k-NN, tuned` (`PowerTransformer, k=150, distance`) |       0.1448       | **0.2678** |  **0.3007**  | **0.7070** | **0.5800** (`6.42×`) |
| **Test (single run)** |   **7,914**   |   **713 (9.01%)**   | **`k-NN, tuned` (`src/predict.py` end-to-end)**     |     **0.1448**     | **0.2267** |  **0.2284**  | **0.6958** | **0.5000** (`5.55×`) |

Evaluating the frozen validation operational cut-offs (`RISK_CUTOFFS`: `High >= 0.1724`, `Watchlist ∈ [0.1448, 0.1724)`, `Normal < 0.1448`) on the `7,914` test meters confirms clean monotonic risk stratification out-of-sample:

- **`High` (`>= 0.1724`):** `161` meters flagged, **`71` real thieves (`44.1%` theft rate, `4.9×` base rate)**.
- **`Watchlist` (`[0.1448, 0.1724)`):** `317` meters flagged, **`65` real thieves (`20.5%` theft rate, `2.3×` base rate)**.
- **`Normal` (`< 0.1448`):** `7,436` meters, `577` thieves (`7.8%` theft rate).

Generalisation from validation to test holds cleanly (`ROC-AUC` shifts only `0.7070 → 0.6958` and `Top-100` reaches `50 / 100` thieves caught on a `2×` larger pool), with zero retraining or retuning after unsealing `test`.

---

## 11. Deployment: the web application

The application (Streamlit, `app/`) makes predictions on new meters introduced by the user. Every page calls the
same `predict()`: `clean()` → `build_features()` → the saved winning model, so the pages don't depend on which
model won.

### 11.1 Meter inspector

_Owner: Nefsi Abdelouahab_ ✅ · _PDF Ticket: Kebouchi Imad_ ✅ · _Code: `app/app_pages/meter_inspector.py`, `app/ticket.py`, `app/utils.py`, `app/charts.py`_

The user searches a meter ID or uploads a CSV in the `data.csv` format. The page shows, from top to bottom:

- **Status:** the theft probability and its risk level (Low / Watchlist / High, cut-offs chosen on validation),
  whether the meter consumes at all (`is_active()`), and the share of days with a real reading. An all-zero meter
  is shown as "not scorable" instead of receiving a meaningless score.
- **Consumption over time:** measured days, the values `clean()` filled in (drawn differently, over grey bands,
  so a filled period is never mistaken for real consumption), a 30-day trend, capped spikes with their raw value,
  and the longest low-use run.
- **Month by month:** one line per year, so a month is compared with the same month of another year, and a
  heatmap of the share of real readings per month.
- **Data quality:** the problems of Section 3 for this meter, and what `clean()` changed, rule by rule.
- **Compared with all meters:** the percentile of each of the 13 features among the active meters (descriptive,
  not a score), short factual observations, and a one-click **Download inspection ticket (PDF)** button (`app/ticket.py`) that exports a single-page A4 field dispatch sheet with the risk badge, feature summary, daily sparkline, automated signal notes, and an on-site checklist.

![Meter inspector](../docs/images/meter_inspector_overview.png)
_Figure 11.1: the live connected Meter Inspector scoring meter `0387DD8A07E07FDA6271170F86AD9151`._

### 11.2 Batch ranking and home page

_Owner: Hathout Abdeslam_ ✅ · _Deployment: Kebouchi Imad_ ✅ · _Code: `app/app.py`, `app/app_pages/batch_ranking.py`, `app/batch_utils.py`, `src/predict.py`_

Both pages reuse `.streamlit/config.toml` and `COLORS` / `apply_style()` from `app/charts.py` so the entire multi-page application (`streamlit run app/app.py`) shares one visual language:

- **Home page (`app/app.py`):** Summarizes dataset scale (`42,372` meters, `39,613` active, `2,759` all-zero excluded), theft prevalence (`8.53%`), the `13` engineered features, live `predict()` connection status, and a dynamic **validation leaderboard** loaded automatically from `report/results/student_*_val.csv` (`17` candidate models), alongside direct navigation cards to **Meter Inspector** and **Batch Ranking**.
- **Batch ranking (`app/app_pages/batch_ranking.py`):** Allows engineers to score a dataset batch (defaulting to the **Validation set** of `4,238` meters so `test` stays protected, or `500` / `2,000` / all `42,372` meters) or an uploaded CSV validated against the `data.csv` schema:
  - **Live inference (`src/predict.py`) & honest fallbacks:** Calls the exported winning pipeline (`models/winning_model.joblib` with deterministic `.npz` refit across scikit-learn versions) and applies validation-calibrated cut-offs (`RISK_CUTOFFS`: `Watchlist >= 0.1448`, `High >= 0.1724`). If `predict()` raises `NotImplementedError`, the UI falls back to a gray `Not connected` badge without inventing probabilities; all-zero meters are always marked `Not scorable` and excluded from ranking.
  - **Audit queue & metrics:** Ranks active meters descending by `theft_probability`, reports **Top-100** (`58.0%`) and **Budget-K** hit rates (with `6.4×` lift over random checks and live `0.2678` PR-AUC / `0.7070` ROC-AUC whenever `FLAG` labels are present), plots the probability distribution, audit lift curve, and risk-tier counts, supports filtering/CSV download, and lets the user copy a flagged `CONS_NO` straight into the **Meter Inspector**.

![Batch ranking overview](../docs/images/batch_ranking_overview.png)
_Figure 11.2: the live connected Batch Ranking audit queue scoring the active validation batch._

---

## 12. Conclusion and limitations

_Owner: together_ ✅

1. **Both feature families and honest cleaning matter:** Preserving raw zero/gap structure in `clean()` and pairing `lvl_` level/volatility statistics with `drop_` recovery/seasonality descriptors is essential—removing `drop_` loses `0.018` PR-AUC (`~6 std`), while adding `miss_gap_ratio` yields no gain.
2. **Smooth supervised k-NN beats trees and semi-supervised methods under 9% imbalance:** With only `250` labelled thieves (`10%`), `PowerTransformer + KNeighborsClassifier(k=150, weights="distance")` reaches **`0.2678` PR-AUC** on validation and **`0.2267` PR-AUC (`50.0%` Top-100 hits, `5.55×` random lift)** on the untouched test set (`High` tier `>= 0.1724` achieves a `44.1%` thief rate). Both Self-Training (`70–75%` false pseudo-thieves) and Label Spreading (`62–78%` false pseudo-thieves diluted by the `91%` honest prior) degrade performance because minority thieves overlap honest households in feature space.
3. **Unsupervised detection provides a viable cold-start option:** With zero labels, tuned Isolation Forest achieves `0.2259` validation PR-AUC (`43.4%` Top-100 hits, and `68.0%` in the Top 50), proving immediate triage value before labelled audits accumulate.
4. **Verified labels remain the primary bottleneck:** The `100%`-labels Random Forest upper bound reaches `0.3203` PR-AUC (`+0.067` over `10%` RF), showing that closing the remaining gap requires verified field inspection labels rather than algorithmic post-hoc propagation.

### Key limitations

- **Tabular aggregation vs. sequence shape:** Condensing `1,035` daily readings into 13 summary features discards fine temporal phase shifts and short periodic tampering bursts (compare CNN/sequence benchmarks on raw SGCC panels [1]).
- **Single grid region & temporal drift:** SGCC covers one utility cohort (`2014–2016`), so absolute kWh thresholds (such as the `p75 >= 1.0` kWh/day vacation gate) require recalibration for Sonelgaz or other residential tariffs.
- **Residual holiday false alarms & uncalibrated tree probabilities:** While `k-NN, tuned` keeps `High`-tier false alarms on vacation-like honest meters to `4.25%` (vs `41.70%` for class-balanced RF at `0.50`), `Watchlist` alerts (`9.07%`) still double the average honest rate, and all-zero `Not scorable` meters (`6.5%` of fleet) still require routine on-site check to distinguish vacancies from total meter disconnection.

---

## 13. References

1. Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for
   Electricity-Theft Detection to Secure Smart Grids", _IEEE Transactions on Industrial Informatics_, 14(4),
   pp. 1606–1615, 2018.
2. L. Breiman, "Random Forests", _Machine Learning_, 45(1), pp. 5–32, 2001.
3. D. Yarowsky, "Unsupervised Word Sense Disambiguation Rivaling Supervised Methods", _Proceedings of ACL_,
   pp. 189–196, 1995.
4. D. Zhou, O. Bousquet, T. N. Lal, J. Weston, B. Schölkopf, "Learning with Local and Global Consistency",
   _Advances in Neural Information Processing Systems 16_, 2004.
5. F. T. Liu, K. M. Ting, Z.-H. Zhou, "Isolation Forest", _Proceedings of the IEEE International Conference on
   Data Mining_, pp. 413–422, 2008.
6. M. M. Breunig, H.-P. Kriegel, R. T. Ng, J. Sander, "LOF: Identifying Density-Based Local Outliers",
   _Proceedings of ACM SIGMOD_, pp. 93–104, 2000.
7. F. Pedregosa et al., "Scikit-learn: Machine Learning in Python", _Journal of Machine Learning Research_, 12,
   pp. 2825–2830, 2011.
