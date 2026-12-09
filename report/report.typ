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

Electricity theft via meter bypassing and clandestine tapping drives revenue losses, summer transformer overloads, neighborhood outages, and electrical fire hazards across distribution grids. Because utilities inspect only a small fraction of meters, our project strictly follows unsupervised and semi-supervised learning on the 42,372-customer SGCC daily smart-meter benchmark as a *Semi-Supervised Learning (10% labelled / 90% unlabelled)* problem (`2,716` labelled vs. `24,988` unlabelled active meters alongside `39,613` total active scorable meters, with zero pure-supervised models). We engineer a leakage-free per-customer cleaning pipeline (`clean()` and `is_active()`), compress 1,035 daily columns into 54 domain behavioral features plus 9 live unlabelled-pool peer coordinates (`unsup_*`, 63 features total), and benchmark 39 SSL and unsupervised candidates across v1–v4, led by our 5-model Representation SSL stacking ensemble (`v3_stacking_63feat`) and Conformal-Filtered SSL (`v3_conformal_ssl_stack_63feat`, `v4_conformal_ssl_stack`). On the untouched 7,914-meter test split, `v3_stacking_63feat` reaches `0.3261` PR-AUC (`0.3273` AP), `0.7680` ROC-AUC, and `69.0%` Top-100 precision (7.66x random checks), holding vacation false alarms to `3.30%` and lifting 100-visit audit ROI from `-65.3%` to `+165.8%`.

