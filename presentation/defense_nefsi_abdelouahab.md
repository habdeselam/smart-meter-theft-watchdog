# Defense: Nefsi Abdelouahab's part

**What the defense asks for** (assignment, point 8): a presentation (PPTX), clean reproducible code, and the deployed application. Each of us presents our own SSL/unsupervised track; Hathout Abdeslam assembles the shared slides.

**My part, about 7 minutes:** data quality and per-customer cleaning → level & behavioral features (`lvl_*` + v2/v3 families) → Self-Training SSL & confirmation bias audit → why honest-only & 63D TreeSHAP solve feature overlap → Meter Inspector live demo. Sections 1–3 below cover the slides, Section 4 the demo, Section 5 likely jury questions, Section 6 exact numbers to know by heart.

---

## 1. Running order and timing
| # | Slide | Time |
| ---: | :--- | ---: |
| 1 | The raw SGCC data has five structural defects | 0:45 |
| 2 | Deterministic `clean()` rules decided from evidence | 1:00 |
| 3 | Before/after cleaning & 2,759 all-zero active gate | 0:30 |
| 4 | Level, volatility & full 63-feature SSL engineering | 1:00 |
| 5 | Wrapper Self-Training SSL: confirmation bias at `tau = 0.70 / 0.85` | 1:00 |
| 6 | Fixing wrapper SSL: honest-only pseudo-labels & TreeSHAP 63D signals | 1:00 |
| — | Live demo: Meter Inspector (`http://localhost:3000/inspector`) | 1:30 |
| | **Total** | **≈ 6:45** |

If time is short, tighten slides 3 and 5 by one sentence before handing over to Hathout's behavior and SSL evolution track.

---

## 2. The slides
Each slide states one clear message in the title, at most 3 concise bullets, and one clean visual or compact table.

### Slide 1: The raw SGCC data has five structural defects
- **Figure:** `report/figures/dq_05_before_cleaning.png`
- **Bullets:**
  - Dates sorted as text · `25.7%` missing readings · `17.8%` zeros · extreme spikes up to `800,003 kWh` · negative sentinel protection
  - Missingness splits into rollout waves (`18.6%` late starts) vs. interior blackout gaps (`7.2%`)
  - Thieves show more interior gaps (`12.4%` vs `7.4%`) and fewer exact zeros (`12.0%` vs `18.5%`)
- **Say:** "Before modeling, I audited every column of the 42,372-meter dataset and checked whether each defect correlates with theft. That rule guided everything: a cleaning step must repair sensor glitches without erasing real tampering clues such as outage gaps."

### Slide 2: Deterministic `clean()` rules decided from evidence
- **Figure:** `report/figures/dq_03_spike_capping.png`
- **Bullets:**
  - Interior gaps → linear interpolation · late-start edges → customer's own median · exact zeros kept
  - Extreme spikes capped via per-customer **trimmed** `mean + 3 std` excluding the top 1%
  - Strictly row-wise (`clean()`): zero dataset leakage and exact parity on single uploaded meters
- **Say:** "For extreme spikes up to 800,000 kWh, a naive `mean + 3 std` cap fails because the spike itself inflates the standard deviation. Trimming the top 1% brings that cap down cleanly to 8.1 kWh while keeping true high-load meters intact. Using the customer's own median for late starts avoids inserting fake zero cliffs at installation."

### Slide 3: Before/after cleaning & 2,759 all-zero active gate
- **Figure:** `report/figures/dq_06_before_after_cleaning.png`
- **Bullets:**
  - Output matrix: `42,372 x 1,035` aligned days, zero NaNs, zero negatives (`7.1%` interpolated, `18.6%` median-padded, `1.8%` capped)
  - `2,759` meters (`6.51%`, only `1.74%` thieves) are identically zero after cleaning → excluded via `is_active()`
  - Every SSL and unsupervised model trains and evaluates on the exact `39,613` active scorable population
- **Say:** "All 2,759 all-zero curves are indistinguishable mathematically and 98.3% honest. Our `is_active()` gate marks them `Not scorable` in the UI instead of letting models hallucinate probabilities."

