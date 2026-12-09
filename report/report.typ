// Smart Meter Electricity Theft & Consumption Anomaly Watchdog
// Concise Publication-Grade Typst Technical Report for ESI-SBA

#let navy = rgb("#162C4E")
#let amber = rgb("#B86B20")
#let ink = rgb("#22272E")
#let muted = rgb("#5A6577")
#let rule_gray = rgb("#D6DCE5")
#let tint = rgb("#F4F6FA")
#let row_alt = rgb("#FAFBFD")

#set document(
  title: "Smart Meter Electricity Theft & Consumption Anomaly Watchdog using Semi-Supervised Learning",
  author: ("Hathout Abdeselam", "Nefsi Abdelwaheb", "Kebouchi Bouzid Imad Eddine"),
)

// Editorial serif body (11pt for comfortable reading) + modern sans headings & tables
#set text(
  font: ("Libertinus Serif", "Palatino Linotype", "Georgia"),
  size: 11pt,
  fill: ink,
  lang: "en",
  hyphenate: true,
)
#set par(
  justify: true,
  leading: 0.64em,
  spacing: 0.80em,
)
#set heading(numbering: "1.1")

// Clean monospace for code identifiers only
#show raw.where(block: false): it => text(
  font: ("Consolas", "DejaVu Sans Mono"),
  size: 9.2pt,
  fill: rgb("#1B365D"),
  it,
)

// Table & figure defaults
#show figure.where(kind: table): set block(breakable: false)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.caption: it => block(sticky: true)[
  #set text(font: ("Segoe UI", "Calibri"), size: 9.0pt, fill: muted)
  #set par(justify: false, leading: 0.48em)
  #v(2pt)
  #strong(text(fill: navy)[#it.supplement #context it.counter.display(it.numbering): ])
  #it.body
  #v(3pt)
]

// Reusable academic booktabs table helper
#let booktable(columns: auto, align: auto, size: 8.8pt, raw_size: 8.2pt, inset_x: 4.5pt, header: (), ..rows) = {
  set text(font: ("Segoe UI", "Calibri"), size: size, fill: ink)
  set par(justify: false, leading: 0.45em)
  show raw.where(block: false): it => text(
    font: ("Consolas", "DejaVu Sans Mono"),
    size: raw_size,
    fill: rgb("#1B365D"),
    it,
  )
  table(
    columns: columns,
    align: align,
    inset: (x: inset_x, y: 3.7pt),
    stroke: (x, y) => if y >= 2 {
      (top: 0.35pt + rgb("#E5E9F0"), bottom: 0pt, left: 0pt, right: 0pt)
    } else {
      none
    },
    fill: (x, y) => if y == 0 { tint } else if calc.even(y) { row_alt } else { white },
    table.header(
      table.hline(stroke: 1.2pt + navy),
      ..header.map(h => text(weight: "bold", fill: navy, h)),
      table.hline(stroke: 0.75pt + navy),
    ),
    ..rows.pos(),
    table.hline(stroke: 1.2pt + navy),
  )
}

// Restrained editorial callout box
#let takeaway(title, body) = block(
  width: 100%,
  breakable: false,
  fill: tint,
  stroke: (left: 2.5pt + amber),
  inset: (left: 11pt, right: 11pt, top: 8pt, bottom: 8pt),
  radius: (right: 2pt),
)[
  #text(font: ("Segoe UI", "Calibri"), size: 9.8pt, weight: "bold", fill: navy)[#title]
  #v(3pt)
  #set text(size: 10.4pt, fill: ink)
  #body
]

// Framed figure helpers
#let figbox(path, width: 92%, height: auto) = box(
  stroke: 0.45pt + rgb("#DCE2EC"),
  inset: 3pt,
  radius: 1.5pt,
  fill: white,
)[#image(path, width: width, height: height, fit: "contain")]

#let pairbox(p1, p2, height: 46mm) = grid(
  columns: (1fr, 1fr),
  gutter: 10pt,
  figbox(p1, width: 100%, height: height),
  figbox(p2, width: 100%, height: height),
)

// Heading typography without forced chapter pagebreaks (prevents half-empty pages)
#show heading: set text(hyphenate: false)

#show heading.where(level: 1): it => {
  v(14pt, weak: true)
  block(sticky: true, breakable: false)[
    #if it.numbering != none {
      text(font: ("Segoe UI", "Calibri"), size: 9.0pt, weight: "bold", tracking: 1.3pt, fill: amber)[
        CHAPTER #counter(heading).display()
      ]
      v(-2pt)
    }
    #text(font: ("Segoe UI", "Calibri"), size: 16.5pt, weight: "bold", fill: navy)[#it.body]
    #v(2pt)
    #line(length: 100%, stroke: 0.85pt + navy)
    #v(5pt)
  ]
}

#show heading.where(level: 2): it => {
  v(1.0em, weak: true)
  set text(font: ("Segoe UI", "Calibri"), size: 12.5pt, weight: "bold", fill: navy)
  block(sticky: true, breakable: false)[#it]
  v(0.3em, weak: true)
}

#show heading.where(level: 3): it => {
  v(0.75em, weak: true)
  set text(font: ("Segoe UI", "Calibri"), size: 11.0pt, weight: "bold", fill: rgb("#2B446E"))
  block(sticky: true, breakable: false)[#it]
  v(0.2em, weak: true)
}

// =========================================================================
// COVER PAGE (PAGE DE GARDE)
// =========================================================================
#page(
  paper: "a4",
  margin: (left: 24mm, right: 24mm, top: 22mm, bottom: 24mm),
  header: none,
  footer: none,
  background: none,
)[
  #set text(font: ("Segoe UI", "Calibri"), fill: ink)

  #align(center)[
    #text(size: 13.5pt, fill: ink)[
      République Algérienne Démocratique et Populaire
    ]\
    #v(3pt)
    #text(size: 10pt, fill: ink)[
      Ministère de l'Enseignement Supérieur et de la Recherche Scientifique
    ]
  ]

  #v(16pt)
  #line(length: 100%, stroke: 0.7pt + ink)
  #v(18pt)

  #align(center)[
    #image("/report/figures/esi_sba_logo.png", width: 58mm)
    #v(12pt)
    #text(size: 11pt, fill: ink)[
      École Nationale Supérieure d'Informatique Sidi-Bel-Abbès
    ]
  ]

  #v(16pt)
  #line(length: 100%, stroke: 0.7pt + ink)
  #v(16pt)

  #align(center)[
    #text(size: 19.5pt, fill: ink)[
      #set text(hyphenate: false)
      #set par(justify: false, leading: 0.55em)
      Smart Meter Electricity Theft & Consumption Anomaly Watchdog\
      using Semi-Supervised Learning
    ]
  ]

  #v(16pt)
  #line(length: 100%, stroke: 0.7pt + ink)
  #v(24pt)

  #text(size: 12pt, weight: "bold", fill: ink)[#underline(offset: 2.5pt, stroke: 0.8pt + ink)[Group members:]]
  #v(8pt)
  #pad(left: 12pt)[
    #set text(size: 11.5pt, fill: ink)
    #set par(justify: false, leading: 0.85em)
    Hathout Abdeselam\
    Nefsi Abdelwaheb\
    Kebouchi Bouzid Imad Eddine
  ]

  #v(18pt)
  #text(size: 12pt, weight: "bold", fill: ink)[#underline(offset: 2.5pt, stroke: 0.8pt + ink)[GitHub repository:]]
  #v(8pt)
  #pad(left: 12pt)[
    #set text(size: 10.8pt, fill: navy)
    #link("https://github.com/habdeselam/smart-meter-theft-watchdog")[https://github.com/habdeselam/smart-meter-theft-watchdog]
  ]

  #v(1fr)
  #line(length: 100%, stroke: 0.7pt + ink)
  #v(18pt)

  #align(center)[
    #text(size: 11pt, weight: "bold", fill: ink)[
      Academic Year 2026-2027
    ]
  ]
  #v(6mm)
]