#v(8pt)
#grid(
  columns: (1fr, 1fr, 1fr, 1fr),
  gutter: 8pt,
  ..((
    ("42,372", "Raw Smart Meters", "39,613 active scorable"),
    ("54 + 9", "SSL Features (63D)", "54 behavioral + 9 unlabelled"),
    ("69.0%", "Test Top-100 Hit Rate", "7.66x over random"),
    ("+165.8%", "Net Audit ROI", "+414,470 DZD / 100 visits"),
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
    [Watchdog v1 (`Self-Training SSL`, 13)], [48.0% (5.33x)], [48], [250,000], [462,240], [+212,240], [+84.9%],
    [Watchdog v2 (`Rep. SSL LogReg`, 45)], [56.0% (6.22x)], [56], [250,000], [539,280], [+289,280], [+115.7%],
    [*Watchdog v3 (`Rep. SSL Stack`, 63)*], [*69.0% (7.66x)*], [*69*], [250,000], [*664,470*], [*+414,470*], [*+165.8%*],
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
    [3. Features], [1,035 daily cols to 63 SSL], [5 behavioral families (`54`) + `unsup_*` peer geometry (`9`)], [Zero NaN/Inf, vectorized],
    [4. SSL Split], [2,716 lab / 24,988 unlab / 3,995 val / 7,914 test], [Stratified 10% labelled vs. 90% unlabelled, `test` sealed], [\~9% theft rate per split],
    [5. Modeling], [v1 (`0.2258`) to v2 (`0.2714`) to v3 (`0.3261`)], [39 SSL/Unsup models, 5-fold CV OOF AP selection, 63D Stacking], [69% Top-100, 3.30% VacFA],
    [6. Deployment], [FastAPI + Next.js 15 + PDF tickets], [Mondrian Conformal, TreeSHAP, Archetypes, Graph SSL, Drift], [`pytest` + `TestClient`],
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

== Five Live Behavioral Families and Unlabelled Peer Geometry
Across iterations v1 (13) to v2 (36) to v3 (54), every per-customer behavioral descriptor is computed strictly row-by-row with zero NaN/Inf outputs (@tab-feat-summary). Additionally, `UnsupervisedGridFeaturizer` (`src/unsupervised_features.py`) fits `PowerTransformer` and four unsupervised models (`IsolationForest(200)`, 8-component `PCA`, `MiniBatchKMeans(k=8)`, `NearestNeighbors(k=30)`) strictly on the *24,988 active `unlabelled` meters* to derive 9 peer-geometry coordinates (`unsup_*`). Combining all 54 behavioral descriptors with these 9 unlabelled-pool features into the live *63D Representation SSL space* topped 5-fold CV OOF AP in v3 Stacking (Chapter 6) while powering nearest-twin forensics.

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
    [`unsup_*` (9, live)], [`unsup_iforest_score`, `unsup_pca_recon_err`, `unsup_pca_1..4`, `unsup_kmeans_min_dist`, `unsup_kmeans_dist_ratio` (`d1/d2`), `unsup_knn30_dist`.], [Representation SSL coordinates fit strictly on 24,988 active `unlabelled` meters (`unsup_pca_3` ranks #6 SHAP) (`unsupervised_features.py`).],
  ),
  caption: [Complete taxonomy of the 63 live SSL features (54 behavioral + 9 unlabelled grid coordinates).],
) <tab-feat-summary>

#figure(
  pairbox("/report/figures/lvl_01_by_class.png", "/report/figures/features_02_correlation_matrix.png", height: 46mm),
  caption: [Log-scale separation of `lvl_*` features (left) and low inter-feature Spearman correlations among `drop_*` features (right).],
) <fig-feat-dist>

// =========================================================================
// CHAPTER 4
// =========================================================================
= Semi-Supervised Learning Setup, Splits, and Evaluation

== Semi-Supervised & Unsupervised Paradigm (10% Labelled / 90% Unlabelled)
In real distribution grids, confirmed labels exist only for the roughly 10% of meters ever visited by crews, while roughly 90% stream telemetry without ground truth (`FLAG = -1`). Strictly adhering to the mini-project specification, every deployed and benchmarked model avoids pure supervised training and instead operates under two paradigms: (1) *Semi-Supervised Learning (10% + 90%)* exploiting both the `2,716` labelled meters and the `24,988` unlabelled meters, and (2) *Unsupervised Anomaly Detection (0% labels)* fitting purely on telemetry without `FLAG`.

#v(4pt)
#takeaway[Five Unlabelled-Pool Mechanisms Explored Across v1–v4][
  (1) Wrapper *Self-Training* (`SelfTrainingClassifier`), (2) graph-based *Label Spreading* (affinity diffusion), (3) *Representation SSL* (incorporating the 9 unlabelled-pool `unsup_*` geometry coordinates into v2–v4 estimators), (4) *Conformal-Filtered SSL* (`v3_conformal_ssl_stack_63feat`, `v4_conformal_ssl_stack` at `alpha = 0.05`, cutting ECE down to `0.0072–0.0127`), and (5) *Zero-Label Intelligence* (`IsolationForest`, `LocalOutlierFactor`, `TheftArchetypeClassifier`, and PSI/KS drift baselines).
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

*Tie-inflation safeguard & selection rules:* Trapezoidal `auc(recall, precision)` inflates tied discrete predictions (`drop_zero_ratio` scored `0.256` trapezoidal PR-AUC at `0.500` ROC-AUC due to 35% ties at `0.0`). Using step-function `average_precision_score` (`AP`) and distance-weighted graph affinities eliminates inflation. Candidate selection was frozen before training: v1 selected highest `val` PR-AUC (`5`-seed mean +/- std), while v2–v4 upgraded to *5-fold Stratified CV OOF `AP`* on `labelled` (verified on `val`), with v4 requiring strict improvement on *both* CV OOF `AP` and `val` `AP` before unlocking `test`.

// =========================================================================
// CHAPTER 5
// =========================================================================
= First-Generation SSL & Unsupervised Benchmark (13 Features, v1)

First-generation experiments benchmarked 12 Semi-Supervised and Unsupervised candidate configurations on the 13 v1 features (`7 lvl_* + 6 drop_*`), spanning wrapper Self-Training, transductive Label Spreading, and zero-label outlier detection.

== Semi-Supervised Learning (Self-Training & Label Spreading)
- *Self-Training [2, 12]:* Wrapping a smoothed tree estimator inside `SelfTrainingClassifier` (`max_iter=10`) assigns hard pseudo-labels on the 24,988 unlabelled meters when $p gt.eq tau$. Auditing hidden ground truth across rounds exposed severe *confirmation bias* under bidirectional pseudo-labelling: at `tau=0.70` (`0.2086`, `34.8%` Top-100) and `tau=0.85` (`0.2114`, `36.8%` Top-100), 67%–75% of pseudo-thieves were wrong (reaching 89% wrong in Round 9; @fig-v1-ssl left). Restricting to *honest-only pseudo-labels* (`p <= 0.15` vs. `threshold=0.85`) suppressed confirmation bias, winning v1 at *`0.2493 +/- 0.0025` val PR-AUC (`44.8%` Top-100 across 5 seeds; `0.2527` single-seed `46.0%` Top-100)* and scoring *`0.2258` PR-AUC, `48.0%` Top-100 (5.33x), `0.7089` ROC-AUC, and `0.2866` F1* on `test`.
- *Label Spreading [3]:* Built a `PowerTransformer` affinity graph $S = D^(-1\/2) W D^(-1\/2)$ over all 27,704 active training nodes and iterated $F(t+1) = alpha S F(t) + (1 - alpha) Y$ (`max_iter=200`). Grid search peaked at `k=100, alpha=0.5` (`0.2338` val PR-AUC, `43.0%` Top-100, `0.6753` ROC-AUC; `k=20, alpha=0.8` scored `0.1943`, `StandardScaler k=30` scored `0.1510`). Because only 250 of 27,704 graph nodes (0.90%) begin positive and classes overlap in 13D, Laplacian diffusion caused *prior dilution* (mean transduced score `0.076–0.080`, 62%–78% false pseudo-thieves at `k=20`; @fig-v1-ssl right).

#figure(
  pairbox("/report/figures/st_01_pseudo_labels_per_round.png", "/report/figures/ls_02_transduction_analysis.png", height: 45mm),
  caption: [Self-Training confirmation bias across rounds (`tau=0.85`, left) and Label Spreading prior dilution in 13D (right).],
) <fig-v1-ssl>

