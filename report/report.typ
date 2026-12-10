// Smart Meter Electricity Theft & Consumption Anomaly Watchdog
// Concise Publication-Grade Typst Technical Report for ESI-SBA

#let navy = rgb("#0F2D5C")
#let accent_blue = rgb("#1D4ED8")
#let teal_sub = rgb("#0E5A6D")
#let amber = rgb("#C26D1F")
#let ink = rgb("#262B33")
#let muted = rgb("#5A6577")
#let rule_gray = rgb("#D6DCE5")
#let tint = rgb("#F2F6FC")
#let row_alt = rgb("#F9FBFD")

#set document(
  title: "Smart Meter Electricity Theft & Consumption Anomaly Watchdog using Semi-Supervised Learning",
  author: ("Hathout Abdeselam", "Nefsi Abdelwaheb", "Kebouchi Bouzid Imad Eddine"),
)

// Editorial serif body (10.2pt) for crisp contrast against colored sans headings
#set text(
  font: ("Libertinus Serif", "Palatino Linotype", "Georgia"),
  size: 10.2pt,
  fill: ink,
  lang: "en",
  hyphenate: true,
)
#set par(
  justify: true,
  leading: 0.66em,
  spacing: 0.82em,
)
#set heading(numbering: "1.1")

// Clean monospace for code identifiers only
#show raw.where(block: false): it => text(
  font: ("Consolas", "DejaVu Sans Mono"),
  size: 8.8pt,
  fill: navy,
  it,
)

// Table & figure defaults
#show figure.where(kind: table): set block(breakable: false)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.caption: it => block(sticky: true)[
  #set text(font: ("Segoe UI", "Calibri"), size: 9.0pt, fill: muted)
  #set par(justify: false, leading: 0.48em)
  #v(2pt)
  #strong(text(fill: accent_blue)[#it.supplement #context it.counter.display(it.numbering): ])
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
  stroke: (left: 3pt + accent_blue),
  inset: (left: 11pt, right: 11pt, top: 8pt, bottom: 8pt),
  radius: (right: 2pt),
)[
  #text(font: ("Segoe UI", "Calibri"), size: 10.2pt, weight: "bold", fill: navy)[#title]
  #v(3pt)
  #set text(size: 9.6pt, fill: ink)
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

// Distinct 3-level visual hierarchy (size, weight, color, accent rules)
#show heading: set text(hyphenate: false)

#show heading.where(level: 1): it => {
  v(20pt, weak: true)
  block(sticky: true, breakable: false, width: 100%)[
    #if it.numbering != none {
      text(font: ("Segoe UI", "Calibri"), size: 9.0pt, weight: "bold", tracking: 1.8pt, fill: amber)[
        CHAPTER #counter(heading).display()
      ]
      v(-2pt)
    }
    #text(font: ("Segoe UI", "Calibri"), size: 19.5pt, weight: "bold", fill: navy)[#it.body]
    #v(4pt)
    #block(width: 100%, stroke: (bottom: 0.75pt + rule_gray), inset: (bottom: 0pt))[
      #line(length: 48pt, stroke: 2.2pt + accent_blue)
    ]
    #v(7pt)
  ]
}

#show heading.where(level: 2): it => {
  v(14pt, weak: true)
  block(
    sticky: true,
    breakable: false,
    width: 100%,
    stroke: (left: 2.8pt + accent_blue),
    inset: (left: 8pt, top: 1.5pt, bottom: 1.5pt),
  )[
    #set text(font: ("Segoe UI", "Calibri"), size: 13.5pt, weight: "bold", fill: accent_blue)
    #set par(justify: false, leading: 0.5em)
    #if it.numbering != none {
      text(fill: navy)[#counter(heading).display(it.numbering)]
      h(6pt)
    }
    #it.body
  ]
  v(5pt, weak: true)
}

#show heading.where(level: 3): it => {
  v(10pt, weak: true)
  block(sticky: true, breakable: false)[
    #set text(font: ("Segoe UI", "Calibri"), size: 11.4pt, weight: "bold", fill: teal_sub)
    #set par(justify: false, leading: 0.5em)
    #if it.numbering != none {
      counter(heading).display(it.numbering)
      h(5pt)
    }
    #it.body
  ]
  v(5.5pt, weak: true)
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
  #line(length: 100%, stroke: 1.1pt + navy)
  #v(18pt)

  #align(center)[
    #image("/report/figures/esi_sba_logo.png", width: 58mm)
    #v(12pt)
    #text(size: 11.5pt, weight: "semibold", fill: navy)[
      École Nationale Supérieure d'Informatique Sidi-Bel-Abbès
    ]
  ]

  #v(16pt)
  #line(length: 100%, stroke: 1.1pt + navy)
  #v(18pt)

  #align(center)[
    #text(size: 22pt, weight: "bold", fill: navy)[
      #set text(hyphenate: false)
      #set par(justify: false, leading: 0.52em)
      Smart Meter Electricity Theft &\ Consumption Anomaly Watchdog
    ]\
    #v(6pt)
    #text(size: 13.5pt, weight: "semibold", fill: accent_blue)[
      #set text(hyphenate: false)
      Semi-Supervised & Unsupervised Machine Learning for Grid Audits
    ]
  ]

  #v(18pt)
  #line(length: 100%, stroke: 1.1pt + navy)
  #v(24pt)

  #text(size: 12pt, weight: "bold", fill: navy)[#underline(offset: 2.5pt, stroke: 1.0pt + amber)[Group members:]]
  #v(8pt)
  #pad(left: 12pt)[
    #set text(size: 11.5pt, fill: ink)
    #set par(justify: false, leading: 0.85em)
    Hathout Abdeselam\
    Nefsi Abdelwaheb\
    Kebouchi Bouzid Imad Eddine
  ]

  #v(18pt)
  #text(size: 12pt, weight: "bold", fill: navy)[#underline(offset: 2.5pt, stroke: 1.0pt + amber)[GitHub repository:]]
  #v(8pt)
  #pad(left: 12pt)[
    #set text(size: 10.8pt, fill: accent_blue)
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

*Project Idea & Real-World Challenge:* Electricity distribution grids lose major revenue and reliability to illegal meter bypassing and clandestine line tapping, which also overload neighborhood transformers during summer peaks and create fire hazards. When utilities inspect households at random, crews catch fewer than 9% of thieves. Worse still, on our 42,372-meter benchmark from the State Grid Corporation of China (SGCC), verified field-inspection labels exist for only 10% of customers (`2,716` meters), leaving the other 90% (`24,988` meters) completely unlabelled. Strictly following our mini-project rules, we solved this without any pure-supervised baseline—relying solely on Unsupervised and Semi-Supervised Machine Learning.