### Slide 4: Level, volatility & 63-feature SSL engineering
- **Figure:** `report/figures/lvl_01_by_class.png` and `report/figures/diag_02_shap_global.png`
- **Bullets:**
  - 7 `lvl_*` v1 signals (`mean, median, std, IQR, CV, vol_7d, vol_30d`) show higher theft median usage (`8.5` vs `5.7 kWh/d`)
  - `lvl_std` alone sets our deterministic non-ML floor at `0.2527` val PR-AUC (`52.0%` Top-100)
  - v2–v3 expand to `54` per-customer signals (`raw_*`, `tmp_*`, `v3_*`) + `9` unlabelled-pool `unsup_*` features (`63D`)
- **Say:** "My `lvl_*` features pair with Hathout's `drop_*` vacation filters in v1, and we later scaled the same leakage-free per-customer architecture up to 54 behavioral features plus 9 unlabelled grid coordinates—giving 63 SSL features total."

### Slide 5: Wrapper Self-Training SSL: confirmation bias at `tau = 0.70 / 0.85`
- **Figure:** `report/figures/st_01_pseudo_labels_per_round.png`
- **Table:**

  | Wrapper Self-Training Config (13D, 5 seeds) | Val PR-AUC | `top100_hits` | Pseudo-thieves wrong |
  | :--- | :---: | ---: | ---: |
  | Bidirectional (`threshold = 0.70`) | `0.2086 ± 0.0043` | `34.8%` | `~75%` false |
  | Bidirectional (`threshold = 0.85`) | `0.2114 ± 0.0037` | `36.8%` | `~67–89%` by Round 9 |
  | **Honest-only pseudo-labels (`threshold = 0.85`)** | **`0.2493 ± 0.0025`** | **`44.8%`** | **`~2.3%` honest errors** |

- **Say:** "Inside the Self-Training SSL track, naive bidirectional pseudo-labelling hurt validation PR-AUC (`0.2114`). Auditing the hidden unlabelled ground truth proved why: because thieves and honest profiles overlap in 13 dimensions, `67%–89%` of high-confidence pseudo-thieves were actually honest meters, teaching the wrapper its own false alarms."

### Slide 6: Fixing wrapper SSL: honest-only wins v1 & 63D SHAP explains v3
- **Bullets:**
  - Filtering wrapper updates to **honest-only pseudo-labels** (`p <= 0.15`) suppressed confirmation bias, winning v1 across all 12 SSL/unsupervised candidates (`0.2527` val PR-AUC, `0.2258` Test PR-AUC, **`48.0%` Test Top-100**, `5.33x` random)
  - Moving to 63D Representation SSL + Conformal filtering solves v1's feature overlap cleanly (`0.3261` Test PR-AUC, **`69.0%` Test Top-100**)
  - Exact TreeSHAP (`diag_02_shap_global.png`) ranks `lvl_vol_30d`, `raw_longest_gap`, `lvl_std`, `raw_spike_ratio`, `tmp_autocorr_lag1`, and `unsup_pca_3` top-6
- **Say:** "Restricting pseudo-labels to the high-purity honest side preserved calibration and let `Self-Training, honest only` lead v1 on Test at 48% Top-100. Adding v2–v3 gap/step/episode descriptors and 9 unlabelled-pool features eliminated the 13D overlap—pushing Top-100 from 48% to 69%."

---

## 3. One closing sentence for my part
> "Strictly per-customer cleaning (`clean()`) and an honest audit of Self-Training confirmation bias gave us both a clean v1 SSL baseline (`48%` Test Top-100) and the 63-feature behavioral + unlabelled-pool foundation powering our live v3 Control Room (`69%` Test Top-100)."

---

## 4. Live demo: the Meter Inspector (`http://localhost:3000/inspector`) (1:30)
**Before the defense:** start both FastAPI + Next.js (`.\start_web.ps1`) and pre-load `/inspector` once so `data_store` cache is warm. Keep browser zoom at 100%.

1. **Open `/inspector`.** "This page gives dispatch engineers every piece of evidence needed before rolling a truck."
2. **Select a spiked/missing meter (`0387DD8A07E07FDA6271170F86AD9151`).**
   - Point to the grey band & dotted filled curve: "`clean()` never disguises interpolated gaps as real consumption."
   - Show the **Risk Tier**, **Mondrian Conformal prediction set**, **Tamper-onset changepoint & stolen DZD loss (`5.35 DZD/kWh`)**, and **Theft Archetype** (`Seasonal / Summer AC`, `Sustained Line Bypass`, etc.).
