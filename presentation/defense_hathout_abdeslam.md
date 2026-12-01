# Defense: Hathout Abdeslam's part

**What the defense asks for** (assignment, point 8): a presentation (PPTX), the code (Jupyter), and the deployed
application. Each of us presents our own work; I also assemble and upload the shared slides.

**My part, about 7–8 minutes:** motivation → behaviour analysis ("vacation vs. bypass") → leakage-free split & metrics →
six `drop_` features → k-NN baseline → Label Spreading & why it fails → 100%-labels upper bound → live demo (Home &
Batch Ranking). Sections 1–3 below are the slides, section 4 the demo, section 5 likely jury questions, section 6 the
numbers to know by heart.

---

## 1. Running order and timing
| # | Slide | Time |
| ---: | :--- | ---: |
| 1 | Why electricity theft needs AI-guided audits | 0:45 |
| 2 | Behaviour analysis: the "vacation vs. bypass" trap | 0:50 |
| 3 | Leakage-free split, active filter & metrics (`make_split()`, `evaluate()`) | 0:45 |
| 4 | Six drop, recovery & seasonality features (the vacation filter) | 0:45 |
| 5 | k-NN baseline: `PowerTransformer` + `k=150` beats `lvl_std` and RF | 1:00 |
| 6 | Label Spreading: graph diffusion underperforms k-NN | 0:50 |
| 7 | Why: majority-class dilution on a 9%-thief overlapping graph | 0:45 |
| 8 | 100%-labels upper bound: how much verified audits are worth | 0:45 |
| — | Live demo: Home page & Batch Ranking (`streamlit run app/app.py`) | 1:30 |
| | **Total** | **≈ 7:55** |

If time is short, merge slides 6 and 7 into one slide, and cut slide 1 to two sentences before Nefsi starts data quality.

---

## 2. The slides
Each slide: a title that states the message, at most 3 bullets, one figure (or compact table). What to say goes in the speaker notes.

### Slide 1: Why electricity theft needs AI-guided audits
- **Bullets:**
  - Unmetered bypasses overload neighborhood transformers (summer blackouts), create fire/electrocution risks, and cause *sous-tension* for honest subscribers
  - Utilities verify ~10% of meters via costly field audits; random visits catch <9% thieves (8.53% in SGCC)
  - Goal: exploit the ~90% unlabelled meter streams without falsely accusing traveling households
- **Say:** "In networks like Sonelgaz, electricity theft isn't just lost revenue—illegal bypasses overload transformers in summer heatwaves and remove circuit breakers. Physical door-to-door audits are expensive and find under 9% thieves by chance. Since utilities only inspect about 10% of meters, we frame theft detection as a semi-supervised ranking problem using the 90% unlabelled meters—while making sure we don't flag honest customers who simply go on vacation."

### Slide 2: Behaviour analysis: the "vacation vs. bypass" trap
- **Figure:** `report/figures/behaviour_01_examples_4_profiles.png`
- **Bullets:**
  - Thieves consume more (median 8.43 vs 5.30 kWh/day) and vary more (CV 0.657 vs 0.508) on the 33,897 non-test meters
  - All-zero meters are 98.3% honest (1,661 honest vs 29 thieves): empty homes are not bypasses
  - Honest drops are short (median 4 days) and recover; bypasses stay low (median 15 days, 73+ at 75th pct)
- **Say:** "Before writing features, I analysed the 33,897 non-test meters with the 20% test set locked. Two things stand out: thieves use more electricity overall, and empty all-zero meters are 98% honest. Most importantly, honest households dip during a short holiday and bounce back, whereas a bypass drops and stays low."

### Slide 3: Leakage-free split, active filter & metrics
- **Figure:** `report/data_split_architecture.png`
- **Bullets:**
  - `make_split(seed=42)`: stratified 20% `test` (locked) · 10% `val` · 70% train split 10% `labelled` / 90% `unlabelled` (`-1`)
  - Active filter (`is_active()`): excludes 2,759 identical all-zero meters across every model
  - `evaluate()`: **PR-AUC** (main metric, random 0.090), **Top-100 hit rate**, **F1** (val threshold), **ROC-AUC** (never accuracy)