== Unsupervised Cold-Start and 63D Post-Audit Diagnostics
- *Zero-Label Anomaly Detection:* *Isolation Forest* [4] (`n_estimators=200`, subsample $psi = 256$) isolates anomalies via shorter path lengths $s(x, psi) = 2^(-E[h(x)] \/ c(psi))$, hitting *`0.2259 +/- 0.0012` val PR-AUC, `43.4%` Top-100, and `68.0%` (34/50) Top-50 (7.53x random)* using zero labels (default 100 trees scored `0.2245`, `43.6%` Top-100). *Local Outlier Factor* [5] (`StandardScaler, k=100, novelty=True`) scored `0.1427` (`25.0%` Top-100; default `k=20` scored `0.1300`, `20.0%` Top-100).
- *Calibration, Statistical Significance, and Exact SHAP (`src/ssl_diagnostics.py`):* Post-audit diagnostics on the 63D SSL space (@fig-v1-diag) established three findings: (1) *5-fold CV calibration* ranks `v3_stacking_63feat` highest (`0.2819 +/- 0.0561` mean fold AP, `0.3386` Val AP, `0.0233` ECE, `3.28%` `VacFA@High`), while Conformal SSL LightGBM (`0.0083`) and LogReg (`0.0059`) reach near-zero ECE vs. unweighted wrapper Self-Training (`0.0813` ECE); (2) *paired bootstrap ($B=2,000$)* confirms `v3_stacking_63feat` significantly outperforms zero-label Isolation Forest ($Delta"AP"=+0.1172$, 95% CI `[+0.0761, +0.1606]`, Holm $p = .002$), 63D Label Spreading ($Delta"AP"=+0.0849$, Holm $p = .002$), 63D Self-Training ($Delta"AP"=+0.0257$, $p = .035$), and 63D Representation LogReg ($Delta"AP"=+0.0247$, $p = .038$); and (3) *exact TreeSHAP* [9] across all 63 features ranks `lvl_vol_30d`, `raw_longest_gap`, `lvl_std`, `raw_spike_ratio`, `tmp_autocorr_lag1`, and `unsup_pca_3` top-6 overall, with `unsup_knn30_dist` (#15) and `unsup_iforest_score` (#17) confirming the direct contribution of unlabelled peer coordinates.

#figure(
  pairbox("/report/figures/diag_01_cv_calibration.png", "/report/figures/diag_02_shap_global.png", height: 46mm),
  caption: [5-fold CV calibration curves across 63D SSL families (left) and TreeSHAP importance across 63 SSL features (right).],
) <fig-v1-diag>

// =========================================================================
// CHAPTER 6
// =========================================================================
= Model Evolution (v2–v4) and Winner Selection