*What We Built & Explored:* We designed a strict per-customer data-cleaning pipeline that repairs timestamps, missing gaps, and meter spikes without train/test leakage, separated 2,759 all-zero inactive meters (`39,613` scorable meters remaining), and compressed 1,035 noisy daily readings into 54 intuitive behavioral features plus 9 normal-grid clues learned from the 90% unlabelled pool (63 features total). Across those features, we implemented and compared *39 Unsupervised and Semi-Supervised models* spanning three strategies: (1) spotting unusual curves with zero labels, (2) guessing or spreading labels onto unknown meters, and (3) extracting 9 unsupervised grid clues first and combining five diverse models via Stacking.

*Chosen Model & Impact:* Our chosen winner—the *Two-Stage Semi-Supervised Stacking Ensemble* (`v3_stacking_63feat`)—reached 0.3261 PR-AUC, 0.7680 ROC-AUC, and a *69.0% Top-100 hit rate* (7.66x random door-to-door checks) on 7,914 untouched test meters, while keeping false alarms on honest vacationing homes down to *3.30%* and turning 100-visit audit ROI from *-65.3%* to *+165.8%*.

#v(6pt)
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

#v(6pt)
#heading(numbering: none, outlined: false)[Contents]
#set text(font: ("Segoe UI", "Calibri"), size: 10.0pt, fill: ink)
#show outline.entry.where(level: 1): it => text(weight: "semibold", fill: navy)[#it]
#outline(title: none, indent: 1.2em, depth: 1)

#pagebreak()

// =========================================================================
// BODY MATTER (ARABIC NUMERALS + RUNNING HEADERS)
// =========================================================================
#set text(font: ("Libertinus Serif", "Palatino Linotype", "Georgia"), size: 10.2pt, fill: ink)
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
= Project Idea, Motivation, and Workflow

== The Project Idea: Why Electricity Theft Detection Matters
Electricity utilities lose substantial revenue—and grid stability—to illegal meter bypassing and direct line tapping. When a thief bypasses a meter, their true heavy loads (especially summer air conditioning) vanish from utility forecasts, causing local transformers to overheat and fail while honest customers suffer voltage drops and outages. Because only about 9% of households steal electricity, sending field inspectors door-to-door at random catches just \~9 thieves per 100 visits—meaning inspections cost far more than they recover.

Our goal in this project is to build an *explainable Machine Learning targeting system* that inspects smart-meter daily consumption histories and tells crews *which 100 homes to inspect first*—and *why* each meter looks suspicious. To make financial impact concrete (`optimize_audit_roi()` in `src/monitoring.py`), we use representative utility economics (configurable in our dashboard): 1,800 kWh recovered per caught thief at 5.35 DZD/kWh (9,630 DZD gross recovery) versus 2,500 DZD per field visit. Under those costs, inspections must hit at least *26.0% precision* just to break even (@tab-roi).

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
  caption: [Financial impact of a 100-visit inspection campaign (9,630 DZD recovered/thief, 2,500 DZD/visit).],
) <tab-roi>

== Two Core Machine Learning Challenges We Had to Solve
Building a trustworthy detector on smart-meter readings required overcoming two practical traps:
- *Challenge 1 — Most meters have unknown labels (10% labelled / 90% unlabelled):* Field crews only inspect a tiny fraction of homes, so 90% of training meters carry no label (`?`). Instead of throwing away 24,988 meters as pure-supervised training does, our project explores how *Unsupervised* and *Semi-Supervised Learning* can put all those unlabelled meters to work.
- *Challenge 2 — Honest vacations mimic electricity theft:* A household whose electricity usage drops for three weeks might be tampering with their meter—or they might simply be away on summer holiday. Pure anomaly detectors flag both equally. A good model must distinguish *temporary dips that recover* from *sustained bypasses or erratic toggling*.

#block(sticky: true)[
== End-to-End Project Workflow (What We Built Step by Step)
@tab-roadmap walks through the six stages of our pipeline from raw noisy CSV readings to field-ready inspection tickets.
]

#figure(
  booktable(
    columns: (1.15fr, 2.30fr, 2.35fr),
    align: (left, left, left),
    header: ([Stage], [What We Did], [Why It Matters in ML]),
    [1. Data Audit], [Verified SHA-256 archive checksum on 42,372 SGCC customers across 1,034 days.], [Prevented ID-label mismatch bugs seen in corrupted public mirrors.],
    [2. Cleaning], [Applied strict per-customer `clean()` rules and separated 2,759 all-zero inactive meters (`is_active()`).], [Repaired spikes/gaps safely with zero train/test leakage and identical single-row scoring.],
    [3. Features], [Turned 1,035 daily columns into 54 customer behaviors + 9 unlabelled-grid clues (`63` total).], [Solved phase-unaligned tampering and gave models clear, interpretable clues.],
    [4. SSL Split], [Split active meters into 10% `labelled` (2,716), 90% `unlabelled` (24,988), `val` (3,995), `test` (7,914).], [Matched real utility scarcity while keeping the validation & test sets untouched.],
    [5. Modeling], [Tested 39 models across 3 Unsupervised / SSL approaches; selected Two-Stage Stacking.], [Beat all baselines cleanly (`69%` Top-100 hits, only `3.30%` vacation false alarms).],
    [6. Deployment], [Built FastAPI + Next.js Control Room with 3D Meter Twin, TreeSHAP, Conformal verdicts & PDF tickets.], [Explains every alert in plain terms so field inspectors know why a meter was flagged.],
  ),
  caption: [Six-stage Machine Learning workflow from raw SGCC meters to deployed field tools.],
) <tab-roadmap>

// =========================================================================
// CHAPTER 2
// =========================================================================
= Understanding and Cleaning the Smart-Meter Data

== The SGCC Dataset and Data Integrity Check
We built and evaluated our project on the State Grid Corporation of China (SGCC) daily smart-meter benchmark [1]: *42,372 electricity customers* (`CONS_NO`), recorded daily from 1 January 2014 to 31 October 2016, with verified ground-truth inspection labels (`FLAG`): *3,615 confirmed thieves (8.53%)* and *38,757 honest users (91.47%)*—roughly one thief for every eleven honest households (@fig-dq-balance-spikes left).

