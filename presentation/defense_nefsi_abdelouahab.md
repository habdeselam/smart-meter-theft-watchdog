# Defense: Nefsi Abdelouahab's part

**What the defense asks for** (assignment, point 8): a presentation (PPTX), the code (Jupyter) and the deployed
application. Each of us presents our own work; Hathout Abdeslam assembles the slides.

**My part, about 7 minutes:** data quality and cleaning → level features → Random Forest → Self-Training →
features comparison → the meter inspector (live demo). Sections 1–3 below are the slides, section 4 the demo,
section 5 the likely questions, section 6 the numbers to know by heart.

---

## 1. Running order and timing
| # | Slide | Time |
| ---: | :--- | ---: |
| 1 | The raw data has five problems | 0:45 |
| 2 | Cleaning rules, decided from evidence | 1:00 |
| 3 | Before and after | 0:30 |
| 4 | Level and volatility features | 0:45 |
| 5 | Random Forest baseline: only as good as one feature | 1:00 |
| 6 | Self-Training makes it worse | 1:00 |
| 7 | Why: the model teaches itself its mistakes | 0:45 |
| 8 | Features comparison | 0:30 |
| — | Live demo: meter inspector | 1:30 |
| | **Total** | **≈ 7:45** |

If time is short, merge slides 6 and 7, and cut slide 8 to one sentence.

---

## 2. The slides
Each slide: a title that states the message, at most 3 bullets, one figure. What to say goes in the speaker notes.

### Slide 1: The raw data has five problems
- **Figure:** `report/figures/dq_05_before_cleaning.png`
- **Bullets:**
  - Dates sorted as text · 25.7% of readings missing · 17.8% zeros · spikes up to 800,003 kWh · (no negatives, but uploads may have some)
  - Missing data is two different things: late starts (18.6%) and real gaps (7.2%)
  - Thieves have more gaps (12.4% vs 7.4%) and fewer zeros (12% vs 18.5%)
- **Say:** "Before any model, I measured each problem, and I checked whether it differs between thieves and honest
  customers. That matters: a cleaning rule must never erase a theft signal. For example, thieves have more gaps,
  so missing data is itself a clue."

### Slide 2: Cleaning rules, decided from evidence
- **Figure:** `report/figures/dq_03_spike_capping.png`
- **Bullets:**
  - Real gaps → linear interpolation · late starts → the customer's own median · zeros kept
  - Spikes: a cap at the customer's **robust** mean + 3·std (statistics without the top 1%)
  - Every rule uses only the customer's own readings → no leakage, and it works on one uploaded meter
- **Say:** "The interesting one is spikes. A normal mean + 2 std cap fails exactly where it is needed: the spike
  inflates the std, and the worst customer is only capped at 56,889 kWh. Computing the statistics without the
  top 1% brings him to 8.1 kWh, and thieves and honest customers are capped equally, so no theft signal is lost.
  For late starts I chose the median and not 0, because 0 would create a fake drop at the installation date,
  which is exactly what a theft model learns."

### Slide 3: Before and after
- **Figure:** `report/figures/dq_06_before_after_cleaning.png`
- **Bullets:**
  - 42,372 × 1,035 days, no missing, no negative · 7.1% interpolated, 18.6% median, 1.8% capped
  - 2,759 meters are all zeros after cleaning → excluded from every model (`is_active()`)
- **Say:** "Left before, right after, one customer per problem. One detail: 2,759 meters are all zeros after
  cleaning. Their rows are identical, so no model can separate them. We agreed to train and evaluate every
  model on active meters only, so all scores are on the same population."

### Slide 4: Level and volatility features
- **Figure:** `report/figures/lvl_01_by_class.png`
- **Bullets:**
  - 7 features: mean, median, std, IQR, CV, 7-day jitter, 30-day swings
  - Thieves consume more (8.5 vs 5.7 kWh/day) and vary more (std 4.9 vs 2.6)
  - Best alone: `lvl_std` and `lvl_vol_30d` (PR-AUC 0.24, random 0.09)
- **Say:** "My features describe how much and how steadily a customer consumes. Hathout's describe drops and
  recoveries. Together they make the 13 shared features every model uses."

### Slide 5: Random Forest baseline: only as good as one feature
- **Figure:** `report/figures/rf_01_pr_curve.png`
- **Table:**

  | Model | PR-AUC |
  | :--- | :--- |
  | `lvl_std` alone | 0.253 |
  | Random Forest, default | 0.211 ± 0.003 |
  | **Random Forest, tuned** (leaf 50) | **0.253 ± 0.003** |