== Second Generation (v2): Representation & Weighted SSL on 45 Features (`train_v2.py`)
Expanding from 13 to 45 SSL features (`36 behavioral + 9 unsup_*`), v2 trained seven SSL models: five Representation SSL estimators wrapped in 3-fold sigmoid `CalibratedClassifierCV` — `PowerTransformer + LogisticRegression(C=0.2)`, depth-wise *XGBoost* [6] (`max_depth=3, min_child_weight=12`), *HistGradientBoosting*, leaf-wise *LightGBM* [7] (`250` trees, `num_leaves=15, max_depth=4, lr=0.03`), and *ExtraTrees(400)* — plus a 4-model *Soft Voting Ensemble* (`v2_calibrated_ensemble`, CV OOF `0.2451`, Val AP `0.3246`) and *Conservative Weighted SSL* (`v2_calibrated_ssl_ensemble`, adding `p >= 0.85` / `p <= 0.04` pseudo-labels at weight `0.25`, CV OOF `0.2365`, Val AP `0.3246`, ECE `0.0137`). Selected strictly #1 by 5-fold CV OOF AP (`0.2496`, Val AP `0.3048`, `53.0%` Top-100, ROC `0.7585`, `ECE 0.0081`, `VacFA 3.09%`), *`v2_logreg_45feat`* raised untouched Test PR-AUC by +20% (`0.2258 -> 0.2714`, `AP = 0.2722`), hitting *`56.0%` Test Top-100* (6.22x), `0.7349` ROC-AUC, `0.0026` ECE, and `2.82%` Test `VacFA@High`. Meanwhile `v2_lgbm_45feat` peaked higher on static validation (`0.3254` AP, `56.0%` Top-100) but trailed on CV OOF (`0.2411`).

== Third Generation (v3): 63-Feature Representation & Conformal SSL (`train_v3.py`)
Adding 18 `v3_*` episode/quarterly/velocity features alongside the 9 unlabelled `unsup_*` features (`63` SSL features total), `train_v3.py` evaluated 13 SSL & Unsupervised models across five paradigms:
1. *5-Model Out-of-Fold `StackingClassifier` (`v3_stacking_63feat`, LIVE PROD):* Combines Representation SSL OOF probabilities from *LightGBM* [7], oblivious *CatBoost* [8] (`iterations=450, depth=4, lr=0.03, l2_leaf_reg=6.0`), *XGBoost* [6], *HistGradientBoosting*, and `PowerTransformer + LogReg(C=0.15)` via a `LogisticRegression(C=0.5)` meta-learner on all 63 SSL features.
2. *Conformal-Filtered SSL (`v3_conformal_ssl_stack_63feat`, `lgbm`, `catboost`):* Uses OOF `alpha = 0.05` non-conformity gating to inject `+1,595` confident Theft and `+1,200` confident Honest pseudo-labels from `unlabelled` at weight `w = 0.35`, pushing static Val AP to `0.3392` and halving stacking ECE (`0.0233 -> 0.0127`, CatBoost `0.0072`).
3. *Classical & Zero-Label Benchmarks:* `v3_self_training_63feat` (`0.2209` CV / `0.3129` Val AP), `v3_label_spreading_63feat` (`k=50, alpha=0.5`, `0.2042` CV / `0.2537` Val AP), `v3_lof_54feat` (`0.1406` CV / `0.1436` Val AP), and `v3_iforest_54feat` (`0.1360` CV / `0.1277` Val AP).

*`v3_stacking_63feat`* ranked #1 on 5-fold CV OOF AP at `0.2527` (`+/- 0.0561` fold std, beating `v3_logreg_63feat` `0.2508` and `v3_conformal_ssl_stack_63feat` `0.2492`). Promoted once to `test` (`v3_final_test_results.csv`), it delivered *`0.3261` PR-AUC (`AP=0.3273`), `0.7680` ROC-AUC, `69.0%` Top-100 (7.66x), `0.3521` F1 (`thr=0.1314`), `0.0724` Brier, `0.0235` ECE, and `3.30%` `VacFA@High` (`thr=0.3212`)*.