// =========================================================================
// FRONT MATTER (ROMAN NUMERALS)
// =========================================================================
#set page(
  paper: "a4",
  margin: (left: 20mm, right: 20mm, top: 22mm, bottom: 21mm),
  numbering: "i",
  header: none,
  footer: context {
    line(length: 100%, stroke: 0.45pt + rule_gray)
    v(4pt)
    grid(
      columns: (1fr, auto),
      text(font: ("Segoe UI", "Calibri"), size: 8.5pt, fill: muted)[ESI-SBA · Smart Meter Theft Watchdog],
      text(font: ("Segoe UI", "Calibri"), size: 8.5pt, fill: muted)[#counter(page).display("i")],
    )
  },
)
#counter(page).update(1)

#heading(numbering: none, outlined: true)[Executive Summary]

Electricity theft via meter bypassing and clandestine tapping drives revenue losses, summer transformer overloads, neighborhood outages, and electrical fire hazards across distribution grids. Because utilities inspect only a small fraction of meters, our project frames theft detection on the 42,372-customer SGCC daily smart-meter benchmark as a *Semi-Supervised Learning (10% labelled / 90% unlabelled)* problem (`2,716` labelled vs. `24,988` unlabelled active meters alongside `39,613` total active scorable meters). We engineer a leakage-free per-customer cleaning pipeline (`clean()` and `is_active()`), compress 1,035 daily columns into 54 domain behavioral features plus 9 auxiliary unlabelled peer coordinates (`unsup_*`), and benchmark 17 v1 models alongside v2–v4 gradient boosting, 5-model out-of-fold stacking (`v3_stacking_54feat`), and Conformal-Filtered SSL (`v4_conformal_ssl_stack`). On the untouched 7,914-meter test split, `v3_stacking_54feat` reaches `0.3254` PR-AUC, `0.7693` ROC-AUC, and `68.0%` Top-100 precision (7.55x random checks), holding vacation false alarms to `3.01%` and lifting 100-visit audit ROI from `-65.3%` to `+161.9%`.

#v(8pt)
#grid(
  columns: (1fr, 1fr, 1fr, 1fr),
  gutter: 8pt,
  ..((
    ("42,372", "Raw Smart Meters", "39,613 active scorable"),
    ("54 + 9", "Behavioral Features", "5 live + 1 unlab family"),
    ("68.0%", "Test Top-100 Hit Rate", "7.55x over random"),
    ("+161.9%", "Net Audit ROI", "+404,840 DZD / 100 visits"),
  ).map(((val, lbl, sub)) => box(
    width: 100%,
    stroke: (top: 1.5pt + navy, bottom: 0.5pt + rule_gray),
    fill: tint,
    inset: 8pt,
  )[
    #text(font: ("Segoe UI", "Calibri"), size: 14.5pt, weight: "bold", fill: navy)[#val]\
    #text(font: ("Segoe UI", "Calibri"), size: 8.5pt, weight: "bold", fill: ink)[#lbl]\
    #text(font: ("Segoe UI", "Calibri"), size: 7.8pt, fill: muted)[#sub]
  ]))
)

#v(8pt)
#heading(numbering: none, outlined: false)[Contents]
#set text(font: ("Segoe UI", "Calibri"), size: 10.2pt)
#outline(title: none, indent: 1.2em, depth: 1)

#pagebreak()

// =========================================================================
// BODY MATTER (ARABIC NUMERALS + RUNNING HEADERS)
// =========================================================================
#set text(font: ("Libertinus Serif", "Palatino Linotype", "Georgia"), size: 11pt, fill: ink)
#set page(
  paper: "a4",
  margin: (left: 20mm, right: 20mm, top: 22mm, bottom: 21mm),
  numbering: "1",
  header: context {
    let cur = here().page()
    let chaps = query(selector(heading.where(level: 1)))
    let starts_at_top = chaps.any(h => h.location().page() == cur and h.location().position().y < 38mm)
    if not starts_at_top {
      let prev = chaps.filter(h => h.location().page() < cur)
      let chap_title = if prev.len() > 0 { prev.last().body } else { [Technical Report] }
      grid(
        columns: (1fr, auto),
        text(font: ("Segoe UI", "Calibri"), size: 8.5pt, weight: "bold", tracking: 0.5pt, fill: navy)[
          #smallcaps[Smart Meter Theft Watchdog]
        ],
        text(font: ("Segoe UI", "Calibri"), size: 8.5pt, style: "italic", fill: muted)[#chap_title],
      )
      v(-4pt)
      line(length: 100%, stroke: 0.45pt + rule_gray)
    }
  },
  footer: context {
    line(length: 100%, stroke: 0.45pt + rule_gray)
    v(4pt)
    grid(
      columns: (1fr, auto),
      text(font: ("Segoe UI", "Calibri"), size: 8.5pt, fill: muted)[
        ESI-SBA · Machine Learning Mini-Project · Semi-Supervised Learning
      ],
      text(font: ("Segoe UI", "Calibri"), size: 8.5pt, weight: "bold", fill: navy)[
        #counter(page).display("1")
      ],
    )
  },
)
#counter(page).update(1)

// =========================================================================
// CHAPTER 1
// =========================================================================
= Business Motivation and Problem Scope

== Utility Impact and Economic Return
Electricity distribution utilities lose substantial revenue and grid reliability to clandestine line tapping and meter bypassing. With a natural theft prevalence near 8.5% to 9.0% (8.53% in SGCC), unguided door-to-door checks lose money and miss critical low-voltage hazards:
- *Summer transformer overloads and outages:* Bypassed households face zero marginal cost and run heavy cooling loads invisible to billing planners, overheating neighborhood MV/LV transformers during heatwaves.
- *Fire, safety, and voltage strain:* Informal bypasses skip breakers and earthing, causing arcing fires, electrocution risks, under-voltage damage for paying subscribers, and unrecovered generation fuel waste.
- *Unsustainable crew costs:* Random inspections uncover roughly 9 thieves per 100 truck rolls, well below financial breakeven.

To quantify business impact concretely inside `optimize_audit_roi()` (`src/monitoring.py`), we model representative utility unit economics (configurable per utility; shown here in DZD): *1,800 kWh* recovered per thief at *5.35 DZD/kWh* (`9,630 DZD` gross recovery) against *2,500 DZD* per truck roll, fixing the *economic breakeven hit rate at 26.0%*. @tab-roi compares 100-visit strategies on the untouched test split.