- **Say:** "The default forest overfits: with 250 labelled thieves, fully grown trees memorise. Bigger leaves fix
  it, but the tuned forest only reaches the level of one single feature. That's the honest baseline: with 10% of
  the labels, the forest can't combine the features better. The question is then: can the 90% unlabelled meters
  help?"

### Slide 6: Self-Training makes it worse
- **Figure:** none, or the table only
- **Table:**

  | Threshold | PR-AUC | Pseudo-thieves wrong |
  | :--- | :--- | ---: |
  | baseline | 0.253 | – |
  | 0.70 | 0.209 | 75% |
  | 0.85 | 0.211 | 70% |
  | 0.95 | 0.253 | adds nothing |
- **Say:** "Same forest inside Self-Training, three thresholds, five seeds each. At 0.70 and 0.85 it gets clearly
  worse. At 0.95 nothing is ever confident enough, so it is just the baseline. And because the unlabelled labels
  were hidden, not missing, I could measure the pseudo-labels: three quarters of the meters it labels thief are
  honest."

### Slide 7: Why: the model teaches itself its mistakes
- **Figure:** `report/figures/st_01_pseudo_labels_per_round.png`
- **Bullets:**
  - Its most confident band (0.70–0.85) is only 33% thieves
  - From round 3 it trusts its own labels: up to 89% wrong in a round (confirmation bias)
  - Clean honest-only pseudo-labels: 0.249, no gain either
- **Say:** "Rounds 1 and 2 are fine, only honest customers. From round 3 the forest is retrained on its own labels,
  becomes over-confident, and the red grows. That is confirmation bias. I also tried keeping only the reliable
  side, honest pseudo-labels: they are clean, 2.3% errors, but they bring nothing, because they are the easy
  customers. Conclusion: Self-Training only helps when the first model is right when it's confident; here it is
  right one time in three."