== Fourth-Generation Ablation and Promotion Gate (`train_v4.py`)
We evaluated 7 v4 SSL challengers combining 14 frozen peer-residual curves (`features_v4.py`, 77D with `unsup_*`), *1,008 deterministic MiniROCKET PPV kernels* [11] (`84` length-9 `{-1,+2}` kernels x `6` dilations x `2` biases, `minirocket_classical.py`), 3-seed bagging, and *Conformal-Filtered SSL* (`v4_conformal_ssl_stack`, injecting `+1,560` Theft and `+1,200` Honest pseudo-labels passing `alpha = 0.05` at weight `0.4`). Although `v4_bagged_stack_77feat_rocket` reached `0.3399` Val AP (`61%` Top-100, `0.7847` ROC, `3.09%` VacFA) and `v4_conformal_ssl_stack` topped CV OOF AP (`0.2566`) with `0.0110` ECE, neither beat `v3_stacking_63feat` on *both* CV OOF AP (`0.2527`) and Val AP (`0.3386`), so the strict dual gate kept `v3_stacking_63feat` live and `test` sealed.

== Master Model Comparison and Selection Rationale
@fig-day8 summarizes all 12 v1 SSL & Unsupervised models, and @tab-master compares key milestones across the 39 SSL & Unsupervised models benchmarked across v1–v4.

#figure(
  figbox("/report/figures/day8_01_model_comparison.png", width: 72%),
  caption: [First-generation validation leaderboard across all 12 SSL and Unsupervised candidate models on 13 features.],
) <fig-day8>

*Why `v3_stacking_63feat` earned production selection:*
1. *63D Representation SSL drove the leap (+44.4% Test PR-AUC over v1):* Expanding from 13 v1 features to 54 behavioral descriptors + 9 `unsup_*` peer coordinates raised Test PR-AUC from `0.2258` (`Self-Training SSL`) to `0.3261` and Test Top-100 hits from `48` to `69` (`+165.8%` ROI).
2. *Unlabelled meters worked cleanly without confirmation bias:* Naive bidirectional Self-Training (`67–75%` false pseudo-thieves) and 13D Label Spreading (`0.90%` positive prior dilution) struggled under class overlap, whereas `24,988` unlabelled meters delivered clean value via `unsup_*` representations, Conformal-Filtered SSL (`0.0072–0.0127` ECE), and cold-start Isolation Forest (`64%–68%` Top-50).
3. *Consistent CV + Validation generalization:* `v3_stacking_63feat` led 5-fold CV OOF AP (`0.2527`) while matching Conformal SSL validation accuracy (`0.3386` vs. `0.3392` Val AP) and achieving top Val Top-100 (`62.0%`).
4. *Multi-family OOF stacking minimized variance:* Blending leaf-wise, oblivious, depth-wise, histogram, and linear estimators delivered top Test PR-AUC (`0.3261`), Test Top-100 (`69.0%`), and strong calibration (`0.0235` ECE).

#figure(
  booktable(
    columns: (2.25fr, 1.45fr, 0.80fr, 0.72fr, 0.72fr, 0.72fr, 1.15fr, 0.95fr),
    align: (left, left, right, right, right, right, right, left),
    size: 8.3pt,
    raw_size: 7.6pt,
    inset_x: 3.5pt,
    header: ([Model & Version], [SSL / Unsup Paradigm], [CV OOF AP], [Val AP], [Val T100], [*Test PR*], [*Test T100 / ROC*], [Status]),
    [`lvl_std` alone], [Feature floor (1)], [n/a], [0.2527], [52.0%], [n/a], [n/a], [Floor],
    [`Isolation Forest (13D)`], [Unsup. 0-label (13)], [n/a], [0.2259], [43.4%], [n/a], [n/a], [Cold-start],
    [`Label Spreading (k=100)`], [Graph SSL (13)], [n/a], [0.2338], [43.0%], [n/a], [n/a], [v1 graph],
    [`v1 Self-Training (honest)`], [Wrapper SSL (13)], [n/a], [0.2527], [46.0%], [0.2258], [48.0% / 0.7089], [v1 fallback],
    [`v2_logreg_45feat`], [Rep. SSL LogReg (45)], [0.2496], [0.3048], [53.0%], [0.2714], [56.0% / 0.7349], [v2 fallback],
    [`v2_calibrated_ensemble`], [Rep. SSL Ensemble (45)], [0.2451], [0.3246], [55.0%], [n/a], [n/a], [v2 runner-up],
    [`v3_conformal_ssl_stack`], [Conf. SSL Stack (63)], [0.2492], [*0.3392*], [59.0%], [n/a], [n/a], [Low ECE (`0.0127`)],
    [*`v3_stacking_63feat`*], [*Rep. SSL Stack (63)*], [*0.2527*], [*0.3386*], [*62.0%*], [*0.3261*], [*69.0% / 0.7680*], [*LIVE PROD*],
    [`v4_bagged_stack_77feat_rocket`], [Rep+Rocket SSL (1,085)], [0.2498], [*0.3399*], [61.0%], [Locked], [Locked], [Held at gate],
    [`v4_conformal_ssl_stack`], [Conf+Rocket SSL (1,076)], [*0.2566*], [0.3316], [58.0%], [Locked], [Locked], [Held at gate],
  ),
  caption: [Master cross-generation leaderboard across 39 SSL & Unsupervised candidates (`v1`–`v4` CSVs; v1/val columns follow per-script `AP`/`PR-AUC`).],
) <tab-master>

