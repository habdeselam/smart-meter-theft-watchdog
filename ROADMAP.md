# Smart Meter Theft Watchdog: Roadmap (3 students, 3 weeks)

**Team:** Nefsi Abdelouahab (Self-Training) · Hathout Abdeslam (Label Spreading) · Kabouchi Imad
(unsupervised anomaly detection and audit impact, joined in Week 2).

## Why several models?

The methods don't work together. **Each one is a complete theft detector on its own.** They compete
against each other, and only the winner goes into the app.

```
Self-Training               ──┐
Label Spreading             ──┼──► compare on the same data ──► best one ──► app
Anomaly detection (no labels) ┘
```

**Why two, if one already works:**

1. **The assignment pushes toward comparing.** Dr. DIF's PDF asks us to:
   - "conduct multiple training sessions by varying training algorithms or their hyperparameters"
     (point 4);
   - "deploy the **best** model" (point 5);
   - write "a comparative study… the best model, and the criteria used for choosing this model"
     (point 6).

   "Best model" only makes sense if there is more than one model.

2. **Safety net.** Semi-supervised learning doesn't always help. If one method fails on this data, we
   still have the other, plus a real explanation of why the first one failed. That's a good report
   either way.
3. **It splits the work fairly.** Each of us owns one method from start to finish, and at the defense
   each of us presents our own work.

**Would one method be enough?** Strictly, yes. The PDF says "algorithms **or** their hyperparameters", so
one method tested with different settings meets the minimum. But the comparison would be thin, and with
two students we'd both be working on the same model. Two methods is the stronger choice, not the required
one.

**The baselines (Random Forest and kNN) are different.** They're not a third and fourth detector
competing for the app. They're the "without unlabelled data" version of each method. Without them, we
can't prove the unlabelled data helped, and that's the main question of the project.

**The third approach (added in Week 2).** The two semi-supervised methods both learn from the 10% of
labelled meters. Kabouchi Imad's anomaly detector uses **no label at all**, which answers the question
the other two can't: _do we need labels at all?_ It also matches the project's title (a consumption
**anomaly** watchdog). It is scored with the same `evaluate()` on the same validation customers and
judged by the same rule, so it competes on equal terms.

## How we split the work

Instead of splitting the project into layers (one person on the data and the app, the other on the
models), we split it by **method**. Each of us owns one approach and carries it through the whole
pipeline: our own analysis, features, baseline, model, tuning, evaluation, app work and report sections.
The shared foundation code is split evenly too, so nobody waits for anyone else.

Kabouchi Imad joined after the first two students' tasks were assigned. **No existing task was moved.**
His tasks fill the three gaps nobody owned:

1. no model works without labels, although the title promises an anomaly watchdog;
2. the README promises fewer false alarms for vacationing customers, and nobody measures it;
3. the "audit ticket generator" planned in the original layout has no owner.

## Who owns what

|                       | **Nefsi Abdelouahab: Self-Training**                                             | **Hathout Abdeslam: Label Spreading**                                       | **Kabouchi Imad: anomaly detection & audit impact**                                                   |
| --------------------- | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Data analysis         | Data quality: missing values, zeros, negative readings, outliers, the date order | Behaviour: how thieves' consumption differs from honest customers'          | Audit impact: thieves found per inspection budget, and false alarms on vacation-like honest meters    |
| Shared code           | `clean()`, the cleaning pipeline                                                 | `make_split()` (label hiding) and `evaluate()` (metrics)                    | None: reuses `features.csv`, `split.csv` and `evaluate()` unchanged                                   |
| Features              | Level and volatility, about 5                                                    | Consumption drop, recovery and seasonality (the "vacation filter"), about 6 | Uses the shared 13 features                                                                           |
| Baseline              | Random Forest (10% labels)                                                       | k-Nearest Neighbours (10% labels)                                           | Isolation Forest with default settings (no labels)                                                    |
| Main model            | Self-Training built on the Random Forest                                         | Label Spreading on a nearest-neighbours graph                               | Tuned Isolation Forest, compared with Local Outlier Factor (no labels)                                |
| Extra experiment      | Own features vs all features                                                     | Random Forest trained on 100% of the labels, as the best possible score     | Audit-impact analysis on the Day 8 winner                                                             |
| App                   | Page 1: single-meter inspector                                                   | Page 2: batch ranking, plus the home page                                   | Optional: an inspection ticket (PDF) for one meter, added to the inspector together with Nefsi Abdelouahab |

Each baseline is the plain version of that student's own method. That way, each of us can answer the key
question for our own model: _did the unlabelled data help?_ For the anomaly detector the question is
_how far can we get with no labels?_

**Why it's fair:** Nefsi Abdelouahab's cleaning is the hardest data task, and Hathout Abdeslam's
vacation-filter features are the hardest features, so that evens out. Hathout Abdeslam's split and
metrics code is lighter than cleaning, so he also takes the 100% labels experiment and the app's home
page. Kabouchi Imad joined later, so he has no shared code to write; in exchange he owns the audit-impact
analysis, which needs every other result.

## Week 1 (Days 1–5): analysis, shared code, features

**Days 1 to 3**

- **Nefsi Abdelouahab:** data-quality analysis, then `clean()`: fix the date order, fill gaps, remove
  negative readings, cap spikes, scale. Also the before/after plots the teacher requires.
