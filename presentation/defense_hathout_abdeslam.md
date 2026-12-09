# Defense: Hathout Abdeslam's part

**What the defense asks for** (assignment, point 8): a presentation (PPTX), clean reproducible code, and the deployed application. Each teammate presents their own SSL/unsupervised track, and I also assemble the shared presentation and lead the v2–v4 SSL evolution into our live Control Room.

**My part, about 7–8 minutes:** business motivation → behavior analysis ("vacation vs. bypass") → leakage-free SSL split & metrics → 6 `drop_*` vacation-filter features → Graph Label Spreading SSL & why 13D diffusion dilutes → how 63D Representation SSL + Conformal SSL (`v3_stacking_63feat`) jumps to `69%` Test Top-100 → live Next.js / Streamlit demo (Overview & Batch Queue).

---

## 1. Running order and timing
| # | Slide | Time |
| ---: | :--- | ---: |
| 1 | Why electricity theft needs SSL-guided audits | 0:45 |
| 2 | Behavior analysis: the "vacation vs. bypass" trap | 0:50 |
| 3 | Leakage-free 10%/90% SSL split, active filter & metrics | 0:45 |
| 4 | Six drop, recovery & seasonality features (vacation filter) | 0:45 |
| 5 | Graph Label Spreading SSL: `k x alpha` sweep & prior dilution | 1:00 |
| 6 | Solving overlap: v2–v4 Representation & Conformal SSL (`v3_stacking_63feat`) | 1:15 |
| — | Live demo: Grid Overview, Methodology & Batch Queue (`:3000`) | 1:30 |
| | **Total** | **≈ 6:50** |

If time runs tight, compress Slide 1 into two crisp domain points before handing to Kebouchi Imad's unsupervised cold-start and ROI track.

---

## 2. The slides
Each slide carries one headline takeaway, max 3 bullets, and one clean figure or table.

### Slide 1: Why electricity theft needs SSL-guided audits
- **Bullets:**
  - Unmetered bypasses overload summer MV/LV transformers, eliminate circuit protection, and degrade subscriber voltage (*sous-tension*)
  - Only `~10%` of meters have costly field audit labels (`8.53%` natural theft rate); random checks return `-65.3%` net ROI (`26%` breakeven)
  - Strictly complying with project rules: **100% Semi-Supervised & Unsupervised** learning over the `90%` unlabelled fleet, zero pure-supervised models
- **Say:** "Random field visits lose money because theft affects under 9% of meters, while each truck roll costs far too much below a 26% hit rate. Under the project rules, utilities cannot assume abundant supervised labels anyway—so our entire pipeline learns strictly from 10% verified meters plus 90% unlabelled telemetry using semi-supervised and unsupervised methods."

### Slide 2: Behavior analysis: the "vacation vs. bypass" trap
- **Figure:** `report/figures/behaviour_01_examples_4_profiles.png`
- **Bullets:**
  - On the `33,897` non-test pool (`test` locked), thieves show higher daily usage (`8.43` vs `5.30 kWh`) and volatility (`CV 0.657` vs `0.508`, $p < 10^{-30}$)
  - Identical all-zero curves are `98.3%` honest empty properties (`1,661` honest vs `29` thieves)
  - Honest vacations dip briefly (`4d` median) and rebound to `1.0`, whereas bypasses sustain drops (`15d+`, `p75 = 73d`) or toggle erratically
- **Say:** "Analyzing the 33,897 non-test meters with `test` sealed exposed our central domain trap: innocent vacations also cause sharp consumption drops, so naive low-usage alarms punish travelers unless we track recovery after the dip."

### Slide 3: Leakage-free 10%/90% SSL split, active filter & metrics
- **Figure:** `report/data_split_architecture.png`
- **Bullets:**
  - `make_split(seed=42)` freezes 4 stratified `~9%` theft cohorts: `2,716` `labelled` (10%), `24,988` `unlabelled` (`-1`, 90%), `3,995` `val`, `7,914` sealed `test`
  - `is_active()` gates out `2,759` identically zero meters so every model evaluates on the same `39,613` scorable meters
  - Selection excludes accuracy (`91.5%`) and optimizes **PR-AUC / step `AP`** (5-fold CV OOF AP in v2–v4), **Top-100 hits**, **ECE**, and **`VacFA@High`**
- **Say:** "Every team member uses identical split boundaries and metrics. We guard against discrete score ties using step-function Average Precision (`AP`), optimize 5-fold CV OOF AP on `labelled`, verify calibration on `val`, and touch `test` exactly once per winning generation."