3. **Scroll to TreeSHAP drivers, Nearest Twins & 3-Model SSL Consensus.**
   - Show exact per-feature TreeSHAP waterfall/bars + closest `unlabelled`/`labelled` twin overlay + agreement across **Representation SSL Stacking (`v3`)**, **Graph Label Spreading SSL**, and **Isolation Forest**.
4. **Click a counterfactual slider / Tamper Lab scenario & show 1-click PDF Ticket (`app/ticket.py`) and SQLite case status (`queued -> dispatched -> confirmed_theft`).**
5. **Quick all-zero sanity check:** pick an inactive meter (`01D6177B...`): "`is_active()` locks it to `Not scorable` instead of inventing a score."

**Fallback:** If a browser hiccups, show `docs/images/meter_inspector_overview.png` and mention automated `pytest` + `TestClient` + Next.js build checks pass cleanly.

---

## 5. Likely questions and short answers
**Data and cleaning**
- **Why the median for late starts, not `0` or mean?** Filling `0` creates an artificial step-down cliff at installation date that mimics meter bypass; the mean is skewed by spikes, whereas the median is robust and leakage-free.
- **Why interpolate interior gaps?** Both endpoints around an interior outage are known; linear interpolation stays strictly inside the single customer's timeline and we preserve gap clues explicitly via `raw_missing_ratio` and `raw_longest_gap`.
- **Doesn't spike capping remove real heavy commercial consumers?** No—the trimmed threshold is computed per customer, so large users keep high thresholds (`27,180 kWh` post-cap max), while thieves and honest users are capped at balanced rates (`1.83%` vs `1.79%`).
- **Why exclude all-zero meters?** Their 1,035 daily values are identical after `clean()`; no model can rank identical zero vectors from telemetry alone, so `is_active()` isolates them for administrative vacancy checks.

**Self-Training SSL & Compliance**
- **Are any pure-supervised models left in the codebase?** Zero. Every model in `src/ssl_models.py`, `train_v2.py`–`train_v4.py`, `backend/`, and the web app uses either Semi-Supervised Learning (`Self-Training`, `Label Spreading`, `63D Representation SSL`, or `Conformal-Filtered SSL`) or Zero-Label Unsupervised Anomaly Detection (`IsolationForest`, `LOF`).
- **Why did bidirectional Self-Training degrade (`0.2114`) while honest-only reached `0.2493` / `48%` Test Top-100?** In 13D, honest outliers overlap thieves (`ROC ~0.70`), so adding confident thief pseudo-labels amplifies false alarms (confirmation bias). Honest pseudo-labels (`p <= 0.15`) have `97.7%` purity, keeping boundaries stable—which we further scaled in v3/v4 using **Conformal-Filtered SSL (`alpha=0.05`)** to add both `+1,595` Theft and `+1,200` Honest pseudo-labels with `0.0072–0.0127` ECE!

---

## 6. Numbers to know by heart
| Item | Exact Verified Value |
| :--- | :--- |
| Dataset size | `42,372` raw meters · `1,034` reading days (`1,035` reindexed) · `3,615` thieves (`8.53%`) |
| Missing & zeros | `25.7%` missing (`18.6%` late start + `7.2%` gap) · `17.8%` zeros · thieves gap `12.4%` vs `7.4%` |
| Spike repair | Max `800,003 kWh` repaired via trimmed `mean + 3 std` (excluding top 1%; `1.82%` cells capped) |
| Active gate | `2,759` all-zero meters excluded (`1.74%` thieves) → `39,613` active scorable meters |
| Feature floor | `lvl_std` alone = `0.2527` val PR-AUC, `52.0%` Top-100 |
| Bidirectional Self-Training | `tau=0.70`: `0.2086 ± 0.0043` · `tau=0.85`: `0.2114 ± 0.0037` (`67–89%` wrong pseudo-thieves) |
| **v1 SSL Winner (`Self-Training, honest only`)** | **Val `0.2493 ± 0.0025` (`0.2527` seed 42, `46.0%` T100) · Test `0.2258` PR-AUC, `48.0%` T100 (`5.33x`)** |
| **Live v3 Cutoffs & Coverage** | `Low < 0.1314`, `Watchlist [0.1314, 0.3212)`, `High >= 0.3212` · Top SHAP: `lvl_vol_30d`, `raw_longest_gap`, `lvl_std` |