- **Say:** "Every team member uses my `make_split()` and `evaluate()` unchanged. Accuracy is useless at 91.5% honest customers, so we rank meters by PR-AUC and Top-100 audit hit rate—the exact share of real thieves an inspector finds in 100 visits. And every model trains and scores on the same active meters."

### Slide 4: Six drop, recovery & seasonality features (the vacation filter)
- **Figure:** `report/figures/features_01_distributions.png`
- **Bullets:**
  - `drop_longest_low_run`, `drop_recovery_index` (post/pre 60d ratio), `drop_low_day_ratio`, `drop_zero_ratio`, `drop_summer_winter_ratio`, `drop_regime_shift`
  - Gated by `p75 >= 1.0 kWh` so vacant homes never trigger false low-day streaks
  - Runs in 1.33s on 33,897 meters, low collinearity, identical single-meter vs batch output
- **Say:** "I turned those behaviours into six `drop_` features. The core is the vacation filter: `drop_longest_low_run` measures the longest dip, and `drop_recovery_index` checks whether consumption returns to normal afterwards. Removing these six features costs 0.018 PR-AUC—about 6 standard deviations."

### Slide 5: k-NN baseline: `PowerTransformer` + `k=150` beats `lvl_std` and RF
- **Figure:** `report/figures/knn_01_tuning_curve.png`
- **Table:**

  | Model | PR-AUC | `top100_hits` | ROC-AUC |
  | :--- | :---: | ---: | :---: |
  | `lvl_std` alone (reference) | 0.2527 | 0.520 | 0.6894 |
  | k-NN default (`StandardScaler, k=5, uniform`) | 0.1521 | 0.310 | 0.5710 |
  | **k-NN tuned (`PowerTransformer, k=150, distance`)** | **0.2678** | **0.580** | **0.7070** |

- **Say:** "k-NN is my 10%-label baseline. Unscaled features fail because `drop_longest_low_run` reaches 1,000 while ratios sit between 0 and 1. Applying a Yeo-Johnson `PowerTransformer` inside the pipeline and smoothing over 150 distance-weighted neighbours eliminates discrete score ties and lifts PR-AUC to 0.2678—58 thieves in the top 100, beating both `lvl_std` and the tuned Random Forest."

### Slide 6: Label Spreading: graph diffusion underperforms k-NN
- **Figure:** `report/figures/ls_01_grid_heatmap.png`
- **Table:**

  | Model | Settings | PR-AUC | `top100_hits` |
  | :--- | :--- | :---: | ---: |
  | Supervised k-NN (tuned) | `PowerTransformer, k=150, distance` | **0.2678** | **0.580** |
  | Label Spreading (best roadmap) | `PowerTransformer, k=20, α=0.8` | 0.1943 | 0.340 |
  | Label Spreading (`StandardScaler`) | `StandardScaler, k=30, α=0.5` | 0.1510 | 0.310 |
  | Label Spreading (extended `k`) | `PowerTransformer, k=100, α=0.5` | 0.2338 | 0.430 |

- **Say:** "Next I added the 24,988 unlabelled meters using Label Spreading over the roadmap grid `k = 10, 20, 30` and `α = 0.2, 0.5, 0.8`. Convergence required `max_iter=200`. Just like Self-Training, Label Spreading could not beat its supervised baseline: the best roadmap cell reached 0.1943, and even extending the graph to `k=100` only reached 0.2338."

### Slide 7: Why: majority-class dilution on a 9%-thief overlapping graph
- **Figure:** `report/figures/ls_02_transduction_analysis.png`
- **Bullets:**
  - Only 250 of 27,704 graph nodes (0.9%) start labelled `1`, against 2,466 honest and 24,988 unlabelled
  - Repeated Laplacian diffusion pulls unlabelled scores down toward `~0.08` (74–78% of pseudo-thieves at `k=20` are false alarms)
  - Honest and thief meters overlap in 13D space (`ROC-AUC ~0.70`), breaking the well-separated cluster assumption