// =========================================================================
// CHAPTER 7
// =========================================================================
= Operational Safeguards, Forensics, and Deployed System

== Calibrated Tiers, Mondrian Conformal Sets, and Forensics
Frozen `val` cutoffs partition scores into *Low* ($< 0.1314$), *Watchlist* ($[0.1314, 0.3212)$, achieving `0.3706` val / `0.3521` test F1), and *High* ($gt.eq 0.3212$, holding test `VacFA@High` to `3.30%`). `MondrianConformalClassifier` (`src/conformal.py`, `alpha = 0.10`) [10] calibrates class-conditional non-conformity quantiles on `val` (3,634 honest, 361 thieves), reaching *`90.04%` honest / `90.30%` thief coverage (`90.06%` overall)* across *Certain Honest* (`31.09%`), *Certain Theft* (`13.04%`), and *Uncertain* (`55.87%`). Every flagged meter surfaces four forensic views:
- *Tamper-onset & DZD loss (`src/forensics.py`):* Pinpoints valid changepoints (`pre >= 1.0`, `post <= 0.72 * pre`) and quantifies stolen kWh and revenue loss at `5.35 DZD/kWh`.
- *TreeSHAP, Nearest Twins & Consensus:* Exact TreeSHAP drivers, overlay against closest labelled thief/honest peers, and 3-model agreement (Representation SSL Stacking v3, Graph Label Spreading SSL, and zero-label Isolation Forest percentile).
- *Four Theft Archetypes (`src/archetypes.py`):* K-Means (`k=4`) on labelled thieves + top 500 suspicious unlabelled meters tags *Sustained Line Bypass*, *Seasonal / Summer AC Tampering*, *Meter Unplugging & Reporting Gaps*, or *Erratic / Intermittent Toggling*.
- *Counterfactual Recourse (`src/counterfactuals.py`):* Minimal 1–2 feature behavioral shifts toward honest medians needed to clear risk.

== Budget Efficiency, Early Detection, and Production Drift
Across 50–500 visit budgets on `val` (@fig-audit), 63D `Self-Training SSL` catches `34/50` (`68.0%`, 7.53x) and cold-start `Isolation Forest` catches `32/50` (`64.0%`, 7.08x) at Top-50, while `v3_stacking_63feat` delivers `62.0%` val (`62/100`) and `69.0%` test Top-100 precision (`156/500`, `43.2%` thief recall) with only `3.28%` (`val`) and `3.30%` (`test`) vacation false alarms. Truncating meter histories (@tab-early) shows 63D SSL CatBoost reaches `44%` Top-100 after just 6 months and 63D SSL LightGBM reaches `51%` after 12 months. In production, `detect_batch_drift()` (`src/monitoring.py`) tracks per-feature PSI (`< 0.10` Healthy, `0.10–0.25` Moderate, $gt.eq 0.25$ Severe) and KS shifts against 2,000 unlabelled baselines.

#figure(
  pairbox("/report/figures/audit_01_budget_efficiency.png", "/report/figures/audit_02_vacation_false_alarms.png", height: 45mm),
  caption: [Thieves recovered across 50–500 visit budgets (left) and vacation false alarms across SSL & Unsupervised families (right).],
) <fig-audit>