#figure(
  booktable(
    columns: (2.25fr, 1.05fr, 0.85fr, 1.05fr, 1.15fr, 1.15fr, 0.85fr),
    align: (left, right, right, right, right, right, right),
    header: ([100-Visit Strategy], [Test Hit Rate], [Caught], [Cost (DZD)], [Gross (DZD)], [Net Profit], [Net ROI]),
    [Random door-to-door], [\~9.0% (1.00x)], [\~9], [250,000], [86,670], [-163,330], [-65.3%],
    [Watchdog v1 (`k-NN`, 13 feat)], [50.0% (5.55x)], [50], [250,000], [481,500], [+231,500], [+92.6%],
    [*Watchdog v3 (`Stacking`, 54)*], [*68.0% (7.55x)*], [*68*], [250,000], [*654,840*], [*+404,840*], [*+161.9%*],
  ),
  caption: [Financial impact of a 100-visit inspection campaign (`9,630 DZD` recovered/thief, `2,500 DZD`/visit).],
) <tab-roi>

== Honest Operational Scope and Domain Constraint
Predictive analytics mitigates power outages *indirectly*: flagging _Seasonal / Summer AC Tampering_ and _Sustained Line Bypass_ profiles lets field crews regularize hidden loads before summer peaks trip transformers. However, scores do not physically disconnect taps, nor do they prevent weather, aging-cable, or generation outages.

Throughout modeling, the central domain trap is *separating honest vacations from malicious bypasses*: holidaying households drop sharply for weeks and recover (`recovery_index` near `1.0`), whereas line bypasses stay depressed or toggle erratically.

#block(sticky: true)[
== End-to-End Pipeline Architecture
@tab-roadmap summarizes the six engineering stages converting raw SGCC series into field inspection workflows.
]

#figure(
  booktable(
    columns: (1.1fr, 1.65fr, 2.25fr, 1.5fr),
    align: (left, left, left, left),
    header: ([Stage], [Data Transformation], [Core Engineering Principle], [Verification]),
    [1. Ingestion], [42,372 x 1,036 raw CSV], [SHA-256 verification against original SGCC archive], [100% `CONS_NO` integrity],
    [2. Cleaning], [42,372 x 1,035 to 39,613 active], [Per-customer `clean()`, zeros kept, 2,759 all-zero gated], [Single-row = batch parity],
    [3. Features], [1,035 daily cols to 54 base], [5 behavioral families (`lvl_`, `drop_`, `raw_`, `tmp_`, `v3_`)], [Zero NaN/Inf, vectorized],
    [4. SSL Split], [2,716 lab / 24,988 unlab / 3,995 val / 7,914 test], [Stratified 10% labelled vs. 90% unlabelled, `test` sealed], [\~9% theft rate per split],
    [5. Modeling], [v1 (`0.2267`) to v2 (`0.3109`) to v3 (`0.3254`)], [5-fold CV OOF AP selection, calibration, 5-model Stacking], [68% Top-100, 3.01% VacFA],
    [6. Deployment], [FastAPI + Next.js + PDF tickets], [Mondrian Conformal, TreeSHAP, Archetypes, Drift, Active Learning], [`pytest` + `TestClient`],
  ),
  caption: [Six-stage architecture converting raw smart-meter streams into verified inspection queues.],
) <tab-roadmap>

// =========================================================================
// CHAPTER 2
// =========================================================================
= Dataset Audit, Preprocessing, and Behavioral Discovery

== SGCC Benchmark Dataset and Integrity Audit
We use the State Grid Corporation of China (SGCC) daily smart-meter benchmark published by Zheng et al. [1]: *42,372 subscribers* (`CONS_NO`), *1,034 daily kWh columns* (1 January 2014 to 31 October 2016), and verified field-inspection labels `FLAG` (*3,615 thieves at 8.53%* vs. *38,757 honest at 91.47%*, or 1:10.7; @fig-dq-balance-spikes left). Before modeling, we verified the archive checksum (`SHA-256: 99F8FD315626B1F729A9A03A97CB52ED097AB4D43E5771E21554C9E0C369B9B7`), avoiding a popular Kaggle mirror (`bensalem14/sgcc-dataset`) that silently misaligned 6,190 `CONS_NO` IDs across rows and labels.

== Raw Data Defects, Deterministic `clean()`, and Activity Gate
Auditing raw telemetry in `notebooks/01_eda_and_cleaning.ipynb` exposed five structural defects resolved via strictly per-customer rules in `clean()` (@tab-cleaning).

#figure(
  booktable(
    columns: (1.25fr, 1.95fr, 2.6fr),
    align: (left, left, left),
    header: ([Raw Data Defect], [Audit Finding], [Deterministic `clean()` Rule & Impact]),
    [1. Date Order & Missing Day], [String headers sort alphabetically (`2014/1/1`, `2014/1/10`, `2014/1/2`); `2016-09-18` missing globally.], [Parse via `pd.to_datetime`, sort chronologically, reindex onto 1,035 days (`2016-09-18` becomes `NaN`).],
    [2. Negative Values], [0 in SGCC, possible sentinel glitches in live feeds.], [Convert `< 0` to `NaN` first so sentinels never bias medians or caps.],
    [3. Extreme Spikes], [Readings reach `800,003 kWh` (5,571 meters > 10x median; naive `mean+3std` leaves `84,800 kWh`).], [Cap using per-customer trimmed `mean + 3 std` excluding top 1% (caps 1.82% cleanly; `800k -> 8.1 kWh`; fleet max `27,180 kWh`).],
    [4. Missing Cells (`25.7%`)], [`18.55%` late starts (Jan 2014 & Jan 2016 rollout waves); `7.16%` post-install gaps (`12.4%` thieves vs. `7.4%` honest).], [Linear interpolation for interior gaps (`7.06%`), per-customer median for leading/trailing edges (`18.64%`), `0` if empty (`0.01%`).],
    [5. Exact Zeros (`17.8%`)], [Peak `32.7%` on `2014-01-31` (New Year); thieves have fewer zeros (`12.0%` vs. `18.5%`).], [Keep exact zeros untouched so unoccupied-home patterns are preserved.],
  ),
  caption: [Five raw telemetry defects in SGCC and deterministic per-customer repairs inside `clean()`.],
) <tab-cleaning>

To guarantee zero leakage and identical batch vs. single-meter scoring, `clean()` (1) computes every statistic strictly per customer, (2) drops `FLAG` immediately, (3) executes in fixed order (`sort -> negatives to NaN -> trimmed 3 std cap -> interior linear interp -> edge median -> 0`), and (4) leaves global scaling to training folds (approx. 20 s for 42,372 rows).

*Activity gate (`is_active()`):* After cleaning, *2,759 meters (6.51%)* are identically zero (2,109 always-zero, 5 empty, 645 sub-0.2 kWh suppressed by capping), containing 48 thieves (1.74%). Because identical zero curves cannot be ranked from kWh alone, `is_active()` tags them `Not scorable`, isolating *39,613 active scorable meters*.

#figure(
  pairbox("/report/figures/dq_04_class_balance.png", "/report/figures/dq_03_spike_capping.png", height: 45mm),
  caption: [SGCC class balance (`8.53%` theft, left) and top-3 outlier meters before/after trimmed `mean + 3 std` capping (right).],
) <fig-dq-balance-spikes>

#figure(
  pairbox("/report/figures/dq_01_first_reading_dates.png", "/report/figures/dq_02_missing_per_day.png", height: 45mm),
  caption: [Smart-meter installation waves by first valid date (left) and daily missingness across the fleet (right).],
) <fig-dq-dates>

#figure(
  pairbox("/report/figures/dq_05_before_cleaning.png", "/report/figures/dq_06_before_after_cleaning.png", height: 46mm),
  caption: [Four problem meters (late start, gaps, zeros, spike) before cleaning (left) and after `clean()` (right).],
) <fig-cleaning>