- **Hathout Abdeslam:** behaviour analysis (a quick temporary gap fill is fine for exploring), then
  `make_split()` and `evaluate()`:
  - `make_split()`: 20% test set; the rest gets 10% labelled and 90% hidden, plus a small validation set;
    same theft ratio everywhere; fixed random seed.
  - `evaluate()`: F1, PR-AUC, ROC-AUC, and how many of the top 100 flagged meters are real thieves.
- **Day 3 deliverable:** all three functions pushed. Each of us tests the other's code.

**Days 4 and 5**

- **Nefsi Abdelouahab:** level and volatility features.
- **Hathout Abdeslam:** consumption drop, recovery and seasonality features
  (`features_consumption_drop.py`).
- **Day 5, together (about 1 hour):** combine both into `build_features()` and save the feature table.
  **Write down how we'll pick the best model before any results exist**, for example "highest PR-AUC on
  the validation set, F1 breaks ties". If the rule comes first, nobody can argue for their own model
  later.

## Week 2 (Days 6–10): models, tuning, evaluation, app

**Days 6 to 8**

- **Nefsi Abdelouahab:** Random Forest baseline, then Self-Training with confidence thresholds
  0.7 / 0.85 / 0.95, then the features comparison.
- **Hathout Abdeslam:** nearest-neighbours baseline, then Label Spreading with k = 10 / 20 / 30 and
  α = 0.2 / 0.5 / 0.8, then the 100% labels run.
- **Kabouchi Imad (joins here):** read the README sections "How Models Are Evaluated" and "Model Selection
  Rule", then `notebooks/07_anomaly_detection.ipynb`:
  - Isolation Forest fitted on the features of the active `labelled` + `unlabelled` meters, **without
    their labels** (the same meters the semi-supervised models train on), default settings first;
  - tune `n_estimators`, `max_samples` and `max_features` on the validation set, 5 seeds, mean ± std;
  - compare with Local Outlier Factor (`novelty=True`, a few values of `n_neighbors`);
  - score = the anomaly score turned into "higher means more suspicious", passed to `evaluate()`;
  - save `report/results/student_c_anomaly_detection_val.csv` with the shared columns.
- Everyone uses the shared `evaluate()` on the validation set. **The test set stays closed.**
- **Day 8, together:** one comparison table, apply our rule, pick the winner. Run the test set **once**,
  for the final numbers. The winner's owner saves the model and writes `predict()`. The anomaly detector
  enters the table only if its results file is ready **before** the test run: nobody's model can join
  after the test set has been opened.

**Days 9 and 10**

- **Nefsi Abdelouahab:** app page 1, the meter inspector: search a meter ID or upload a CSV, then show the
  risk level (Low / Watchlist / High) and the consumption chart.
- **Hathout Abdeslam:** app page 2, batch ranking: score every meter, show a sorted table and the top-100
  hit rate. Plus a small home page.
- **Kabouchi Imad:** `notebooks/08_audit_impact.ipynb`, on the validation set, with the winner and the
  other models:
  - **audit efficiency:** for a budget of 50 / 100 / 500 inspections, how many thieves each model finds,
    compared with random visits;
  - **vacation false alarms:** among honest meters with a long low-use run that recovers
    (`drop_longest_low_run` ≥ 14 days and `drop_recovery_index` near 1), how many the winner flags,
    compared with all honest meters.
  - Optional, if time allows: an inspection ticket (PDF with the meter ID, chart, data-quality summary
    and risk level) in `app/ticket.py`, with one button on the meter inspector added together with Nefsi
    Abdelouahab.
- All pages call the same `predict()`, so it doesn't matter whose model won.
- **Day 10: code freeze.**

## Week 3 (Days 11–15): report, slides, defense

| Report section                                       | Owner                                                                                                 |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Introduction and motivation (reuse the proposal PDF) | Hathout Abdeslam                                                                                      |
| Data quality and before/after plots                  | Nefsi Abdelouahab                                                                                     |
| Behaviour analysis                                   | Hathout Abdeslam                                                                                      |
| Features                                             | Each writes their own family (Nefsi Abdelouahab: level · Hathout Abdeslam: drop)                     |
| Theory                                               | Nefsi Abdelouahab: Self-Training · Hathout Abdeslam: Label Spreading · Kabouchi Imad: Isolation Forest and LOF |
| Results                                              | Each writes their own experiments                                                                     |
| Audit impact (budget and vacation false alarms)      | Kabouchi Imad                                                                                         |
| Comparison, best model, selection criteria           | Together                                                                                              |
| Putting it together                                  | Nefsi Abdelouahab assembles the report · Hathout Abdeslam assembles the slides and uploads to Moodle  |

At the defense, each of us presents our own method; Kabouchi Imad also presents the audit-impact results.

## When we have to work together

Only three moments: **Day 3** (shared code), **Day 5** (merging features), and **Day 8** (choosing the
model). The rest of the time, each of us works in our own notebooks and files, so there are no git
conflicts. Kabouchi Imad only writes new files (notebooks 07 and 08, his results CSV, and `app/ticket.py`
if he builds it), so he never edits anyone else's code. The one exception, the ticket button, is added
together with Nefsi Abdelouahab.