Before writing a single model, we verified the raw dataset's SHA-256 checksum (`99F8FD31...69B9B7`). This caught an important real-world data pitfall: a widely shared Kaggle copy (`bensalem14/sgcc-dataset`) silently scrambled 6,190 customer IDs against their labels, which would invalidate any model trained on it.

== Step-by-Step Data Cleaning Strategy
Inspecting the raw CSV (`notebooks/01_eda_and_cleaning.ipynb`) uncovered five serious data defects. Cleaning smart-meter time series is tricky because careless global fixes—such as deleting zero days or computing one average cap across all customers—either erase real theft clues or leak test data into training. @tab-cleaning summarizes each problem and how our `clean()` pipeline repairs it strictly *one meter at a time*.

#figure(
  booktable(
    columns: (1.25fr, 2.05fr, 2.50fr),
    align: (left, left, left),
    header: ([Data Problem], [What We Found in Raw Data], [How `clean()` Fixes It Safely]),
    [1. Scrambled Dates], [Date headers sorted alphabetically (`1/1`, `1/10`, `1/2`), and `2016-09-18` was missing globally.], [Parsed real calendar dates, sorted chronologically, and reindexed all 1,035 days cleanly.],
    [2. Invalid Negatives], [Possible negative sensor glitches in live utility feeds.], [Converted any `< 0` value to missing (`NaN`) first so glitches never skew averages.],
    [3. Extreme Spikes], [Glitch readings reached `800,003 kWh` (naive `mean+3std` fails because the spike itself inflates `std`).], [Excluded each customer's top 1% before computing `mean + 3 std` caps (`800k -> 8.1 kWh`; fleet max `27,180`).],
    [4. Missing Gaps (25.7%)], [`18.55%` late installations (Jan 2016 rollout wave) plus `7.16%` blackouts (12.4% thieves vs 7.4% honest).], [Filled interior gaps linearly, padded leading/trailing edges with customer median, recorded gap stats before filling.],
    [5. Exact Zeros (17.8%)], [Spiked to 32.7% on New Year (`2014-01-31`); thieves had fewer zero days (12.0% vs 18.5%).], [Kept exact zeros intact so genuine unoccupied-home periods are never erased.],
  ),
  caption: [Five raw data defects found in SGCC and our leakage-free per-customer repair rules.],
) <tab-cleaning>

*Why strictly per-customer cleaning & an activity gate (`is_active()`):* Computing caps and medians strictly inside each customer's own row guarantees *zero train/test leakage* and means scoring one uploaded meter in production produces the exact same result as scoring the full batch. Finally, `is_active()` isolates *2,759 meters (6.51%)* that read identically zero across all 1,035 days (empty/uninhabited meters containing only 1.74% thieves). Because flat all-zero signals cannot be ranked meaningfully from kWh alone, they are routed to administrative vacancy checks (`Not scorable`), leaving *39,613 active scorable meters*.

#figure(
  pairbox("/report/figures/dq_04_class_balance.png", "/report/figures/dq_03_spike_capping.png", height: 42mm),
  caption: [SGCC class imbalance (`8.53%` thieves, left) and how trimmed capping fixes extreme meter spikes without distortion (right).],
) <fig-dq-balance-spikes>

#figure(
  pairbox("/report/figures/dq_01_first_reading_dates.png", "/report/figures/dq_02_missing_per_day.png", height: 42mm),
  caption: [Customer meter installation waves (left) and daily missing-reading spikes across the 1,035-day timeline (right).],
) <fig-dq-dates>

#figure(
  pairbox("/report/figures/dq_05_before_cleaning.png", "/report/figures/dq_06_before_after_cleaning.png", height: 42mm),
  caption: [Four problem meters before cleaning (left) and after deterministic `clean()` repair (right).],
) <fig-cleaning>

== What Distinguishes a Thief from an Honest Customer?
Visualizing and testing non-test meters (`notebooks/01b_behaviour_analysis.ipynb`, keeping the 8,475 test meters sealed) revealed four clear behavioral archetypes (@fig-behav-profiles):
1. *Steady Honest Household:* Stable day-to-day usage with gentle summer cooling increases.
2. *Honest Vacationing Household:* Drops near zero for 2–4 weeks while away, then *recovers cleanly* back to its normal baseline.
3. *Sustained Line Bypass (Thief):* Drops sharply on a tampering date (often `-30%` to `-75%`) and *stays suppressed* month after month—even across peak summer seasons.
4. *Erratic / Intermittent Toggling (Thief):* Switches an illegal bypass on and off repeatedly, creating high day-to-day volatility and reporting gaps.

Three clear patterns stood out quantitatively (all statistically confirmed at Mann-Whitney $p < 10^(-7)$): thieves exhibit higher median daily consumption (*8.43 vs. 5.30 kWh/day*—heavier users have more incentive to steal), *more than double the missing-reading rate* (21.5% vs. 9.5%), and *nearly four times longer continuous low-usage streaks* (median longest drop *15 days vs. 4 days*).

#figure(
  figbox("/report/figures/behaviour_01_examples_4_profiles.png", width: 78%),
  caption: [Four real SGCC daily curves illustrating honest steady use, recovering vacation dip, sustained bypass, and erratic tampering.],
) <fig-behav-profiles>

// =========================================================================
// CHAPTER 3
// =========================================================================
= Turning Daily Readings into Meaningful ML Features

== Why We Do Not Feed 1,035 Raw Daily Columns Directly
A tempting shortcut is to feed all 1,035 daily electricity columns directly into a machine learning model. We avoided this because it fails for four practical reasons:
- *Date alignment mismatch:* Customer A starts bypassing in March 2015 while Customer B starts in July 2016; raw calendar-column models cannot recognize that both did the exact same thing on different dates.
- *Severe overfitting risk:* With only 250 labelled thieves in our training split, 1,035 raw columns encourage models to memorize specific dates instead of general theft behavior.
- *Late-start cohorts:* Customers installed in January 2016 lack 2014–2015 history, whereas behavioral summaries adapt seamlessly to any active span.
- *Inspector interpretability:* Utility engineers need clear reasons such as *"usage dropped 45% after June and never recovered"*, not *"Column `2015/06/14` had weight `-0.03`"*.

== Our 6 Feature Groups (54 Behavioral + 9 Grid Clues)
Instead of raw calendar columns, we engineered *54 per-customer behavioral features* across three iterations (v1: 13 -> v2: 36 -> v3: 54), plus *9 unsupervised grid clues (`unsup_*`)* learned strictly from the 24,988 unlabelled meters (`src/unsupervised_features.py`). @tab-feat-summary explains what question each feature group answers in plain English.