== Behavioral Discovery on the Non-Test Pool
Exploratory hypothesis testing in `notebooks/01b_behaviour_analysis.ipynb` strictly on the 33,897 non-test meters (31,005 honest; 2,892 thieves; 8,475 test sealed) revealed four canonical curves (@fig-behav-profiles) and highly significant separation across level, missingness, volatility, low-use runs, and half-series shifts (@tab-behav-stats, all Mann-Whitney $p < 10^(-7)$).

#figure(
  figbox("/report/figures/behaviour_01_examples_4_profiles.png", width: 84%),
  caption: [Four real SGCC daily series: steady honest usage, recovering vacation dip, sustained bypass plateau, and erratic toggling.],
) <fig-behav-profiles>

#figure(
  booktable(
    columns: (2.35fr, 1.55fr, 1.55fr, 0.95fr),
    align: (left, center, center, right),
    header: ([Behavioral Indicator (Non-Test)], [Honest Median \[IQR\]], [Thief Median \[IQR\]], [Mann-Whitney _p_]),
    [Mean daily usage (kWh)], [5.30 \[1.65 to 9.68\]], [*8.43* \[4.18 to 16.54\]], [`0.00e+00`],
    [Raw missing (`NaN`) rate], [0.095 \[0.013 to 0.579\]], [*0.215* \[0.022 to 0.706\]], [`4.64e-35`],
    [Volatility CV (`std / mean`, active)], [0.508 \[0.348 to 0.824\]], [*0.657* \[0.449 to 0.974\]], [`0.00e+00`],
    [Longest low-use run (days, `< 25%` P75)], [4.0 \[0.0 to 33.0\]], [*15.0* \[1.0 to 73.0\]], [`9.35e-53`],
    [2nd-half / 1st-half mean ratio], [1.084 \[0.872 to 1.364\]], [*1.332* \[0.958 to 2.114\]], [`0.00e+00`],
    [Summer / winter ratio (active)], [1.138 \[0.905 to 1.511\]], [*1.197* \[0.926 to 1.671\]], [`7.23e-10`],
  ),
  caption: [Non-parametric class separation across the 33,897 non-test SGCC meters (`01b_behaviour_analysis.ipynb`).],
) <tab-behav-stats>

// =========================================================================
// CHAPTER 3
// =========================================================================
= Per-Customer Behavioral Feature Engineering (54 + 9 Features)

== Why Compress 1,035 Daily Columns
Feeding 1,035 calendar columns directly into tabular models fails because: (1) *tampering is phase-unaligned* across calendar dates, (2) *1,035 columns vs. 250 labelled thieves* causes date memorization, (3) *variable-length histories* (such as the Jan 2016 cohort) require time-invariant summaries with strict single-row parity, and (4) *field crews* need interpretable indicators rather than arbitrary day weights.

== Five Live Behavioral Families and Auxiliary Grid Geometry
Across iterations v1 (13) to v2 (36) to v3 (54), every live feature is computed strictly per customer with zero NaN/Inf outputs (@tab-feat-summary). Additionally, `UnsupervisedGridFeaturizer` (`src/unsupervised_features.py`) fits `PowerTransformer` and four unsupervised models (`IsolationForest(200)`, 8-component `PCA`, `MiniBatchKMeans(k=8)`, `NearestNeighbors(k=30)`) strictly on the *24,988 active `unlabelled` meters* to derive 9 peer-geometry features (`unsup_*`). Retaining the self-contained 54 base features yielded better 5-fold CV stability in v3 Stacking (Chapter 6), while `unsup_*` powers nearest-twin forensics.

#figure(
  booktable(
    columns: (1.10fr, 2.85fr, 2.25fr),
    align: (left, left, left),
    size: 8.5pt,
    raw_size: 7.8pt,
    inset_x: 4pt,
    header: ([Family (Count)], [Core Signals & Mathematical Definitions], [Primary Theft Signal & Module]),
    [`lvl_*` (7, v1)], [`lvl_mean`, `lvl_median`, `lvl_std` (`ddof=1`), `lvl_iqr` (`P75-P25`), `lvl_cv` (`std/mean`), `lvl_vol_7d`, `lvl_vol_30d` (std of 30d rolling mean).], [Scale & volatility (`lvl_std` alone hits `0.69` ROC-AUC / `0.253` val PR-AUC; `lvl_vol_30d` tops SHAP) (`features_level.py`).],
    [`drop_*` (6, v1)], [Gated on `P75 >= 1.0`: `drop_longest_low_run` (`<0.25*P75`), `drop_recovery_index` (`60d_post/pre`, `[0,5]`, default `1.0`), `drop_low_day_ratio`, `drop_zero_ratio` (`<=0.05`), `drop_summer_winter_ratio`, `drop_regime_shift` (`|log2(half2/half1)|`).], [Vacation filter: thief dips last longer (14d vs 3d) and stay suppressed (`<0.35`) or rebound (`>1.5`) vs. vacations (`~1.0`) (`features_consumption_drop.py`).],
    [`raw_*` (6, v2)], [Computed pre-cleaning: `raw_missing_ratio`, `raw_longest_gap`, `raw_late_start_ratio`, `raw_spike_ratio`, `raw_zero_ratio`, `raw_missing_trend` (`half2 - half1` missingness).], [Preserves blackout intensity (`12.4%` thieves vs `7.4%` honest), reconnection spikes, and Jan-2016 late starts (`features_v2.py`).],
    [`tmp_*` (17, v2)], [Weekly/spectral (`weekend_weekday_ratio`, `autocorr_lag1/7`, `fft_weekly_ratio`, `flatline_ratio`), moments (`skewness`, `kurtosis`, `p90_p50_ratio`), changepoint (`max_drop_cusum`, `max_drop_pos`, `post_drop_ratio`), weather-invariant YoY & trend (`yoy_max_drop`, `yoy_mean_change`, `trend_slope_norm`, `monthly_cv`, `recent_vs_hist_ratio`, `half_vol_shift`).], [Pinpoints step-down onset regardless of calendar date, spoofed flatlines, broken weekly rhythms, and year-over-year drops (`features_v2.py`).],
    [`v3_*` (18, v3)], [`v3_below_half_ratio` (`<0.50*P75`), `n_drop_episodes` (`>=5d`), `mean_drop_episode_len`, `zero_run_max`, `n_zero_episodes` (`>=3d`), `worst_month_drop`, `best_month_jump`, quarterly shares (`q1..q4`), tail ratios (`p05/p95/p75`), `weekend_shift`, `rolling30_min_ratio`, `rolling30_max_drop`, `day_diff_abs_mean_norm`.], [Catches \~50% partial bypasses, repeated intermittent toggling, MoM cliffs, and low Q3 summer AC shares (`features_v3.py`).],
    [_Aux._ `unsup_*` (9)], [`unsup_iforest_score`, `unsup_pca_recon_err`, `unsup_pca_1..4`, `unsup_kmeans_min_dist`, `unsup_kmeans_dist_ratio` (`d1/d2`), `unsup_knn30_dist`.], [Peer coordinates fit strictly on 24,988 active `unlabelled` meters for cold-start forensics and twins (`unsupervised_features.py`).],
  ),
  caption: [Complete taxonomy of the 54 live per-customer features plus 9 auxiliary unlabelled grid coordinates.],
) <tab-feat-summary>

#figure(
  pairbox("/report/figures/lvl_01_by_class.png", "/report/figures/features_02_correlation_matrix.png", height: 46mm),
  caption: [Log-scale separation of `lvl_*` features (left) and low inter-feature Spearman correlations among `drop_*` features (right).],
) <fig-feat-dist>

