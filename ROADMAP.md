# Smart Meter Theft Watchdog: Roadmap (2 students, 3 weeks)

## Why two models?

The two methods don't work together. **Each one is a complete theft detector on its own.** They compete
against each other, and only the winner goes into the app.

```
Self-Training   ──┐
                  ├──► compare on the same data ──► best one ──► app
Label Spreading ──┘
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

## How we split the work

Instead of splitting the project into layers (one person on the data and the app, the other on the
models), we split it by **method**. Each of us owns one semi-supervised approach and carries it through
the whole pipeline: our own analysis, features, baseline, model, tuning, evaluation, app page and report
sections. The shared foundation code is split evenly too, so neither of us waits for the other.

## Who owns what

|                       | **Student A: Self-Training**                                                     | **Student B: Label Spreading**                                          |
| --------------------- | -------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Data analysis         | Data quality: missing values, zeros, negative readings, outliers, the date order | Behaviour: how thieves' consumption differs from honest customers'      |
| Shared code           | `clean()`, the cleaning pipeline                                                 | `make_split()` (label hiding) and `evaluate()` (metrics)                |
| Features              | Level and volatility, about 5                                                    | Consumption drop, recovery and seasonality (the "vacation filter"), about 6 |
| Baseline (10% labels) | Random Forest                                                                    | k-Nearest Neighbours                                                    |
| Semi-supervised model | Self-Training built on the Random Forest                                         | Label Spreading on a nearest-neighbours graph                           |
| Extra experiment      | Own features vs all features                                                     | Random Forest trained on 100% of the labels, as the best possible score |
| App page              | Single-meter inspector                                                           | Batch ranking                                                           |

Each baseline is the plain supervised version of that student's own method. That way, each of us can
answer the key question for our own model: _did the unlabelled data help?_

**Why it's fair:** A's cleaning is the hardest data task, and B's vacation-filter features are the
hardest features, so that evens out. B's split and metrics code is lighter than cleaning, so B also takes
the 100% labels experiment and the app's home page.

## Week 1 (Days 1–5): analysis, shared code, features

**Days 1 to 3**

- **A:** data-quality analysis, then `clean()`: fix the date order, fill gaps, remove negative readings,
  cap spikes, scale. Also the before/after plots the teacher requires.
- **B:** behaviour analysis (a quick temporary gap fill is fine for exploring), then `make_split()` and
  `evaluate()`:
  - `make_split()`: 20% test set; the rest gets 10% labelled and 90% hidden, plus a small validation set;
    same theft ratio everywhere; fixed random seed.
  - `evaluate()`: F1, PR-AUC, ROC-AUC, and how many of the top 100 flagged meters are real thieves.
- **Day 3 deliverable:** all three functions pushed. Each of us tests the other's code.

**Days 4 and 5**

- **A:** level and volatility features.
- **B:** consumption drop, recovery and seasonality features (`features_consumption_drop.py`).
- **Day 5, together (about 1 hour):** combine both into `build_features()` and save the feature table.
  **Write down how we'll pick the best model before any results exist**, for example "highest PR-AUC on
  the validation set, F1 breaks ties". If the rule comes first, neither of us can argue for our own model
  later.

## Week 2 (Days 6–10): models, tuning, evaluation, app

**Days 6 to 8**

- **A:** Random Forest baseline, then Self-Training with confidence thresholds 0.7 / 0.85 / 0.95, then the
  features comparison.
- **B:** nearest-neighbours baseline, then Label Spreading with k = 10 / 20 / 30 and α = 0.2 / 0.5 / 0.8,
  then the 100% labels run.
- Both use the shared `evaluate()` on the validation set. **The test set stays closed.**
- **Day 8, together:** one comparison table, apply our rule, pick the winner. Run the test set **once**,
  for the final numbers. The winner's owner saves the model and writes `predict()`.

**Days 9 and 10**

- **A:** app page 1, the meter inspector: search a meter ID or upload a CSV, then show the risk level
  (Low / Watchlist / High) and the consumption chart.
- **B:** app page 2, batch ranking: score every meter, show a sorted table and the top-100 hit rate. Plus
  a small home page.
- Both pages call the same `predict()`, so it doesn't matter whose model won.
- **Day 10: code freeze.**

## Week 3 (Days 11–15): report, slides, defense

| Report section                                       | Owner                                                                 |
| ---------------------------------------------------- | --------------------------------------------------------------------- |
| Introduction and motivation (reuse the proposal PDF) | B                                                                     |
| Data quality and before/after plots                  | A                                                                     |
| Behaviour analysis                                   | B                                                                     |
| Features                                             | Each writes their own family                                          |
| Theory                                               | A: Self-Training · B: Label Spreading                                 |
| Results                                              | Each writes their own experiments                                     |
| Comparison, best model, selection criteria           | Together                                                              |
| Putting it together                                  | A assembles the report · B assembles the slides and uploads to Moodle |

## When we have to work together

Only three moments: **Day 3** (shared code), **Day 5** (merging features), and **Day 8** (choosing the
model). The rest of the time, each of us works in our own notebooks and files, so there are no git
conflicts.