### Slide 8: Features comparison
- **Table:**

  | Features | PR-AUC |
  | :--- | :--- |
  | level only (mine) | 0.235 |
  | drop only (Hathout's) | 0.142 |
  | **all 13** | **0.253** |
  | 13 + `miss_gap_ratio` | 0.250 |
- **Say:** "Removing Hathout's features costs 0.018, about six standard deviations: the two families are
  complementary. And the extra missing-data feature brings nothing inside the model, so the table stays at 13."

---

## 3. One closing sentence for my part
> "With 10% of the labels, a well-tuned forest matches the best single feature, and Self-Training cannot improve
> it here, because its confident predictions about thieves are mostly wrong. Measuring the pseudo-labels against
> the hidden labels is what let us explain why, instead of just reporting a lower score."

---

## 4. Live demo: the meter inspector (1:30)
**Before the defense:** run `streamlit run app/pages/1_Meter_Inspector.py` and search one meter once, so
`data.csv` is already loaded (the first load takes a few seconds). Keep the browser at 100% zoom.

1. **Open the page.** "The inspector is for one audit decision: is this meter worth a visit, and can I trust its
   data?"
2. **Click "Capped spikes"** (`0387DD8A…`).
   - Point at the grey band: "380 days with no reading. The dotted line is what `clean()` filled in. We never let
     a filled period look like real consumption."
   - Hover an orange ×: "the raw reading, and the value it was capped to."
   - Scroll to the heatmap: "the whole of 2015 is grey."
3. **Click "Long low-use run"** (`36900671…`).
   - The orange band: "285 days below a quarter of its usual level."
   - The observation: "consumption is 6.4 times as high the year after."
   - Compared with all meters: "longest low-use run at the 97th percentile. This is descriptive, not a score."
4. **Click "No consumption"** (`01D6177B…`): "all zeros, so the risk card says *not scorable* instead of inventing a
   number."
5. **The risk card:**
   - If the Day 8 model is merged: show the probability and the level (Low / Watchlist / High). "On validation,
     46% of High meters and 18% of Watchlist meters were thieves, against 9% on average."
   - If not: "it says *not connected* until Day 8. We never show a placeholder score."

**If something fails live:** use the screenshots in `docs/images/`, and say the app is also tested headless.

---

## 5. Likely questions and short answers
**Data and cleaning**
- **Why the median for late starts, not 0 or the mean?** 0 drags the level down and creates a fake drop at the
  installation date, which looks like theft. The mean is moved by spikes; the median is not.
- **Why interpolate the real gaps?** The consumption is known on both sides, so a straight line is the most
  neutral guess, and it uses only the customer's own readings.
- **Why not scale the data?** The Random Forest doesn't need it. Models that do (k-NN, Label Spreading) scale
  inside their own pipeline, so the scaler is saved with the model.
- **Doesn't capping remove real high consumers?** The cap is per customer: a big consumer has a big cap. The
  largest reading after cleaning is 27,180 kWh, a customer whose median is 14,880 kWh. Thieves and honest
  customers are capped almost equally (1.83% vs 1.79%).
- **Why exclude the all-zero meters?** After cleaning their 1,035 values are identical, so no model can tell
  their thieves (1.7%) from their honest customers. Scoring them would only add noise, the same for every model.
- **Data leakage?** Every cleaning and feature rule uses only the customer's own readings; the test set stayed
  closed; thresholds and settings were chosen on validation only.

**Models and evaluation**
- **Why PR-AUC and not accuracy?** 91.5% of customers are honest: calling everyone honest is 91.5% accurate and
  catches nobody. PR-AUC measures how well thieves are ranked first, which is what an audit uses.
- **Why is `lvl_std` your reference, and not `drop_zero_ratio`, which scores higher?** `drop_zero_ratio`'s
  ROC-AUC is 0.50: 35% of customers share the value 0, and the trapezoidal PR-AUC draws a straight line across
  that tie. Without interpolation it scores 0.092, random. `lvl_std` keeps 0.255.
- **Why 5 seeds?** With 250 labelled thieves, one run moves by several thousandths. A gap smaller than about two
  standard deviations is not a real difference.
- **Why `min_samples_leaf = 50`?** Larger leaves force each leaf to average many customers instead of memorising
  one. We tested 1, 5, 20, 50 and 100: 50 is best, 100 drops.
- **Why 300 trees?** It wasn't tuned: more trees only stabilise the average. We checked 50 to 1,000: the score
  stops rising at 300, and 1,000 trees take 3.4 times longer.
- **Why does Self-Training fail when the literature says it helps?** It helps when the first model is right when
  it's confident. Here the first model's most confident thieves are only 33% thieves, so the pseudo-labels poison
  the training (confirmation bias). We measured it round by round.
- **Did you try to fix it?** Yes: honest-only pseudo-labels. They are clean (2.3% errors) but bring nothing,
  because they are the easy customers. Higher thresholds (0.95) add no one at all.
- **Then what is the point of Self-Training in your project?** It answers the main question honestly: with these
  features and 250 thieves, the unlabelled meters don't help this model, and we can show why.
- **How was the best model chosen?** By a rule written on Day 5, before any result: highest validation PR-AUC,
  ties broken by top-100 hits, then F1; the test set used once, for the winner only. Notebook 09 applies it.
- **What are the risk levels based on?** Validation probabilities: Watchlist from the F1 threshold (0.56), High
  from the 100 highest scores (0.80). Below 0.56, no band has more thieves than average, so a lower Watchlist
  would flag customers less likely than average to steal.

**Teamwork**
- **Who did what?** I did data quality and `clean()`, the level features, the Random Forest, Self-Training, the
  features comparison, the meter inspector and the Day 8 comparison notebook. Hathout did the split, the metrics,
  the drop features, k-NN and Label Spreading. Imad did the label-free anomaly detection and the audit impact.
- **How did you avoid favouring your own model?** The selection rule was written before any model was trained,
  and one notebook applies it to everyone's results files.

---

## 6. Numbers to know by heart
| | |
| :--- | :--- |
| Customers / days / thieves | 42,372 · 1,034 days (1,035 with the missing day) · 3,615 thieves (8.53%) |
| Missing readings | 25.7% = 18.6% late starts + 7.2% real gaps |
| Thieves vs honest | gaps 12.4% vs 7.4% · zeros 12.0% vs 18.5% |
| Spikes | max 800,003 kWh · robust cap: 1.82% of readings capped |
| All-zero after cleaning | 2,759 meters (1.74% thieves), excluded |
| Training / validation | 2,716 labelled (250 thieves) · 3,995 validation (361 thieves) · random PR-AUC 0.090 |
| `lvl_std` alone | PR-AUC 0.253, top 100: 52 thieves |
| Tuned Random Forest | PR-AUC 0.253 ± 0.003 · F1 threshold 0.56 (precision 0.21, recall 0.46) |
| Self-Training 0.70 / 0.85 | 0.209 / 0.211 · pseudo-thieves 75% / 70% wrong |
| Honest-only Self-Training | 0.249 ± 0.003 |
| Level only / all 13 / + `miss_gap_ratio` | 0.235 / 0.253 / 0.250 |
| Risk levels (validation) | Low 6% thieves · Watchlist (≥ 0.56) 18% · High (≥ 0.80) 46% |