// =========================================================================
// CHAPTER 4
// =========================================================================
= Semi-Supervised Learning Setup, Splits, and Evaluation

== Semi-Supervised Paradigm (10% Labelled / 90% Unlabelled)
In real distribution grids, confirmed labels exist only for the roughly 10% of meters ever visited by crews, while roughly 90% stream telemetry without ground truth (`FLAG = -1`). Our study evaluates four paradigms: (1) *Supervised (10% labels)* on `2,716` labelled meters, (2) *Semi-Supervised (10% + 90%)* exploiting all `24,988` unlabelled meters, (3) *Unsupervised (0% labels)* cold-start anomaly detection, and (4) *100%-labels Oracle* (`27,704` training meters) to measure the label-scarcity ceiling.

#v(4pt)
#takeaway[Five Semi-Supervised Mechanisms Explored Across v1–v4][
  (1) Wrapper *Self-Training* (`SelfTrainingClassifier`), (2) graph-based *Label Spreading*, (3) *Conservative Weighted SSL* (weight `0.25`), (4) *Conformal-Filtered SSL* (`v4_conformal_ssl_stack` at `alpha = 0.05`, halving ECE to `0.0110`), and (5) *unlabelled operational intelligence* (`unsup_*` geometry, `TheftArchetypeClassifier`, PSI/KS drift baselines, and Active Learning).
]

== Stratified Data Split (`src/split.py`)
`make_split(labels, seed=42)` partitions all 42,372 meters into four stratified cohorts preserving the \~9% theft rate before filtering each cohort via `is_active()` (@fig-split, @tab-split). Every generation trains and evaluates on the exact same customer IDs.

#figure(
  figbox("/report/data_split_architecture.png", width: 92%),
  caption: [Four-way stratified split (`seed=42`) mirroring 10% audited utilities alongside 90% uninspected telemetry.],
) <fig-split>

#figure(
  booktable(
    columns: (1.0fr, 0.70fr, 0.72fr, 0.88fr, 1.15fr, 2.15fr),
    align: (left, right, right, right, right, left),
    header: ([Partition], [Total], [All-Zero], [*Active*], [Active Thieves], [Strict Operational Role]),
    [`labelled`], [2,966], [250], [*2,716*], [250 (9.20%)], [10% train pool; sole labels used in training & 5-fold CV],
    [`unlabelled`], [26,693], [1,705], [*24,988*], [Hidden (2,243 true)], [90% train pool; SSL, `unsup_*`, archetypes, drift baseline],
    [`val`], [4,238], [243], [*3,995*], [361 (9.04%)], [Tuning verification, tier threshold freezing, conformal cal.],
    [`test`], [8,475], [561], [*7,914*], [713 (9.01%)], [Sealed holdout; evaluated once per winning generation],
    [*Fleet Total*], [*42,372*], [*2,759*], [*39,613*], [*3,567* (+48 inact.)], [Complete SGCC customer population],
  ),
  caption: [Exact customer and active-thief counts across `split.csv` partitions.],
) <tab-split>

== Evaluation Suite, Tie Safeguard, and Selection Rules
Accuracy (`91.5%` for predicting all-honest) is excluded throughout. Instead, `src/evaluation.py` scores predicted probabilities with six operational metrics (@tab-metrics), anchored against the single-feature `lvl_std` floor (`0.253` val PR-AUC, `52%` Top-100).

#figure(
  booktable(
    columns: (1.3fr, 2.75fr, 1.75fr),
    align: (left, left, left),
    header: ([Metric], [Definition], [Role in Selection Protocol]),
    [`PR-AUC` / `AP`], [Area / step precision-recall average precision (random = `0.090`)], [Primary criterion (`val` PR-AUC in v1; 5-fold CV OOF `AP` in v2–v4)],
    [`top100_hits`], [True thieves found in the 100 highest-probability meters], [First tie-breaker & direct 100-visit ROI driver],
    [`F1` (val thr)], [Harmonic mean of precision & recall at frozen `val` F1 cutoff], [Second tie-breaker (`Watchlist` boundary)],
    [`ROC-AUC`], [Global rank separation across all thresholds], [Reported diagnostic],
    [`Brier` & `ECE`], [Mean squared probability error & 10-bin Expected Calibration Error], [Verifies predicted probabilities match empirical theft odds],
    [`VacFA@High`], [False-alarm rate on 518 vacation-like honest meters in `val` (`drop_longest_low_run >= 14d`, `0.75 <= drop_recovery_index <= 1.25`)], [Protects honest traveling households from unnecessary dispatches],
  ),
  caption: [Evaluation metrics defined in `src/evaluation.py` and extended across v2–v4 calibration audits.],
) <tab-metrics>

*Tie-inflation safeguard & selection rules:* Trapezoidal `auc(recall, precision)` inflates tied discrete predictions (`drop_zero_ratio` scored `0.256` trapezoidal PR-AUC at `0.500` ROC-AUC due to 35% ties at `0.0`; uniform `k=5` k-NN gained `+0.029` to `+0.037`). Using step-function `average_precision_score` (`AP`) and distance weighting eliminates inflation. Candidate selection was frozen before training: v1 selected highest `val` PR-AUC (`5`-seed mean +/- std), while v2–v4 upgraded to *5-fold Stratified CV OOF `AP`* on `labelled` (verified on `val`), with v4 requiring strict improvement on *both* CV OOF `AP` and `val` `AP` before unlocking `test`.

// =========================================================================
// CHAPTER 5
// =========================================================================
= First-Generation Theory and Benchmark (13 Features, v1)

First-generation notebooks (`04`–`10`) benchmarked 17 candidate configurations across Supervised, Semi-Supervised, and Unsupervised tracks on the 13 v1 features (`7 lvl_* + 6 drop_*`).

== Supervised 10%-Label Baselines (Random Forest & k-NN)
- *Random Forest [2] (`class_weight='balanced'`, 5 seeds):* Averaging 300 bootstrap trees resisted overfitting only after heavy leaf smoothing: unpruned `min_samples_leaf=1` overfit (`0.2109 +/- 0.0025` PR-AUC, `39.6%` Top-100), whereas sweeping `min_samples_leaf=50, max_features='sqrt'` peaked at `0.2528 +/- 0.0033` val PR-AUC (`45.4%` Top-100, `0.7062` ROC-AUC). Ablating `lvl_` (`0.2350`) or `drop_` (`0.1421`) confirmed both families are essential (79%/21% Gini importance), yet balanced tree weights inflated raw probabilities (mean `0.422`), causing `41.70%` vacation false alarms at `0.50`.
- *k-Nearest Neighbours (`weights='distance'`):* Because `drop_longest_low_run` spans `[0, 1035]` while ratios span `[0, 1]`, distance scaling is mandatory. Sweeping `{StandardScaler, RobustScaler, PowerTransformer}` across $k in [5, 300]$ lifted default `StandardScaler, k=5, uniform` (`0.1521` PR-AUC, `31%` Top-100) to *`PowerTransformer, k=150, distance` at `0.2678` val PR-AUC (`AP=0.2696`), `58.0%` Top-100, and `0.7070` ROC-AUC* (F1 `0.3007` at `0.1448`), winning v1 and scoring *`0.2267` PR-AUC, `50.0%` Top-100 (5.55x), `0.6958` ROC-AUC, and `0.2284` F1* on `test`.