- **Say:** "Auditing the 24,988 unlabelled nodes explains why. Only 0.9% of the graph starts with a theft label, and thieves overlap with honest customers in feature space. So graph diffusion washes the minority signal down toward the 91% honest prior—74% of its pseudo-thieves at `α=0.5` were actually honest."

### Slide 8: 100%-labels upper bound: how much verified audits are worth
- **Figure:** `report/figures/rf100_01_learning_curve.png`
- **Table:**

  | Random Forest (`300` trees) | PR-AUC (5 seeds) | `top100_hits` | ROC-AUC |
  | :--- | :---: | ---: | :---: |
  | 10% labels, tuned (`leaf=50`) | 0.2528 ± 0.0033 | 0.454 | 0.7062 |
  | 100% labels, Day 6 (`leaf=50`) | 0.3027 ± 0.0013 | 0.588 | 0.7451 |
  | **100% labels, tuned (`leaf=10`)** | **0.3203 ± 0.0030** | 0.564 | **0.7494** |

- **Say:** "Finally, I trained Random Forest on 100% of the training labels—2,493 thieves instead of 250—as an upper-bound experiment. PR-AUC jumps from 0.253 to 0.320. That +0.067 gap quantifies the true cost of label scarcity and shows why neither semi-supervised method could replace real field audits here."

---

## 3. One closing sentence for my part
> "Scaling skewed drop-and-level features with `PowerTransformer` makes a simple `k=150` distance k-NN our strongest 10%-label detector (0.268 PR-AUC, 58% Top-100 hits), while both Label Spreading and the 100%-labels upper bound prove quantitatively why semi-supervised graph diffusion loses to majority dilution on overlapping meter profiles."

---

## 4. Live demo: Home page & Batch Ranking (1:30)
**Before the defense:** run `streamlit run app/app.py` once so `data.csv` and `features.csv` warm up in Streamlit cache. Keep zoom at 100%.

1. **Start on the Home page (`app/app.py`).**
   - Point to the 4 KPI cards (`42,372` meters, `8.53%` theft rate, `13` features, live `predict()` status) and the **dynamic validation leaderboard** read directly from `report/results/student_*_val.csv`.
   - Click **Open Batch Ranking**.
2. **Batch Ranking (`app/pages/2_Batch_Ranking.py`).**
   - Show the sidebar scope: it defaults to **Validation set (`val`)**—never touching `test`—and supports 500/2,000/all meters or a custom CSV upload.
   - **If `predict()` is connected (post-Day 8):** show **Top-100 hit rate**, **Budget K** slider lift over random checks, the **Audit lift** curve, and the sorted priority queue with CSV export. Pick the #1 flagged meter and click **Open Meter Inspector** to hand off to Nefsi's single-meter audit view.
   - **If `predict()` is not connected yet:** point to the gray **Not connected** badge and descriptive preview table: "We never show placeholder scores; scoring activates automatically once Day 8 locks in `src/predict.py`."

**If something fails live:** use the validation figures in `report/figures/` (`day8_01_model_comparison.png`, `knn_01_tuning_curve.png`) and mention that all pages are covered by `AppTest` and headless server checks.

---