#figure(
  booktable(
    columns: (1.25fr, 2.35fr, 2.20fr),
    align: (left, left, left),
    size: 8.6pt,
    raw_size: 7.8pt,
    inset_x: 4.5pt,
    header: ([Feature Group (Count)], [What Question It Answers], [How It Helps Catch Theft]),
    [`lvl_*` (7, v1)], [How large and erratic is this customer's typical daily load (mean, median, spread, rolling jitter)?], [Flags heavy, volatile electricity consumers; 30-day volatility (`lvl_vol_30d`) ranks \#1 in SHAP.],
    [`drop_*` (6, v1)], [Does consumption drop for long stretches, and does it recover afterward?], [Key vacation filter: honest trips recover (`~1.0x`), whereas bypasses stay low or toggle wildly.],
    [`raw_*` (6, v2)], [How often were readings missing, exact zero, or glitch spikes *before* cleaning?], [Captures meter unplugging, tamper blackouts (12.4% thieves vs 7.4% honest), and late starts.],
    [`tmp_*` (17, v2)], [When did a sharp step-down drop happen (CUSUM), and did usage fall vs. the same month last year?], [Detects tampering regardless of calendar date while canceling natural summer AC heatwaves via YoY checks.],
    [`v3_*` (18, v3)], [How many separate drop episodes happened, and did partial consumption cut in half (under 50%)?], [Exposed partial bypasses (e.g., shunting 1 of 2 phases) and repeated intermittent tampering.],
    [`unsup_*` (9, live)], [How far is this meter from normal grid shapes, clusters, and nearest peers across 24,988 unknown meters?], [Gives the classifier a "grid reference map" learned with zero labels (`unsup_pca_3` ranks \#6 SHAP).],
  ),
  caption: [The 63 live features organized into 5 behavioral groups (54 features) plus 9 unlabelled grid clues.],
) <tab-feat-summary>

#v(2pt)
#takeaway[Key ML Lesson: Better Features Drove the Biggest Gain][
  Expanding from 13 basic features to 63 domain-informed behavioral and unlabelled-grid features raised untouched test precision from *48.0% to 69.0%* Top-100 hits—demonstrating that engineering the right domain signals (especially changepoint drops, year-over-year weather control, and unlabelled grid geometry) mattered even more than switching classifier families.
]

#figure(
  pairbox("/report/figures/lvl_01_by_class.png", "/report/figures/features_02_correlation_matrix.png", height: 46mm),
  caption: [Class separation in daily consumption scale/spread (left) and low redundancy across drop-pattern features (right).],
) <fig-feat-dist>

// =========================================================================
// CHAPTER 4
// =========================================================================
= Semi-Supervised Setup, Data Split, and Evaluation Metrics

== The 10% Labelled / 90% Unlabelled Setup and Fair Split
To faithfully mirror a real utility where field inspections are scarce, `make_split(labels, seed=42)` (`src/split.py`) divides the 42,372 SGCC meters into four stratified partitions preserving the \~9% theft rate across every group (@fig-split, @tab-split). Only *10% of the training pool (`labelled`: 2,716 active meters)* keeps visible answers (`Thief` or `Honest`). For the remaining *90% of training meters (`unlabelled`: 24,988 active meters)*, ground-truth answers are completely hidden (`?`). Every single model trains on these exact same partitions while the `test` split remains strictly locked until final evaluation.

#figure(
  figbox("/report/data_split_architecture.png", width: 92%),
  caption: [Stratified 4-way split separating 10% verified labels (`2,716`), 90% unknown meters (`24,988`), validation (`3,995`), and sealed test (`7,914`).],
) <fig-split>

#figure(
  booktable(
    columns: (1.0fr, 0.70fr, 0.72fr, 0.88fr, 1.15fr, 2.15fr),
    align: (left, right, right, right, right, left),
    header: ([Partition], [Total], [All-Zero], [*Active*], [Active Thieves], [Role in the Pipeline]),
    [`labelled`], [2,966], [250], [*2,716*], [250 (9.20%)], [10% training pool; only labels visible during training & 5-fold CV],
    [`unlabelled`], [26,693], [1,705], [*24,988*], [Hidden (2,243 true)], [90% training pool; used without labels for grid clues & SSL],
    [`val`], [4,238], [243], [*3,995*], [361 (9.04%)], [Compare candidate models, tune cutoffs, calibrate confidence],
    [`test`], [8,475], [561], [*7,914*], [713 (9.01%)], [Locked final holdout evaluated once per milestone champion],
    [*Fleet Total*], [*42,372*], [*2,759*], [*39,613*], [*3,567* (+48 inact.)], [Complete SGCC customer fleet],
  ),
  caption: [Exact customer and active-thief counts across all four partitions (`split.csv`).],
) <tab-split>

== Why Accuracy Fails and How We Measure Success
Because 91.5% of meters in SGCC are honest, *classification accuracy is misleading*: a useless model that calls every single home "Honest" achieves 91.5% accuracy while catching zero thieves. Instead, we judge every model on how accurately it *ranks real thieves at the very top of the dispatch list* while leaving honest vacationers alone (@tab-metrics).

#figure(
  booktable(
    columns: (1.3fr, 2.75fr, 1.75fr),
    align: (left, left, left),
    header: ([Metric], [Plain Meaning], [Why It Matters]),
    [`PR-AUC` / `AP`], [How well real thieves rank above honest users across score thresholds (random = 0.090)], [Primary benchmark for unbalanced theft data (5-fold CV & validation)],
    [`Top-100 Hits`], [How many of the top 100 highest-risk alerts are true thieves], [Direct field-crew hit rate (random = 9%; breakeven = 26%)],
    [`F1` (val cutoff)], [Balance between precision and recall at the frozen Watchlist threshold], [Controls Watchlist dispatch volume],
    [`ROC-AUC`], [Global ranking separation across the entire fleet], [Overall discrimination summary],
    [`Brier` & `ECE`], [Whether predicted probabilities match real theft frequencies (lower is better)], [Prevents overconfident alerts (a 70% alert truly means \~70% risk)],
    [`VacFA@High`], [False-alarm rate across 518 honest holiday dips (`>=14d` drop that recovers)], [Protects honest traveling families from unnecessary inspections],
  ),
  caption: [Operational evaluation metrics (`src/evaluation.py`) used consistently across all 39 models.],
) <tab-metrics>