== Semi-Supervised Learning (Self-Training & Label Spreading)
- *Self-Training [3, 13]:* Wrapping tuned RF in `SelfTrainingClassifier` (`max_iter=10`) assigns hard pseudo-labels when $p gt.eq tau$. Auditing hidden ground truth on the 24,988 unlabelled meters exposed severe *confirmation bias*: at `tau=0.70` (`0.2086`, `34.8%` Top-100) and `tau=0.85` (`0.2114`, `36.8%` Top-100), 70%–75% of pseudo-thieves were wrong (reaching 89% wrong in Round 9; @fig-v1-ssl left). Setting `tau=0.95` added zero samples (`0.2528`), while honest-only pseudo-labels (`p <= 0.15`) scored `0.2493`.
- *Label Spreading [4]:* Built a normalized affinity matrix $S = D^(-1\/2) W D^(-1\/2)$ over all 27,704 active training nodes and iterated $F(t+1) = alpha S F(t) + (1 - alpha) Y$ (`max_iter=200`). Grid search peaked at `k=100, alpha=0.5` (`0.2338` val PR-AUC, `43.0%` Top-100, `0.6753` ROC-AUC; `k=20, alpha=0.8` scored `0.1943`). Because only 250 of 27,704 graph nodes (0.90%) begin positive and thieves overlap honest customers in 13D, Laplacian diffusion caused *prior dilution* (mean transduced score `0.076–0.080`, 62%–78% false pseudo-thieves at `k=20`; @fig-v1-ssl right).

#figure(
  pairbox("/report/figures/st_01_pseudo_labels_per_round.png", "/report/figures/ls_02_transduction_analysis.png", height: 45mm),
  caption: [Self-Training confirmation bias across rounds (`tau=0.85`, left) and Label Spreading prior dilution vs. k-NN.],
) <fig-v1-ssl>

== Unsupervised Cold-Start, 100%-Label Oracle, and Diagnostics
- *Zero-Label Anomaly Detection:* *Isolation Forest* [5] (`n_estimators=200`, subsample $psi = 256$) isolates anomalies via shorter path lengths $s(x, psi) = 2^(-E[h(x)] \/ c(psi))$, hitting *`0.2259 +/- 0.0012` val PR-AUC, `43.4%` Top-100, and `68.0%` (34/50) Top-50 (7.53x random)* using zero labels. *Local Outlier Factor* [6] (comparing local reachability density against `k` neighbors; `StandardScaler, k=100`) scored `0.1427` (`25%` Top-100) and degraded under `PowerTransformer` (`0.123–0.126`).
- *100%-Label Ceiling & Post-Audit (`notebooks/10`):* Training RF (`min_samples_leaf=10`) across 10%, 25%, 50%, and 100% labels (`0.2750 -> 0.3007 -> 0.3002 -> 0.3203 +/- 0.0030` PR-AUC) revealed a `+0.067` label-scarcity gap. Post-audit diagnostics on `labelled + val` established three drivers for v2/v3 (@fig-v1-diag): (1) *5-fold CV tracks test generalization* (`k-NN 0.2296` CV ≈ `0.2267` test; `PowerTransformer + LogReg` led 13D CV at `0.2514`, `ECE 0.0078`); (2) *sigmoid calibration* slashed RF ECE from `0.3318` to `0.0094` and thresholded `VacFA` from `40.15%` to `14.86%` (`McNemar p = 7.35e-40`); and (3) *exact SHAP* [10] showed `lvl_vol_30d/std/mean` driving risk while `drop_regime_shift` triggered vacation false positives (`+0.0211` vs. `+0.0112` mean SHAP). Paired bootstrap ($B=2,000$) confirmed k-NN beat HGB ($Delta"AP"=+0.0415, p=.027$) and IF ($Delta"AP"=+0.0421, p=.012$).

#figure(
  pairbox("/report/figures/diag_01_cv_calibration.png", "/report/figures/diag_02_shap_global.png", height: 46mm),
  caption: [5-fold CV calibration comparison (left) and exact SHAP feature importance for k-NN & RF on 13 v1 features.],
) <fig-v1-diag>

// =========================================================================
// CHAPTER 6
// =========================================================================
= Model Evolution (v2–v4) and Winner Selection

== Second Generation (v2): Calibrated Boosting on 36/45 Features (`train_v2.py`)
Expanding from 13 to 36 base features (`+ raw_* + tmp_*`) vs. 45 (`+ 9 unsup_*`), we trained regularized shallow trees wrapped in 3-fold sigmoid `CalibratedClassifierCV`: leaf-wise *LightGBM* [8] (`250` trees, `num_leaves=15, max_depth=4, min_child_samples=35, lr=0.03`), depth-wise *XGBoost* [7] (`max_depth=3, min_child_weight=12`), *HistGradientBoosting*, *ExtraTrees*, `PowerTransformer + LogisticRegression`, a weighted *Soft Voting Ensemble* (45D), and *Conservative Weighted SSL* (weight `0.25` on high-confidence pseudo-labels). Ranked #1 on 5-fold CV OOF AP (`0.2564`, Val AP `0.3213`, `56%` Top-100, ROC `0.7555`, `ECE 0.0130`, `VacFA 3.28%`), *`v2_lgbm_36feat`* boosted untouched Test PR-AUC by +37% (`0.2267 -> 0.3109`), hitting *`69.0%` Test Top-100* (7.66x), `0.7614` ROC-AUC, `0.0121` ECE, and `2.73%` Test `VacFA@High`. Meanwhile, Conservative SSL (`0.2365` CV) and 45D k-NN (`0.2104`) trailed pure supervised boosting.

== Third Generation (v3): CatBoost & Stacking (`train_v3.py`)
Adding 18 `v3_*` episode/quarterly/velocity features (54 base vs. 63 with `unsup_*`), v3 introduced:
1. *CatBoost [9] (`iterations=450, depth=4, lr=0.03, l2_leaf_reg=6.0`):* Symmetric oblivious trees share split rules across every node at a given depth, resisting small-sample memorization and delivering strong uncalibrated reliability (`0.3300` Val AP, `61.0%` Val Top-100, `ECE 0.0122`).
2. *5-Model Out-of-Fold `StackingClassifier` (`v3_stacking_54feat`):* Feeds leak-free 5-fold OOF probabilities from LightGBM, CatBoost, XGBoost, HistGradientBoosting, and `PowerTransformer + LogReg` into a `LogisticRegression(C=0.5)` meta-learner.

*`v3_stacking_54feat`* led 5-fold CV OOF AP at `0.2542` (beating the rerun `v2_lgbm_36feat` `0.2441` and `v3_stacking_63feat` `0.2526`, while achieving the lowest cross-fold std `+/- 0.0491` vs. `+/- 0.0708`). Promoted to `test` (`v3_final_test_results.csv`), it delivered *`0.3254` PR-AUC (`AP=0.3263`), `0.7693` ROC-AUC, `68.0%` Top-100 (7.55x), `0.3521` F1 (`thr=0.1314`), `0.0725` Brier, `0.0227` ECE, and `3.01%` `VacFA@High` (`thr=0.3341`)*.