#figure(
  booktable(
    columns: (1.0fr, 0.8fr, 1.55fr, 1.55fr, 2.1fr),
    align: (right, right, center, center, left),
    header: ([Horizon], [Months], [SSL LightGBM Val AP (`T100`)], [SSL CatBoost Val AP (`T100`)], [Operational Implication]),
    [180 d], [5.9], [0.2044 (41%)], [*0.2015 (44%)*], [Nearly 5x random lift within 6 months],
    [365 d], [12.0], [*0.2469 (51%)*], [0.2298 (48%)], [Almost 2x the 26% breakeven after 1 year],
    [730 d], [24.0], [*0.2812 (58%)*], [0.2648 (55%)], [YoY comparison unlocks near-full accuracy],
    [1,034 d], [34.0], [*0.3310* (55%)], [0.3216 (*62%*)], [Full multi-year SGCC benchmark],
  ),
  caption: [Early-detection performance on truncated histories (`report/results/v3_early_detection_horizons.csv`).],
) <tab-early>

== Production Inference and Deployed Control Room
Every endpoint invokes `predict()` (`src/predict.py`), loading `model_v3_bundle.joblib` (`v2 -> v1` fallback), stripping `FLAG`, enforcing single-row = batch parity, flagging inactive meters `Not scorable`, and passing automated `pytest` + `TestClient` suites (`tests/`). The *20-endpoint FastAPI + Next.js 15 Control Room* (`backend/`, `frontend/`) serves 6 routes (`/` Grid Overview, `/methodology` SSL Methodology Lab, `/models` 39-Model Benchmark Lab, `/queue` Batch Ranking & ROI export, `/inspector` forensics + SQLite case tracker `queued -> dispatched -> confirmed_theft | false_alarm` + Tamper Lab, and `/grid-3d` WebGL2 digital twin), alongside the legacy Streamlit app and ReportLab A4 PDF dispatch ticket (`app/ticket.py`; @fig-ui).

#figure(
  pairbox("/report/figures/home_overview_clean.png", "/docs/images/meter_inspector_overview.png", height: 40mm),
  caption: [Deployed Home overview (left) and single-meter Inspector scoring `0387DD8A07E07FDA6271170F86AD9151`.],
) <fig-ui>

// =========================================================================
// CHAPTER 8
// =========================================================================
= Conclusion, Limitations, and Repository

== Summary and Utility Rollout Roadmap
Operating strictly under a 10% labelled / 90% unlabelled semi-supervised regime with zero supervised-only models, deterministic per-customer cleaning, 63 SSL features (54 behavioral + 9 unlabelled peer geometry), and calibrated 5-model stacking (`v3_stacking_63feat`) lifted untouched Test PR-AUC from `0.2258` (v1 SSL) to `0.2714` (v2 SSL) to *`0.3261` (v3 SSL)* (`0.7680` ROC-AUC), achieving *`69.0%` Top-100 hit rate* (7.66x random), `+165.8%` net ROI, and `3.30%` vacation false alarms, backed by `64.0%–68.0%` Top-50 zero-label / self-training cold-start precision. Remaining deployment next steps are:
1. *Local grid & tariff calibration:* Recalibrate the `P75 >= 1.0` kWh gate and tariff/truck-roll costs via local conformal thresholding and drift baselines when moving beyond SGCC (2014–2016).
2. *All-zero meters (`6.51%`):* Route the 2,759 identically zero meters through administrative vacancy checks.
3. *Substation feeder energy balance:* Combine daily kWh signatures with MV/LV transformer balance residuals and power-factor telemetry to expose constant-fraction bypasses.
4. *Watchlist residency check:* Retain the PDF ticket's quick on-site occupancy check for Watchlist dispatches (`14.09%` val vacation overlap).

== Project GitHub Repository
#takeaway[Official Source & Reproducibility Repository][
  *GitHub:* #link("https://github.com/habdeselam/smart-meter-theft-watchdog")[https://github.com/habdeselam/smart-meter-theft-watchdog]\
  Contains `src/` (cleaning, v1–v4 features, SSL/unsupervised training, conformal, SHAP, drift, `predict()`), `notebooks/` (EDA, behavioral, SSL & unsupervised pipelines), `backend/` & `frontend/` (FastAPI + Next.js 15), `app/` (Streamlit + PDF tickets), `tests/` (`pytest`), and `report/` (Typst, Markdown, CSVs, figures).
]

// =========================================================================
// REFERENCES
// =========================================================================
#heading(numbering: none, outlined: true)[References]
#set text(size: 9.8pt)
#set par(leading: 0.56em, spacing: 0.50em)

+ Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for Electricity-Theft Detection to Secure Smart Grids", _IEEE Transactions on Industrial Informatics_, 14(4), pp. 1606-1615, 2018.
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