### Slide 4: Six drop, recovery & seasonality features (vacation filter)
- **Figure:** `report/figures/features_02_correlation_matrix.png`
- **Bullets:**
  - `drop_longest_low_run`, `drop_recovery_index` (`60d post/pre`), `drop_low_day_ratio`, `drop_zero_ratio`, `drop_summer_winter_ratio`, `drop_regime_shift`
  - Gated on `P75 >= 1.0 kWh` so low-baseline empty apartments never trigger fake low-usage runs
  - Pair cleanly with Nefsi's 7 `lvl_*` features in v1, running identically on single meters and full batches
- **Say:** "`drop_recovery_index` measures whether consumption rebounds to `~1.0` after a trough—separating vacations from persistent bypasses (`< 0.35`)."

### Slide 5: Graph Label Spreading SSL: `k x alpha` sweep & prior dilution
- **Figure:** `report/figures/ls_01_grid_heatmap.png` and `report/figures/ls_02_transduction_analysis.png`
- **Table:**

  | Graph SSL Configuration (13D) | Val PR-AUC | `top100_hits` | ROC-AUC |
  | :--- | :---: | ---: | :---: |
  | Label Spreading (`StandardScaler, k=30, alpha=0.5`) | `0.1510` | `31.0%` | `0.6131` |
  | Label Spreading (`PowerTransformer, k=20, alpha=0.8`) | `0.1943` | `34.0%` | `0.6652` |
  | **Label Spreading extended (`PowerTransformer, k=100, alpha=0.5`)** | **`0.2338`** | **`43.0%`** | **`0.6753`** |

- **Say:** "Next, I propagated labels across all 27,704 active training meters via Label Spreading ($F(t+1) = \alpha S F(t) + (1-\alpha)Y$). Yeo-Johnson scaling (`PowerTransformer`) plus extending neighborhoods from `k=20` to `k=100` lifted PR-AUC from `0.1943` to `0.2338`. However, auditing `ls_02` proved why graph diffusion hits a ceiling in 13D: only 250 nodes (0.90%) start positive, so normalized Laplacian diffusion dilutes scores toward the 91% honest prior."

### Slide 6: Solving overlap: v2–v4 SSL evolution to `v3_stacking_63feat`
- **Figure:** `report/figures/diag_01_cv_calibration.png` and `report/figures/day8_01_model_comparison.png`
- **Table:**

  | Generation & Champion | SSL Paradigm | Features | CV OOF AP | Test PR-AUC | Test Top-100 |
  | :--- | :--- | :---: | :---: | :---: | :---: |
  | v1: `Self-Training, honest only` | Wrapper SSL | 13 | — | `0.2258` | `48.0%` (`5.33x`) |
  | v2: `v2_logreg_45feat` | Representation SSL | 45 (`36+9`) | `0.2496` | `0.2714` | `56.0%` (`6.22x`) |
  | **v3 LIVE: `v3_stacking_63feat`** | **5-Model Rep. SSL Stack** | **63 (`54+9`)** | **`0.2527`** | **`0.3261`** | **`69.0%` (`7.66x`)** |
  | v3 alt: `v3_conformal_ssl_stack` | Conformal SSL (`+1595T/+1200H`) | 63 | `0.2492` | `0.3392` Val AP | `ECE 0.0127` |
  | v4 gate: `v4_conformal_ssl_stack` | Conformal + MiniROCKET | 1,076 | `0.2566` | `0.3316` Val AP | Held at gate |

- **Say:** "Instead of forcing noisy pseudo-labels directly in overlapping 13D space, we extracted 9 unsupervised coordinates (`unsup_*`: Isolation Forest score, PCA reconstruction & components, K-Means distances, and 30-NN density) strictly on the 24,988 unlabelled meters and paired them with 54 behavioral features into a **63D Representation SSL pipeline**, plus Conformal-Filtered SSL (`alpha = 0.05`). Across 39 benchmarked SSL & unsupervised models, `v3_stacking_63feat` ranked #1 on 5-fold CV OOF AP (`0.2527`) and jumped on the sealed test set to **`0.3261` PR-AUC, `0.7680` ROC-AUC, and `69.0%` Top-100 (`7.66x` random)**—while v4 challengers that missed either side of the strict CV + Val dual gate stayed cleanly quarantined."

---

## 3. One closing sentence for my part
> "Combining domain drop-recovery filters (`drop_*`), Graph Label Spreading analysis, and unlabelled-pool Representation + Conformal SSL lifted theft precision from `48%` (v1) to `69%` Top-100 (`7.66x` random checks) on the untouched `7,914`-meter test holdout with zero pure-supervised models."

---

## 4. Live demo: Overview, Methodology & Batch Queue (1:30)
**Before the defense:** verify `.\start_web.ps1` is serving Next.js (`:3000`) and FastAPI (`:8000`) and click through `/`, `/methodology`, and `/queue` once. Keep zoom at 100%.