== Fourth-Generation Ablation and Promotion Gate (`train_v4.py`)
We evaluated 20 v4 challengers combining 14 frozen peer-residual curves (`features_v4.py`, 68D), *1,008 deterministic MiniROCKET PPV kernels* [12] (`84` length-9 `{-1,+2}` kernels x `6` dilations x `2` biases, `minirocket_classical.py`), 3-seed bagging, and *Conformal-Filtered SSL* (`v4_conformal_ssl_stack`, injecting `+1,560` Theft and `+1,200` Honest pseudo-labels passing `alpha = 0.05` at weight `0.4`). Although `v4_stack_68feat_rocket` reached `0.3409` Val AP (`62%` Top-100, `2.70%` VacFA) and `v4_conformal_ssl_stack` topped CV OOF AP (`0.2566`) while halving ECE (`0.0110`), no single candidate beat `v3_stacking_54feat` on *both* CV OOF AP (`0.2542`) and Val AP (`0.3331`), so the dual gate kept `v3_stacking_54feat` in production and `test` sealed.

== Master Model Comparison and Selection Rationale
@fig-day8 summarizes all 17 v1 models, and @tab-master compares every generation across CV, validation, and locked test splits.

#figure(
  figbox("/report/figures/day8_01_model_comparison.png", width: 72%),
  caption: [First-generation validation leaderboard across all 17 unique candidate models on 13 features (`09_model_comparison.ipynb`).],
) <fig-day8>

*Why `v3_stacking_54feat` earned production selection:*
1. *Feature engineering drove the leap (+43.5% Test PR-AUC):* Expanding from 13 to 54 behavioral descriptors raised Test PR-AUC from `0.2267` to `0.3254` and Test Top-100 hits from `50` to `68` (`+161.9%` ROI).
2. *Indirect SSL beat naive pseudo-labelling:* Hard pseudo-labels amplified 62%–78% false positives in 13D overlap, whereas unlabelled meters delivered clean value via cold-start Isolation Forest, `unsup_*` twins, drift baselines, archetypes, and Conformal-Filtered SSL (`0.0110` ECE).
3. *54 self-contained features beat 63D on stability:* Adding `unsup_*` slightly raised static Val AP (`0.3385`) but lowered CV OOF AP (`0.2526`) and widened fold std (`+/- 0.0560` vs. `+/- 0.0491`) while coupling inference to an external peer cache.
4. *Multi-family stacking minimized variance:* Blending leaf-wise, oblivious, depth-wise, histogram, and linear estimators delivered top Test PR-AUC (`0.3254`) and ROC-AUC (`0.7693`).

#figure(
  booktable(
    columns: (2.2fr, 1.4fr, 0.85fr, 0.72fr, 0.72fr, 0.72fr, 1.15fr, 0.95fr),
    align: (left, left, right, right, right, right, right, left),
    size: 8.3pt,
    raw_size: 7.6pt,
    inset_x: 3.5pt,
    header: ([Model & Version], [Paradigm (Feat)], [CV OOF AP], [Val AP], [Val T100], [*Test PR*], [*Test T100 / ROC*], [Status]),
    [`lvl_std` alone], [Single floor (1)], [n/a], [0.2527], [52.0%], [n/a], [n/a], [Floor],
    [`Isolation Forest`], [Unsup. 0-label (13)], [n/a], [0.2259], [43.4%], [n/a], [n/a], [Cold-start],
    [`Self-Training (0.85)`], [SSL pseudo-lab (13)], [n/a], [0.2114], [36.8%], [n/a], [n/a], [Rejected],
    [`Label Spreading (k=100)`], [SSL graph (13)], [n/a], [0.2338], [43.0%], [n/a], [n/a], [Rejected],
    [`RF 100% Oracle`], [All labels (13)], [n/a], [0.3203], [56.4%], [n/a], [n/a], [Ceiling],
    [`v1 k-NN, tuned`], [Supervised (13)], [0.2150], [0.2678], [58.0%], [0.2267], [50.0% / 0.6958], [v1 fallback],
    [`v2_lgbm_36feat`], [Cal. LGBM (36)], [0.2564/0.2441], [0.3213], [56.0%], [0.3109], [*69.0%* / 0.7614], [v2 fallback],
    [*`v3_stacking_54feat`*], [*5-Model Stack (54)*], [*0.2542*], [*0.3331*], [*60.0%*], [*0.3254*], [*68.0% / 0.7693*], [*LIVE PROD*],
    [`v3_stacking_63feat`], [5-Model Stack (63)], [0.2526], [0.3385], [*62.0%*], [n/a], [n/a], [Higher var.],
    [`v4_stack_68feat_rocket`], [Grid+MiniROCKET (1,076)], [0.2478], [*0.3409*], [*62.0%*], [Locked], [Locked], [Held at gate],
    [`v4_conformal_ssl_stack`], [Conf. SSL Stack (1,076)], [*0.2566*], [0.3316], [58.0%], [Locked], [Locked], [Held at gate],
  ),
  caption: [Master cross-generation leaderboard (`v2`, `v3`, `v4` CSVs; v1/val columns report `AP` / `PR-AUC` per script).],
) <tab-master>

// =========================================================================
// CHAPTER 7
// =========================================================================
= Operational Safeguards, Forensics, and Deployed System

== Calibrated Tiers, Mondrian Conformal Sets, and Forensics
Frozen `val` cutoffs partition scores into *Low* ($< 0.1314$), *Watchlist* ($[0.1314, 0.3341)$, achieving `0.3646` val / `0.3521` test F1), and *High* ($gt.eq 0.3341$, holding test `VacFA@High` to `3.01%`). `MondrianConformalClassifier` (`src/conformal.py`, `alpha = 0.10`) [11] calibrates class-conditional non-conformity quantiles on `val` (3,634 honest, 361 thieves), reaching *`90.04%` honest / `90.30%` thief coverage (`90.06%` overall)* across *Certain Honest* (`36.07%`), *Certain Theft* (`12.92%`), and *Uncertain* (`51.01%`). Every flagged meter surfaces four forensic views:
- *Tamper-onset & DZD loss (`src/forensics.py`):* Pinpoints valid changepoints (`pre >= 1.0`, `post <= 0.72 * pre`) and quantifies stolen kWh and revenue loss at `5.35 DZD/kWh`.
- *TreeSHAP, Nearest Twins & Consensus:* Exact TreeSHAP drivers, overlay against closest labelled thief/honest peers, and 3-model agreement (Stacking v3, k-NN, Isolation Forest percentile).
- *Four Theft Archetypes (`src/archetypes.py`):* K-Means (`k=4`) on labelled thieves + top 500 suspicious unlabelled meters tags *Sustained Line Bypass*, *Seasonal / Summer AC Tampering*, *Meter Unplugging & Reporting Gaps*, or *Erratic / Intermittent Toggling*.
- *Counterfactual Recourse (`src/counterfactuals.py`):* Minimal 1–2 feature behavioral shifts toward honest medians needed to clear risk.

== Budget Efficiency, Early Detection, Active Learning, and Drift
Across 50–500 visit budgets on `val` (@fig-audit), cold-start `Isolation Forest` catches `34/50` (`68.0%`, 7.53x) at Top-50, while `v3_stacking_54feat` delivers `60%` val / `68%` test Top-100 precision with only `3.09%` (`val`) and `3.01%` (`test`) vacation false alarms vs. `41.70%` for uncalibrated RF. Truncating meter histories (@tab-early) shows CatBoost reaches `44%` Top-100 after just 6 months and LightGBM reaches `55%` after 12 months. Over 6 simulated *Active Learning* rounds (+25 audits/round, +150 labels from `0.3125` Val AP; `src/active_learning.py`), `high_risk` querying caught *110 thieves* (`0.3388`) vs. *11* for random (`0.3211`), while `uncertainty` sampling caught *78 thieves* and topped validation AP at *`0.3401` (`61%` Top-100 at Round 5)* in `< 1 s` retraining. In production, `detect_batch_drift()` (`src/monitoring.py`) tracks per-feature PSI (`< 0.10` Healthy, `0.10–0.25` Moderate, $gt.eq 0.25$ Severe) and KS shifts against 2,000 training baselines.