#v(4pt)
#takeaway[Simple Model Selection Rule][
  Every candidate model is compared via *5-fold cross-validation Average Precision (`AP`)* on the `2,716` labelled meters and confirmed on the `3,995` validation meters (using step-function `AP` so tied probabilities never inflate scores). Alert cutoffs (`Watchlist` / `High`) are frozen on validation, and the sealed test set is evaluated *only once*.
]

// =========================================================================
// CHAPTER 5
// =========================================================================
= The Three Machine Learning Approaches and Training Strategy

Following our project requirement, zero pure-supervised baselines (which ignore unlabelled meters) were kept or deployed. Instead, we built and tested *39 Unsupervised and Semi-Supervised models* organized into three intuitive ways of handling our 10% known / 90% unknown dataset.

== How the Three Approaches Work (Step by Step)

=== Approach 1: Unsupervised Learning (0% Labels — "Spot the Weird Meters")
This approach ignores all Thief and Honest labels completely and only looks for households whose behavior looks unusual compared to the crowd. We tested two classic outlier algorithms: *Isolation Forest* [4] (which isolates rare patterns quickly using random threshold splits) and *Local Outlier Factor (LOF)* [5] (which flags meters sitting far away from nearby peer homes). *Strength:* works on Day 1 with zero labels. *Weakness:* honest unusual households—such as large villas or traveling families—also look statistically "weird", creating false alarms.

=== Approach 2: Guessing or Spreading Labels onto the 90% Unknown Meters
This approach uses our 2,716 known meters to guess or propagate labels onto the 24,988 unknown (`?`) meters, then trains a model on the expanded pool. We tested three variants:
1. *Self-Training* [2, 12]: trains a classifier on the 2,716 known meters, predicts on the 24,988 unknown meters, and whenever confidence reaches 85% or higher, adds those guesses (*pseudo-labels*) into the training set and repeats.
2. *Label Spreading* [3]: builds a similarity network connecting every meter to its `k` closest neighbors and lets known labels flow across links like ink until every unknown meter receives a risk score.
3. *Conformal-Filtered SSL* [10]: runs Self-Training *only after* each guessed meter passes a strict 95% mathematical confidence test (`alpha = 0.05`)—accepting just 2,795 clean unknown meters (1,595 Thief + 1,200 Honest), rejecting \~22,000 ambiguous ones, and weighting real verified labels higher during training.

*Core risk of Approach 2:* Whenever thief and honest patterns overlap slightly, early wrong guesses snowball during retraining—unless a strict certainty filter blocks them.

#block(breakable: false, width: 100%)[
=== Approach 3 (Chosen): 9 Normal-Grid Clues + 5-Model Stacking
Guessing "Thief" or "Honest" labels on unknown meters (Approach 2) creates errors whenever honest and thief profiles overlap. Instead, Approach 3 uses the 24,988 unknown meters for a safer job: *learning what normal electricity usage looks like across the grid*, and then combining five specialist models to score each meter:

#v(3pt)
#block(breakable: false, width: 100%)[
  #set text(font: ("Segoe UI", "Calibri"), size: 8.4pt, fill: ink)
  #set par(justify: false, leading: 0.45em)
  #grid(
    columns: (1fr, auto, 1fr, auto, 1fr),
    gutter: 5pt,
    align: center + horizon,
    box(width: 100%, fill: rgb("#FFF8F0"), stroke: (top: 2pt + amber, rest: 0.5pt + rule_gray), inset: 7pt, radius: 2pt)[
      #text(size: 8.8pt, weight: "bold", fill: amber)[Stage 1 · Unsupervised]\
      #v(2pt)
      24,988 unknown meters (0 labels)\
      PCA · K-Means · IForest · 30-NN\
      #text(weight: "semibold", fill: navy)[Outputs 9 normal-grid clues]
    ],
    text(size: 14pt, weight: "bold", fill: accent_blue)[→],
    box(width: 100%, fill: tint, stroke: (top: 2pt + teal_sub, rest: 0.5pt + rule_gray), inset: 7pt, radius: 2pt)[
      #text(size: 8.8pt, weight: "bold", fill: teal_sub)[Combined Meter Profile]\
      #v(2pt)
      54 behavioral features\
      \+ 9 normal-grid clues\
      #text(weight: "semibold", fill: navy)[\= 63 features per meter]
    ],
    text(size: 14pt, weight: "bold", fill: accent_blue)[→],
    box(width: 100%, fill: tint, stroke: (top: 2pt + accent_blue, rest: 0.5pt + rule_gray), inset: 7pt, radius: 2pt)[
      #text(size: 8.8pt, weight: "bold", fill: accent_blue)[Stage 2 · 5-Model Stacking]\
      #v(2pt)
      2,716 known meters (10%)\
      LGB · CB · XGB · HGB · LR\
      #text(weight: "semibold", fill: navy)[1 judge blends votes → Risk %]
    ],
  )
]
]
#v(4pt)

1. *Stage 1 — Learn "Normal" From the 90% Unknown Meters (Unsupervised, 0 Labels):*
   We feed only the 24,988 unlabelled meters (using zero labels) into four unsupervised tools: *PCA* (learns typical daily usage shapes and deviation — 5 clues), *K-Means* (measures distance to normal household groups — 2 clues), *Isolation Forest* (overall weirdness score — 1 clue), and *30-Nearest Neighbors* (distance to the 30 most similar meters — 1 clue). Appending these *9 normal-grid clues* to each customer's *54 behavioral features* gives every meter *63 features* describing both its own habits and how unusual it looks compared to the rest of the grid.
2. *Stage 2 — Combine 5 Specialist Models via Stacking (on the 10% Known Meters):*
   Using all 63 features, we train five different models on the 2,716 known meters (*LightGBM* [7], *CatBoost* [8], *XGBoost* [6], *HistGradientBoosting*, and *Logistic Regression*). For any customer, each model gives its own theft probability (for example: 72%, 68%, 75%, 65%, and 58%). Because each model has different strengths and blind spots, a final *Logistic Regression judge (meta-learner)* learns how much weight to give each model and blends their five votes into one reliable theft risk score.

== How We Trained Models and Kept Every Comparison Fair
#takeaway[Three Approaches in One Sentence Each][
  - *Approach 1 (Unsupervised):* Ignore labels completely—just flag the weirdest consumption curves.\
  - *Approach 2 (Pseudo-Label / Graph SSL):* Guess or spread labels onto the 90% unknown meters, then train on both.\
  - *Approach 3 (Grid Clues + Stacking — Chosen):* Learn 9 normal-grid clues from the 90% unknown meters, then combine 5 specialist models on all 63 clues.
]