1. **Grid Overview (`/`):** Point to the live `v3_stacking_63feat` champion KPIs (`0.3261` Test PR-AUC, `69.0%` Top-100, `3.30%` VacFA@High, `+165.8%` net ROI), `39`-model SSL/Unsupervised badge, and generation progression chart.
2. **Methodology & 39-Model Lab (`/methodology`, `/models`):** Show the leakage-free 10%/90% split diagram, 63-feature catalog (`54` behavioral + `9` unlabelled `unsup_*`), and 4 evaluated SSL/unsupervised mechanisms + PSI drift monitor.
3. **Batch Queue (`/queue`):** Score the `val` fleet (or custom upload), point to live **Budget-K lift**, **Sonelgaz DZD ROI curve** (`breakeven 26%` vs `69%` achieved), export CSV/Excel, and jump straight into `/inspector` for Kebouchi's operational handoff!

---

## 5. Likely questions and short answers
- **How did you comply with the zero-supervised-learning rule while deploying Gradient Boosting / Stacking in v3?**
  Every estimator in `v2`–`v4` (`src/ssl_models.py`, `train_v2.py`–`train_v4.py`) is semi-supervised (`Representation SSL` consuming the 9 `unsup_*` features fit on the `24,988` unlabelled meters, `Conformal-Filtered SSL` injecting `+1,595` Theft / `+1,200` Honest pseudo-labels, `Self-Training`, or `Label Spreading`) or zero-label Unsupervised (`Isolation Forest`, `LOF`). Pure supervised baselines (`RF`, `k-NN`, `RF 100%`) and Active Learning were completely removed from training, evaluation, API, and UI.
- **Why did `PowerTransformer` help Label Spreading (`0.1510 -> 0.2338`)?**
  Consumption variances and low-day streak lengths span orders of magnitude; Yeo-Johnson power transforms symmetrize RBF affinity distances across all graph edges and eliminate disconnected components.
- **Why did `v3_stacking_63feat` stay live instead of `v4_conformal_ssl_stack`?**
  Our pre-registered dual promotion gate required beating `v3_stacking_63feat` on **both** 5-fold CV OOF AP (`0.2527`) and Validation AP (`0.3386`). `v4_conformal_ssl_stack` slightly topped CV OOF (`0.2566`) and halved ECE (`0.0110`), while `v4_bagged_stack_77feat_rocket` slightly topped Val AP (`0.3399`), so neither won both metrics simultaneously and `test` stayed sealed.
- **Does `v3_stacking_63feat` depend meaningfully on the `24,988` unlabelled meters?**
  Yes! TreeSHAP over all 63 features ranks `unsup_pca_3` `#6` overall, `unsup_knn30_dist` `#15`, and `unsup_iforest_score` `#17`, directly powering prediction shifts alongside `v3_*` and `lvl_*` signals.

---

## 6. Numbers to know by heart
| Item | Exact Verified Value |
| :--- | :--- |
| Non-test EDA pool | `33,897` meters (`31,005` honest · `2,892` thieves = `8.53%` · `8,475` test sealed) |
| Active split counts | `2,716` labelled (`250` thieves, `9.20%`) · `24,988` unlabelled · `3,995` val (`361` thieves) · `7,914` test (`713` thieves) |
| Label Spreading extended `k` | `PowerTransformer, k=100, alpha=0.5`: `0.2338` val PR-AUC · `43.0%` Top-100 · `0.6753` ROC-AUC |
| Total models benchmarked | **39 SSL & Unsupervised models** (`12` v1 + `7` v2 + `13` v3 + `7` v4) |
| v1 SSL Winner (`Self-Training, honest only`) | Test `0.2258` PR-AUC · `48.0%` Top-100 (`5.33x`) · `0.7089` ROC-AUC |
| v2 SSL Winner (`v2_logreg_45feat`, 45D) | CV OOF `0.2496` · Val AP `0.3048` · Test `0.2714` PR-AUC · `56.0%` Top-100 (`6.22x`) · `0.0026` ECE |
| **Live v3 (`v3_stacking_63feat`, 63D)** | **CV OOF `0.2527` · Val AP `0.3386` (`62%` T100) · Test `0.3261` PR (`0.3273` AP) · `69.0%` T100 (`7.66x`) · `0.7680` ROC · `3.30%` VacFA@High** |
| Paired bootstrap superiority (`B=2,000`) | Beats IF (`ΔAP=+0.1172, Holm p=.002`), Graph SSL (`+0.0849, p=.002`), Self-Training (`+0.0257, p=.035`) |