#figure(
  pairbox("/report/figures/audit_01_budget_efficiency.png", "/report/figures/audit_02_vacation_false_alarms.png", height: 45mm),
  caption: [Thieves recovered across 50–500 visit budgets (left) and false alarms on honest vs. vacation meters (right).],
) <fig-audit>

#figure(
  booktable(
    columns: (1.0fr, 0.8fr, 1.55fr, 1.55fr, 2.1fr),
    align: (right, right, center, center, left),
    header: ([Horizon], [Months], [LightGBM Val AP (`T100`)], [CatBoost Val AP (`T100`)], [Operational Implication]),
    [180 d], [5.9], [0.2095 (40%)], [*0.2217 (44%)*], [Nearly 5x random lift within 6 months],
    [365 d], [12.0], [*0.2488 (55%)*], [0.2361 (50%)], [Well above 26% breakeven after 1 year],
    [730 d], [24.0], [*0.2788 (59%)*], [0.2726 (58%)], [YoY comparison unlocks near-full accuracy],
    [1,034 d], [34.0], [0.3239 (56%)], [*0.3300 (61%)*], [Full multi-year SGCC benchmark],
  ),
  caption: [Early-detection performance on truncated histories (`report/results/v3_early_detection_horizons.csv`).],
) <tab-early>

== Production Inference and Deployed Control Room
Every endpoint invokes `predict()` (`src/predict.py`), loading `model_v3_bundle.joblib` (`v2 -> v1` fallback), stripping `FLAG`, enforcing single-row = batch parity, flagging inactive meters `Not scorable`, and passing automated `pytest` + `TestClient` suites (`tests/`). The *18-endpoint FastAPI + Next.js 15 Control Room* (`backend/`, `frontend/`) serves 6 routes (`/` Grid Overview, `/queue` Batch Ranking & ROI export, `/inspector` forensics + SQLite case tracker `queued -> dispatched -> confirmed_theft | false_alarm` + Tamper Lab, `/active-learning`, `/models`, and `/grid-3d` WebGL2 digital twin), alongside the legacy Streamlit app and ReportLab A4 PDF dispatch ticket (`app/ticket.py`; @fig-ui).

#figure(
  pairbox("/report/figures/home_overview_clean.png", "/docs/images/meter_inspector_overview.png", height: 40mm),
  caption: [Deployed Home overview (left) and single-meter Inspector scoring `0387DD8A07E07FDA6271170F86AD9151`.],
) <fig-ui>

// =========================================================================
// CHAPTER 8
// =========================================================================
= Conclusion, Limitations, and Repository

== Summary and Utility Rollout Roadmap
Operating under a realistic 10% labelled / 90% unlabelled grid regime, strictly per-customer cleaning, 54 behavioral features, and calibrated 5-model stacking (`v3_stacking_54feat`) lifted untouched Test PR-AUC from `0.2267` (v1) to `0.3109` (v2) to *`0.3254` (v3)* (`0.7693` ROC-AUC), achieving *`68.0%` Top-100 hit rate* (7.55x random), `+161.9%` net ROI, and `3.01%` vacation false alarms, backed by `68.0%` Top-50 zero-label cold-start precision from Isolation Forest. Remaining deployment next steps are:
1. *Local grid & tariff calibration:* Recalibrate the `P75 >= 1.0` kWh gate and tariff/truck-roll costs via local pilot active learning when moving beyond SGCC (2014–2016).
2. *All-zero meters (`6.51%`):* Route the 2,759 identically zero meters through administrative vacancy checks.
3. *Substation feeder energy balance:* Combine daily kWh signatures with MV/LV transformer balance residuals and power-factor telemetry to expose constant-fraction bypasses.
4. *Watchlist residency check:* Retain the PDF ticket's quick on-site occupancy check for Watchlist dispatches (`14.09%` val vacation overlap).

== Project GitHub Repository
#takeaway[Official Source & Reproducibility Repository][
  *GitHub:* #link("https://github.com/habdeselam/smart-meter-theft-watchdog")[https://github.com/habdeselam/smart-meter-theft-watchdog]\
  Contains `src/` (cleaning, v1–v4 features, training, conformal, SHAP, drift, `predict()`), `notebooks/` (`01`–`10`), `backend/` & `frontend/` (FastAPI + Next.js 15), `app/` (Streamlit + PDF tickets), `tests/` (`pytest`), and `report/` (Typst, Markdown, CSVs, figures).
]

// =========================================================================
// REFERENCES
// =========================================================================
#heading(numbering: none, outlined: true)[References]
#set text(size: 9.8pt)
#set par(leading: 0.56em, spacing: 0.50em)

+ Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for Electricity-Theft Detection to Secure Smart Grids", _IEEE Transactions on Industrial Informatics_, 14(4), pp. 1606-1615, 2018.
+ L. Breiman, "Random Forests", _Machine Learning_, 45(1), pp. 5-32, 2001.
+ D. Yarowsky, "Unsupervised Word Sense Disambiguation Rivaling Supervised Methods", _Proceedings of ACL_, pp. 189-196, 1995.
+ D. Zhou, O. Bousquet, T. N. Lal, J. Weston, B. Schölkopf, "Learning with Local and Global Consistency", _Advances in Neural Information Processing Systems 16 (NeurIPS)_, 2004.
+ F. T. Liu, K. M. Ting, Z.-H. Zhou, "Isolation Forest", _Proceedings of IEEE ICDM_, pp. 413-422, 2008.
+ M. M. Breunig, H.-P. Kriegel, R. T. Ng, J. Sander, "LOF: Identifying Density-Based Local Outliers", _Proceedings of ACM SIGMOD_, pp. 93-104, 2000.
+ T. Chen, C. Guestrin, "XGBoost: A Scalable Tree Boosting System", _Proceedings of ACM SIGKDD_, pp. 785-794, 2016.
+ G. Ke et al., "LightGBM: A Highly Efficient Gradient Boosting Decision Tree", _Advances in Neural Information Processing Systems 30 (NeurIPS)_, 2017.
+ L. Prokhorenkova, G. Gusev, A. Vorobev, A. V. Dorogush, A. Gulin, "CatBoost: unbiased boosting with categorical features", _Advances in Neural Information Processing Systems 31 (NeurIPS)_, 2018.
+ S. M. Lundberg, S.-I. Lee, "A Unified Approach to Interpreting Model Predictions (SHAP)", _Advances in Neural Information Processing Systems 30 (NeurIPS)_, 2017.
+ V. Vovk, A. Gammerman, G. Shafer, _Algorithmic Learning in a Random World_, Springer, 2005.
+ A. Dempster, D. F. Schmidt, G. I. Webb, "MiniRocket: A Very Fast (Almost) Deterministic Transform for Time Series Classification", _Proceedings of ACM SIGKDD_, pp. 248-257, 2021.
+ F. Pedregosa et al., "Scikit-learn: Machine Learning in Python", _Journal of Machine Learning Research_, 12, pp. 2825-2830, 2011.