## 5. Likely questions and short answers
**Split, evaluation & tie-inflation**
- **How do you prevent test-set leakage?** `make_split(seed=42)` locks away 20% `test` at the start; EDA (`01b`), feature checks (`02`), hyperparameter grids (`04b`, `05b`, `06b`), scalers, and F1 thresholds only ever see `labelled`/`unlabelled`/`val`. Even Batch Ranking defaults to `val`.
- **Why did `uniform` k-NN have a higher PR-AUC than `average_precision_score` at `k=5`?** With `weights='uniform'`, probabilities can only take `k + 1` discrete values (6 values at `k=5`), creating ties across which trapezoidal PR-AUC linearly interpolates (`+0.029` to `+0.037` inflation). Switching to `weights='distance'` produces continuous scores (`3,995` unique values) and eliminates tie inflation (`tie_gap = -0.0018` at `k=150`).
- **Why is `F1 @ 0.5` zero for `k=150` k-NN?** Because only 9.2% of training meters are thieves, averaging over 150 neighbours keeps nearly all probabilities near `0.09`, well below `0.5`. Choosing the F1 threshold on `val` (`0.1448`) yields `F1 = 0.3034` (`precision = 0.369`, `recall = 0.258`).

**Models & features**
- **Why did `PowerTransformer` help k-NN and Label Spreading so much?** Consumption means, IQRs, and low-use streaks span orders of magnitude and are heavily right-skewed. Yeo-Johnson transformation makes Euclidean distances balanced across all 13 features and eliminates the `4 NaN` isolated validation nodes seen with `StandardScaler` at `k=10`.
- **Why did Label Spreading do worse than plain k-NN?** Two reasons: (1) severe imbalance (`0.9%` positive seeds across 27,704 graph nodes) causes honest mass to flood the graph during normalised propagation; (2) thieves and honest customers overlap in 13D space, violating the cluster assumption.
- **Why did `min_samples_leaf` drop from `50` (10% RF) to `10` (100% RF)?** With 10× more verified thieves (`2,493` vs `250`), trees have enough positive examples per leaf to split finer without overfitting.
- **What is the point of the 100%-labels RF if it cannot be deployed?** It is marked `experiment` in `student_b_rf_100pct_val.csv` so `09_model_comparison.ipynb` excludes it from winning; its job is to measure the upper bound (`0.320` vs `0.253`) of how much label scarcity costs.

**App & engineering**
- **How will the app switch if another model wins on Day 8?** Both `Meter Inspector` and `Batch Ranking` call only `src.predict.predict()` (which wraps cleaning, feature building, and the saved scaler+model `Pipeline`), so neither page changes regardless of which model wins.

---

## 6. Numbers to know by heart
| | |
| :--- | :--- |
| Non-test EDA pool | 33,897 meters (31,005 honest · 2,892 thieves = 8.53% · 8,475 test locked) |
| Thieves vs honest (EDA) | Usage 8.43 vs 5.30 kWh/day · CV 0.657 vs 0.508 · longest low run 15 vs 4 days |
| All-zero meters | 98.3% honest (1,661 honest vs 29 thieves in EDA) · 2,759 inactive excluded total |
| Active split counts | 2,716 labelled (250 thieves) · 24,988 unlabelled · 3,995 val (361 thieves, rand 0.0904) |
| `k-NN, default` (`k=5, uniform`) | PR-AUC 0.1521 (`AP 0.1230`) · `top100_hits` 0.310 · ROC-AUC 0.5710 |
| **`k-NN, tuned`** (`PowerTransformer, k=150, distance`) | **PR-AUC 0.2678** (`AP 0.2696`) · **`top100_hits` 0.580** · ROC-AUC 0.7070 · val thr `0.1448` (`F1 0.3034`) |
| Label Spreading roadmap best | `PowerTransformer, k=20, α=0.8`: PR-AUC 0.1943 · `top100_hits` 0.340 · ROC-AUC 0.6652 |
| Label Spreading extended-`k` | `PowerTransformer, k=100, α=0.5`: PR-AUC 0.2338 · `top100_hits` 0.430 · ROC-AUC 0.6753 |
| Label Spreading pseudo-thieves (`k=20`) | 78% / 74% / 62% wrong at `α = 0.2 / 0.5 / 0.8`; mean unlabelled `p` = 0.076–0.080 |
| RF 100%-labels upper bound | `leaf=10`: PR-AUC 0.3203 ± 0.0030 · `top100_hits` 0.564 · ROC-AUC 0.7494 (`+0.067` over 10% RF) |