To ensure every result reflects genuine generalization rather than accidental leakage, our training pipeline enforces four strict rules across all 39 models:
- *Step-by-step 5-fold cross-validation:* Every classifier trains and generates out-of-fold predictions across 5 stratified folds on the 2,716 known meters before checking untouched validation meters.
- *Zero data leakage:* Unsupervised Stage 1 grid models (`unsup_*`) fit strictly on the 24,988 unlabelled meters; feature scalers fit only inside training folds; validation and test sets never enter any training step.
- *Progressive iteration:* We started on 13 basic features (12 models across Approaches 1 and 2), expanded to 45 features (7 models), scaled to 63 features (13 models), and even benchmarked 7 deep time-series *MiniROCKET* [11] challengers (1,008 convolution kernels, 39 models total).
- *Probability calibration:* Sigmoid calibration aligns output probabilities with real theft odds so a 60% score genuinely means \~60% risk and vacation dips avoid high-risk flags.

// =========================================================================
// CHAPTER 6
// =========================================================================
= Model Evaluation, Test Results, and Why Our Chosen Model Won

== What Happened When We Tested All Three Approaches
We evaluated all 39 candidates using 5-fold cross-validation and confirmed results on the 3,995-meter validation set. @fig-day8 compares the initial 13-feature leaderboard across Approaches 1 and 2, while @tab-master contrasts representative champions across all three approaches and feature generations.

#figure(
  figbox("/report/figures/day8_01_model_comparison.png", width: 55%, height: 86mm),
  caption: [Validation PR-AUC across the 12 initial Approach 1 and Approach 2 models on 13 features.],
) <fig-day8>

#figure(
  booktable(
    columns: (2.55fr, 1.42fr, 0.74fr, 0.68fr, 0.68fr, 0.74fr, 0.90fr),
    align: (left, left, right, right, right, right, left),
    size: 8.2pt,
    raw_size: 7.2pt,
    inset_x: 3.5pt,
    header: ([Model (Plain Name / ID)], [Approach (Features)], [5-Fold CV AP], [Val AP], [Val T100], [Val `VacFA`], [Outcome]),
    [Single-feature floor\ `lvl_std`], [Simple benchmark (1)], [n/a], [0.2527], [52.0%], [n/a], [Sanity floor],
    [Local Outlier Factor\ `LOF`], [Approach 1: Unsup. (13)], [n/a], [0.1427], [25.0%], [n/a], [Weak local match],
    [Isolation Forest\ `(tuned)`], [Approach 1: Unsup. (13)], [n/a], [0.2259], [43.4%], [n/a], [Cold-start (`64%` T50)],
    [Label Spreading\ `k=100`], [Approach 2: Graph SSL (13)], [n/a], [0.2338], [43.0%], [n/a], [Prior dilution],
    [Self-Training, honest-only\ `threshold=0.85`], [Approach 2: Self-Train (13)], [n/a], [0.2527], [46.0%], [n/a], [Best 13-feat SSL],
    [Two-Stage SSL LogReg\ `v2_logreg_45feat`], [Approach 3: Grid+ML (45)], [0.2496], [0.3048], [53.0%], [3.09%], [Best 45-feat model],
    [Two-Stage SSL Ensemble\ `v2_calibrated_ensemble`], [Approach 3: Grid+ML (45)], [0.2451], [0.3246], [55.0%], [3.09%], [45-feat runner-up],
    [Conformal SSL Stack\ `v3_conformal_ssl_stack_63feat`], [Approach 2: Conformal (63)], [0.2492], [*0.3392*], [59.0%], [3.47%], [Lowest ECE (`0.0127`)],
    [*Two-Stage SSL Stacking*\ *`v3_stacking_63feat`*], [*Approach 3: Grid+Stack (63)*], [*0.2527*], [*0.3386*], [*62.0%*], [*3.28%*], [*CHOSEN WINNER*],
    [MiniROCKET + Bagged Stack\ `v4_bagged_stack_77feat_rocket`], [Approach 3 + Rocket (1,085)], [0.2498], [*0.3399*], [61.0%], [3.09%], [Held at gate],
    [MiniROCKET + Conformal Stack\ `v4_conformal_ssl_stack`], [Approach 2 + Rocket (1,076)], [*0.2566*], [0.3316], [58.0%], [3.09%], [Held at gate],
  ),
  caption: [Validation comparison across all three approaches (39 candidates tested; `T100` = thieves found per 100 visits).],
) <tab-master>

Testing all three strategies revealed three important Machine Learning insights (@fig-v1-ssl, @fig-v1-diag):
- *Lesson 1 — Why Approach 1 works best as a zero-label backup:* Pure Isolation Forest detected 64%–68% thieves in the top 50 cold-start alerts without seeing a single label, making it valuable when a brand-new utility has zero inspections. However, without examples of real thieves, it cannot reliably tell a 3-week honest holiday apart from a sustained bypass (`0.2259` Val AP).
- *Lesson 2 — Why naive pseudo-labels failed and how Conformal filtering rescued Approach 2:* In basic Self-Training (`>= 85%`), 67%–89% of meters guessed as "thieves" turned out to be honest—teaching the classifier false alarms (*confirmation bias*, @fig-v1-ssl left). Likewise, Label Spreading saw its 9% thief signal washed out by the 91% honest neighborhood majority (*prior dilution*, @fig-v1-ssl right). Restricting Self-Training to honest-only guesses eliminated bias (`0.2527` Val AP), and adding our 95% Conformal filter (`Conformal SSL`) boosted precision sharply (`0.3392` Val AP).
- *Lesson 3 — Why Approach 3 (`9 Grid Clues + Stacking`) beat every alternative:* Extracting 9 normal-grid clues from the 24,988 unlabelled meters gave our 5-model Stacking ensemble a stable map of normal household behavior. Approach 3 Stacking statistically outperformed Isolation Forest ($Delta"AP"=+0.1172, p=0.002$) and 63-feature Label Spreading ($Delta"AP"=+0.0849, p=0.002$) in paired bootstrap tests ($B=2,000$), while TreeSHAP [9] confirmed (`unsup_pca_3` rank \#6, `unsup_knn30_dist` \#15) that the unlabelled grid clues directly strengthened decisions (@fig-v1-diag).

#figure(
  pairbox("/report/figures/st_01_pseudo_labels_per_round.png", "/report/figures/ls_02_transduction_analysis.png", height: 40mm),
  caption: [Approach 2 diagnostics: Self-Training false-thief snowball (left) and Label Spreading honest-majority dilution (right).],
) <fig-v1-ssl>

#figure(
  pairbox("/report/figures/diag_01_cv_calibration.png", "/report/figures/diag_02_shap_global.png", height: 40mm),
  caption: [Probability calibration reliability (left) and top TreeSHAP features combining customer behaviors with `unsup_*` grid clues (right).],
) <fig-v1-diag>

== Final Results on 7,914 Unseen Test Meters
After locking hyperparameters and alert thresholds on validation, we evaluated each milestone winner *exactly once* on the 7,914 unseen test meters (713 real thieves, 9.01% base rate). As summarized in @tab-test-results, each engineering generation consistently increased real catch rate and campaign profitability.

#figure(
  booktable(
    columns: (2.30fr, 0.90fr, 1.05fr, 0.85fr, 0.85fr, 1.05fr),
    align: (left, right, right, right, right, right),
    size: 8.6pt,
    raw_size: 7.8pt,
    header: ([Test Strategy (Untouched 7,914 Meters)], [Test PR-AUC], [Test Top-100 (Lift)], [Test ROC], [Test `VacFA`], [100-Visit Net ROI]),
    [Random door-to-door checks], [0.0901], [\~9.0% (1.00x)], [0.5000], [n/a], [-65.3% (-163k DZD)],
    [Best Classical SSL (`Self-Training, honest`, 13 feat)], [0.2258], [48.0% (5.33x)], [0.7089], [n/a], [+84.9% (+212k DZD)],
    [Best 45-Feat Approach 3 (`LogReg`, 45 feat)], [0.2714], [56.0% (6.22x)], [0.7349], [*2.82%*], [+115.7% (+289k DZD)],
    [*Chosen: Approach 3 Stacking (`v3_stacking_63feat`)*], [*0.3261* (`0.3273` AP)], [*69.0% (7.66x)*], [*0.7680*], [3.30%], [*+165.8% (+414k DZD)*],
  ),
  caption: [Final untouched test performance across milestones (7,914 active meters; `v3_stacking_63feat` F1 = 0.3521, ECE = 0.0235).],
) <tab-test-results>

== Our Final Chosen Model and Why It Is the Best
#v(4pt)
#takeaway[Final Chosen Model: Two-Stage Semi-Supervised Stacking Ensemble (`v3_stacking_63feat`)][
  Stage 1 (`PCA`, `K-Means`, `Isolation Forest`, and `30-NN`) learns 9 normal-grid clues from the 24,988 unknown meters and joins them with 54 behavioral features (63 total). Stage 2 combines five diverse specialist models (*LightGBM*, *CatBoost*, *XGBoost*, *HistGradientBoosting*, and *Logistic Regression*) through a *Logistic Regression judge*—catching *69.0% of thieves per 100 visits* (7.66x random), keeping vacation false alarms at *3.30%*, and delivering *+165.8% net ROI*.
]

Four clear reasons explain why this model beat all 38 alternatives:
1. *Best verified balance of precision and field catch rate:* Ranked \#1 in 5-fold cross-validation (`0.2527` AP) among 63-feature candidates and lifted untouched test PR-AUC by `+44.4%` over Classical Self-Training (`0.2258 -> 0.3261`), catching *69 real thieves out of every 100 inspections*.
2. *Uses the 90% unknown meters safely with zero guess mistakes:* Unlike Self-Training or Label Spreading, Stage 1 never writes noisy `Thief / Honest` pseudo-labels onto ambiguous meters—eliminating confirmation bias by design.
3. *Blending 5 diverse model families reduces blind spots and vacation errors:* Trees capture sharp drop interactions while scaled Logistic Regression tracks smooth linear shifts; combining them calibrates probabilities (`0.0235` ECE) and holds false alarms on traveling households at 3.30%.
4. *Why the 1,085-feature MiniROCKET and Conformal challengers were not chosen:* Promotion required beating our winner on *both* cross-validation and validation sets simultaneously. MiniROCKET + Bagged Stack edged validation by just `+0.0013` AP (`0.3399` vs `0.3386`) while dropping on CV (`0.2498`) and exploding complexity 17x (`1,085` vs `63` features). Keeping the leaner 63-feature Stacking model gave better generalization, speed, and explainability.

// =========================================================================
// CHAPTER 7
// =========================================================================
= Putting the Model Into Practice: Explainability and Deployed App

== Making Predictions Trustworthy and Explainable for Field Crews
A black-box percentage alone is not useful to a field technician. For every inspected meter, our production pipeline (`src/forensics.py`) turns the raw probability into six practical, trustworthy explanations:
- *Actionable Risk Tiers:* Freezes validation thresholds to sort customers into *Low Risk* (`< 13.1%`), *Watchlist* (`13.1%–32.1%`), and *High Risk* (`>= 32.1%`, holding test vacation false alarms to 3.30%).
- *Mathematical Certainty Guard (Mondrian Conformal):* Calibrates \~90% class-conditional confidence guarantees (`alpha = 0.10`, reaching 90.04% honest and 90.30% thief coverage on validation) [10], tagging each prediction as *Certain Honest* (31.1%), *Certain Theft* (13.0%), or *Uncertain — Needs Audit* (55.9%) so crews know when a second check is needed.
- *Exact Tamper Date & Revenue Loss Estimator:* Scans smoothed daily series for step-down drops (`post <= 72%` of pre-drop usage) and estimates both total kWh stolen and financial DZD loss.
- *Why Was This Meter Flagged? (TreeSHAP & Counterfactuals):* Computes per-customer TreeSHAP driver bars [9] showing *which features* pushed risk up or down, alongside a "What-If" diagnosis showing the minimal behavior change needed to clear Watchlist.
- *Theft Type & 3-Approach Cross-Check:* K-Means (`k=4`) classifies suspicious patterns into four intuitive behaviors (*Sustained Line Bypass*, *Seasonal / Summer AC Tampering*, *Meter Unplugging & Reporting Gaps*, or *Erratic / Intermittent Toggling*) and compares Stacking v3 side by side against Approach 2 Graph SSL and Approach 1 Isolation Forest to surface zero-day anomalies.

== Audit Budget Efficiency, Early Detection, and Drift Monitoring
As field budgets scale from 50 to 500 visits on validation (@fig-audit), 63-feature `Self-Training SSL` catches 34/50 (`68.0%`) and cold-start `Isolation Forest` catches 32/50 (`64.0%`) at Top-50, while `v3_stacking_63feat` reaches `62.0%` val and `69.0%` test Top-100 precision (`156/500`, 43.2% recall). Even for newly installed meters (@tab-early), 63-feature SSL reaches *44% Top-100 precision after just 6 months* and *51% after 12 months* (nearly 2x the 26% breakeven threshold). In live production, `detect_batch_drift()` (`src/monitoring.py`) tracks Population Stability Index (PSI) and Kolmogorov–Smirnov shifts against 2,000 baseline meters to warn engineers if grid usage patterns shift.

#figure(
  pairbox("/report/figures/audit_01_budget_efficiency.png", "/report/figures/audit_02_vacation_false_alarms.png", height: 40mm),
  caption: [Thieves recovered as crew visit budget grows (left) and false-alarm rates on 518 vacationing honest homes (right).],
) <fig-audit>

#figure(
  booktable(
    columns: (1.0fr, 0.8fr, 1.55fr, 1.55fr, 2.1fr),
    align: (right, right, center, center, left),
    header: ([Horizon], [Months], [SSL LightGBM Val AP (`T100`)], [SSL CatBoost Val AP (`T100`)], [Operational Implication]),
    [180 d], [5.9], [0.2044 (41%)], [*0.2015 (44%)*], [Nearly 5x random lift within 6 months],
    [365 d], [12.0], [*0.2469 (51%)*], [0.2298 (48%)], [Almost 2x the 26% breakeven after 1 year],
    [730 d], [24.0], [*0.2812 (58%)*], [0.2648 (55%)], [Year-over-year checks unlock near-full accuracy],
    [1,034 d], [34.0], [*0.3310* (55%)], [0.3216 (*62%*)], [Full multi-year SGCC benchmark],
  ),
  caption: [Early-detection accuracy when scoring meters with shorter historical windows.],
) <tab-early>

== Deployed Interactive Control Room
Everything trained in this project runs live inside a 20-endpoint *FastAPI + Next.js 15 Control Room* (`backend/`, `frontend/`, verified end-to-end by `pytest` + `TestClient`, alongside a printable ReportLab A4 field inspection ticket via `app/ticket.py` and legacy Streamlit explorer). The web console opens directly onto the *Meter Forensic Inspector* (`/` and `/inspector`, featuring curated showcase meters, drag-and-drop meter switching, an interactive 3D smart meter twin, daily changepoint chart, TreeSHAP explanation, and SQLite audit case tracking), and links to *Grid Overview* (`/overview`), *Data & SSL Study* (`/methodology`), *Drift & Model Lab* (`/models`), *Audit Queue & ROI Optimizer* (`/queue`), and *3D Grid Feeder Twin* (`/grid-3d`) (@fig-ui).

#figure(
  pairbox("/report/figures/home_overview_clean.png", "/docs/images/meter_inspector_overview.png", height: 36mm),
  caption: [Deployed Control Room: Grid Overview metrics (left) and Meter Forensic Inspector view (right).],
) <fig-ui>

// =========================================================================
// CHAPTER 8
// =========================================================================
= Key ML Lessons Learned, Limitations, and Conclusion

== What We Learned About Machine Learning
Building, auditing, and deploying this system taught our team four lasting lessons beyond classroom theory:
1. *Data integrity and leakage prevention matter before any model training:* Auditing raw data saved us from a corrupted public dataset split (6,190 misaligned IDs), while strictly per-customer cleaning prevented test leakage and ensured single-meter scoring matches batch scoring 100%.
2. *Domain-informed feature engineering beats raw columns and model complexity:* Translating domain realities (vacation recovery, year-over-year summer comparisons, step-down CUSUM drops, and partial phase drops) into 63 clean features delivered far larger gains than throwing 1,000+ raw or synthetic columns at complex models.
3. *Extracting structure from unlabelled data is safer than guessing noisy labels:* When honest and fraudulent classes overlap and labels are imbalanced (9%), forcing hard pseudo-labels onto unknown meters causes confirmation bias—whereas learning normal grid geometry (Stage 1) lifts accuracy consistently.
4. *Good ML models in production need calibration, explanations, and false-alarm guards:* Field teams cannot act on raw probabilities alone; pairing Stacking with Conformal certainty, TreeSHAP explanations, and vacation-safe thresholds turns an academic score into a practical utility tool.

== Conclusion, Limitations, and Next Steps
Operating strictly under an Unsupervised and Semi-Supervised 10% labelled / 90% unlabelled regime with zero pure-supervised models, our *Two-Stage Semi-Supervised Stacking Ensemble* (`v3_stacking_63feat`) lifted untouched Test PR-AUC from 0.2258 (Classical Self-Training) to *0.3261* (0.7680 ROC-AUC), achieving *69.0% Top-100 catch rate* (7.66x random), *+165.8% net ROI*, and *3.30% vacation false alarms*. Four realistic limitations guide future utility rollout:
- *Local grid recalibration:* Tariff costs and the 1.0 kWh active threshold should be recalibrated on local utility baselines outside SGCC (2014–2016).
- *All-zero meters (6.51%):* The 2,759 flat-zero accounts still require administrative occupancy checks to verify whether premises are genuinely vacant.
- *Substation energy balance:* Pairing smart-meter curves with MV/LV transformer feeder totals and voltage/power-factor readings can expose small constant-fraction bypasses.
- *On-site residency check:* Watchlist alerts should keep the PDF ticket's quick occupancy check during field visits.

== Project GitHub Repository
#takeaway[Official Source & Reproducibility Repository][
  *GitHub:* #link("https://github.com/habdeselam/smart-meter-theft-watchdog")[https://github.com/habdeselam/smart-meter-theft-watchdog]\
  Contains `src/` (cleaning, v1–v4 features, SSL/unsupervised training, conformal, SHAP, drift, `predict()`), `notebooks/` (EDA, behavioral, SSL & unsupervised pipelines), `backend/` & `frontend/` (FastAPI + Next.js 15), `app/` (Streamlit + PDF tickets), `tests/` (`pytest`), and `report/` (Typst, Markdown, CSVs, figures).
]

// =========================================================================
// REFERENCES
// =========================================================================
#heading(numbering: none, outlined: true)[References]
#set text(size: 9.4pt)
#set par(leading: 0.48em, spacing: 0.38em)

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
