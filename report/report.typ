// Smart Meter Electricity Theft & Consumption Anomaly Watchdog
// Publication-grade Typst technical report for ESI-SBA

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

// Editorial serif body + modern sans headings & tables
#set text(
  font: ("Libertinus Serif", "Palatino Linotype", "Georgia"),
  size: 10pt,
  fill: ink,
  lang: "en",
  hyphenate: true,
)
#set par(
  justify: true,
  leading: 0.66em,
  spacing: 0.88em,
)
#set heading(numbering: "1.1")

// Clean monospace for code identifiers only (no web pill boxes)
#show raw.where(block: false): it => text(
  font: ("Consolas", "DejaVu Sans Mono"),
  size: 8.4pt,
  fill: rgb("#1B365D"),
  it,
)

// Table & figure defaults (keep short tables intact; glue top captions to table body)
#show figure.where(kind: table): set block(breakable: false)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.caption: it => block(sticky: true)[
  #set text(font: ("Segoe UI", "Calibri"), size: 8.3pt, fill: muted)
  #set par(justify: false, leading: 0.5em)
  #v(2pt)
  #strong(text(fill: navy)[#it.supplement #context it.counter.display(it.numbering): ])
  #it.body
  #v(3pt)
]

// Reusable academic booktabs table helper
#let booktable(columns: auto, align: auto, size: 8.1pt, raw_size: 7.7pt, inset_x: 5pt, header: (), ..rows) = {
  set text(font: ("Segoe UI", "Calibri"), size: size, fill: ink)
  set par(justify: false, leading: 0.48em)
  show raw.where(block: false): it => text(
    font: ("Consolas", "DejaVu Sans Mono"),
    size: raw_size,
    fill: rgb("#1B365D"),
    it,
  )
  table(
    columns: columns,
    align: align,
    inset: (x: inset_x, y: 4.2pt),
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
  #text(font: ("Segoe UI", "Calibri"), size: 8.8pt, weight: "bold", fill: navy)[#title]
  #v(3pt)
  #set text(size: 9.4pt, fill: ink)
  #body
]

// Framed figure helper
#let figbox(path, width: 92%, height: auto) = box(
  stroke: 0.45pt + rgb("#DCE2EC"),
  inset: 3pt,
  radius: 1.5pt,
  fill: white,
)[#image(path, width: width, height: height, fit: "contain")]

#let pairbox(p1, p2, height: 55mm) = grid(
  columns: (1fr, 1fr),
  gutter: 10pt,
  figbox(p1, width: 100%, height: height),
  figbox(p2, width: 100%, height: height),
)

// Heading typography & chapter transitions
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  v(3mm)
  if it.numbering != none {
    text(font: ("Segoe UI", "Calibri"), size: 8.3pt, weight: "bold", tracking: 1.4pt, fill: amber)[
      CHAPTER #counter(heading).display()
    ]
    v(-2pt)
  }
  text(font: ("Segoe UI", "Calibri"), size: 15.5pt, weight: "bold", fill: navy)[#it.body]
  v(3pt)
  line(length: 100%, stroke: 0.85pt + navy)
  v(7pt)
}

#show heading.where(level: 2): it => {
  v(1.1em, weak: true)
  set text(font: ("Segoe UI", "Calibri"), size: 11.2pt, weight: "bold", fill: navy)
  block(breakable: false)[#it]
  v(0.35em, weak: true)
}

#show heading.where(level: 3): it => {
  v(0.85em, weak: true)
  set text(font: ("Segoe UI", "Calibri"), size: 9.8pt, weight: "bold", fill: rgb("#2B446E"))
  block(breakable: false)[#it]
  v(0.25em, weak: true)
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
  margin: (left: 23mm, right: 23mm, top: 25mm, bottom: 24mm),
  numbering: "i",
  header: none,
  footer: context {
    line(length: 100%, stroke: 0.45pt + rule_gray)
    v(4pt)
    grid(
      columns: (1fr, auto),
      text(font: ("Segoe UI", "Calibri"), size: 8pt, fill: muted)[ESI-SBA · Smart Meter Theft Watchdog],
      text(font: ("Segoe UI", "Calibri"), size: 8pt, fill: muted)[#counter(page).display("i")],
    )
  },
)
#counter(page).update(1)

#heading(numbering: none, outlined: true)[Executive Summary]

Electricity theft via meter bypassing and clandestine line tapping causes financial losses, summer distribution transformer overloads, neighborhood power outages, under-voltage events, and electrical fire hazards across electricity distribution utilities worldwide. Although modern smart meters record daily consumption across tens of thousands of households, physical field inspections remain slow and expensive. With a natural theft prevalence near 8.5% to 9.0%, random door-to-door checks lose money on every campaign and frequently alienate honest subscribers who travel or leave homes vacant during summer holidays.

This report documents our end-to-end *Semi-Supervised Learning (SSL)* pipeline built on the 42,372-customer State Grid Corporation of China (SGCC) daily smart-meter benchmark, from raw data auditing through production deployment. Because utility operators only possess verified field labels for a small fraction of meters, our methodology explicitly models a *10% labelled / 90% unlabelled* grid regime (2,716 active labelled meters alongside 24,988 active unlabelled meters). First, we enforce strict per-customer data cleaning (`clean()`) and an activity filter (`is_active()`) that isolates 39,613 scorable meters without cross-customer leakage. Second, we compress each 1,035-day time series into 54 domain-grounded behavioral features across five categories (`lvl_*`, `drop_*`, `raw_*`, `tmp_*`, `v3_*`), augmented by 9 unlabelled grid-geometry coordinates (`unsup_*`) learned solely from the unlabelled pool. Third, we evaluate 17 first-generation models across Semi-Supervised (Self-Training, Label Spreading), Supervised (10%-label baselines), and Unsupervised cold-start tracks, followed by Conservative Weighted SSL, Conformal-Filtered SSL (`v4_conformal_ssl_stack`), unlabelled theft-archetype clustering, drift baselines, and human-in-the-loop Active Learning, alongside calibrated gradient boosting and 5-model out-of-fold stacking (`v3_stacking_54feat`). On the untouched 7,914-meter test split, the production model achieves 0.3254 PR-AUC, 0.7693 ROC-AUC, and 68.0% precision in the Top-100 inspection queue (7.55 times random checks), keeping false alarms on vacationing honest meters to 3.01% and turning a 100-visit utility audit campaign from a -65.3% loss into a +161.9% net return on investment.

#v(10pt)
#grid(
  columns: (1fr, 1fr, 1fr, 1fr),
  gutter: 8pt,
  ..((
    ("42,372", "Raw Smart Meters", "39,613 active scorable"),
    ("54", "Engineered Features", "5 per-customer families"),
    ("68.0%", "Test Top-100 Hit Rate", "7.55x over random"),
    ("+161.9%", "Net Audit ROI", "+404,840 DZD / 100 visits"),
  ).map(((val, lbl, sub)) => box(
    width: 100%,
    stroke: (top: 1.5pt + navy, bottom: 0.5pt + rule_gray),
    fill: tint,
    inset: 8pt,
  )[
    #text(font: ("Segoe UI", "Calibri"), size: 14pt, weight: "bold", fill: navy)[#val]\
    #text(font: ("Segoe UI", "Calibri"), size: 8pt, weight: "bold", fill: ink)[#lbl]\
    #text(font: ("Segoe UI", "Calibri"), size: 7.3pt, fill: muted)[#sub]
  ]))
)

#pagebreak()

#heading(numbering: none, outlined: false)[Contents]
#set text(font: ("Segoe UI", "Calibri"), size: 9.2pt)
#outline(title: none, indent: 1.4em, depth: 2)

// =========================================================================
// BODY MATTER (ARABIC NUMERALS + RUNNING HEADERS)
// =========================================================================
#set page(
  paper: "a4",
  margin: (left: 23mm, right: 23mm, top: 25mm, bottom: 24mm),
  numbering: "1",
  header: context {
    let cur = here().page()
    let chaps = query(selector(heading.where(level: 1)))
    let is_chap_start = chaps.any(h => h.location().page() == cur)
    if not is_chap_start {
      let prev = chaps.filter(h => h.location().page() < cur)
      let chap_title = if prev.len() > 0 { prev.last().body } else { [Technical Report] }
      grid(
        columns: (1fr, auto),
        text(font: ("Segoe UI", "Calibri"), size: 8pt, weight: "bold", tracking: 0.5pt, fill: navy)[
          #smallcaps[Smart Meter Theft Watchdog]
        ],
        text(font: ("Segoe UI", "Calibri"), size: 8pt, style: "italic", fill: muted)[#chap_title],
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
      text(font: ("Segoe UI", "Calibri"), size: 8pt, fill: muted)[
        ESI-SBA · Machine Learning Mini-Project · Semi-Supervised Learning
      ],
      text(font: ("Segoe UI", "Calibri"), size: 8pt, weight: "bold", fill: navy)[
        #counter(page).display("1")
      ],
    )
  },
)
#counter(page).update(1)

// =========================================================================
// CHAPTER 1
// =========================================================================
= Business Motivation and Value for Electricity Utilities

== Why Electricity Theft Detection Matters
Electricity distribution utilities worldwide face persistent operational and financial strain from clandestine line tapping and meter bypassing. As smart metering rolls out across urban and semi-urban feeders, utilities collect millions of daily kilowatt-hour (kWh) readings. Without automated ranking, however, field inspectors still rely on manual tips or uniform door-to-door checks that recover very little stolen energy relative to technician labor costs.

We selected this topic because theft detection sits directly at the intersection of utility economics, grid stability, and public safety. Unmetered consumption creates four connected problems on the low-voltage network:

- *Summer transformer overloads and neighborhood power outages:* Households bypassing a meter face zero marginal electricity price and tend to run heavy appliances, particularly multiple air conditioners during peak summer heatwaves. Because that load never registers on billing data, neighborhood MV/LV distribution transformers appear lightly loaded in planning tools while physically overheating and tripping during peak afternoons.
- *Fire and electrocution hazards:* Informal bypass wiring often skips circuit breakers and proper earthing, causing phase imbalances, arcing faults, domestic fires, and electrocution risks for residents and utility crews.
- *Under-voltage and generation fuel waste:* Unbilled taps depress feeder voltage, damaging appliances owned by honest paying households while burning extra natural gas in power generation plants without revenue recovery.
- *Unsustainable inspection costs:* Because real theft prevalence is typically around 8.5% to 9.0% (8.53% in the SGCC benchmark), inspecting 100 meters at random uncovers roughly 9 thieves and fails to cover truck-roll expenses.

== Quantifying Financial ROI for Power Utilities
To evaluate the business case concretely rather than purely through abstract classification scores, we modeled representative utility unit economics (configurable for any tariff and currency; illustrated here in DZD) inside `optimize_audit_roi()` (`src/monitoring.py`):

- *Estimated energy recovered per caught thief:* 1,800 kWh
- *Average residential tariff:* 5.35 DZD per kWh, yielding 9,630 DZD gross recovery per detected thief
- *Cost per physical field visit:* 2,500 DZD per truck roll
- *Economic breakeven hit rate:* 2,500 / 9,630 = 26.0% detection precision required to break even

At a 9.0% natural base rate, random checks fall well below the 26.0% breakeven line and lose money on every inspection wave. Ranking meters with our machine learning pipeline transforms the exact same 100-visit technician budget into a net revenue-recovery engine, as summarized in @tab-roi.

#figure(
  booktable(
    columns: (2.2fr, 1.1fr, 0.9fr, 1.1fr, 1.2fr, 1.2fr, 0.8fr),
    align: (left, right, right, right, right, right, right),
    header: (
      [100-Visit Inspection Strategy],
      [Hit Rate (Test)],
      [Thieves Caught],
      [Visit Cost (DZD)],
      [Gross Recovery (DZD)],
      [Net Profit (DZD)],
      [Net ROI],
    ),
    [Random door-to-door checks], [~9.0% (1.00x)], [~9], [250,000], [86,670], [-163,330], [-65.3%],
    [Watchdog v1 (`k-NN`, 13 features)], [50.0% (5.55x)], [50], [250,000], [481,500], [+231,500], [+92.6%],
    [*Watchdog v3 (`Stacking`, 54 features)*], [*68.0% (7.55x)*], [*68*], [250,000], [*654,840*], [*+404,840*], [*+161.9%*],
  ),
  caption: [Financial impact of a 100-meter field inspection campaign under representative utility unit economics (9,630 DZD recovered per thief, 2,500 DZD per visit).],
) <tab-roi>

== Honest Operational Scope on Power Outages
A fair engineering report must state clearly what a machine learning model can and cannot prevent. Our detector helps reduce power cuts *indirectly*, especially ahead of summer peak demand: by flagging _Seasonal / Summer AC Tampering_ and _Sustained Line Bypass_ profiles early, utility field crews can inspect and regularize hidden heavy loads before heatwaves overload local transformers. Removing illegal wiring also reduces line short-circuits and improves feeder capacity measurements.

At the same time, predictive analytics does not automatically disconnect a tap; outages decline only once technicians execute the dispatch queue on site. Likewise, this system addresses theft-induced feeder overloads and illegal-tap faults rather than outages caused by storms, aging cables, scheduled maintenance, or generation shortfalls.

== The Core Domain Challenge: Separating Vacations from Bypasses
Flagging every sudden drop in electricity consumption creates an immediate operational trap. Honest households travel during summer holidays, close secondary homes, or experience temporary occupancy changes. Their consumption falls sharply for several weeks and then returns to normal once the family comes home. Accusing honest customers wastes crew visits and erodes public trust. Throughout this project, separating *temporary drops that recover* from *prolonged or erratic tampering* serves as our primary domain constraint.

== End-to-End Transformation Overview
@tab-roadmap traces the six engineering stages that carry 42,372 raw daily smart-meter series into field-ready predictions and inspection workflows.

#figure(
  booktable(
    columns: (1.1fr, 1.7fr, 2.2fr, 1.5fr),
    align: (left, left, left, left),
    header: ([Pipeline Stage], [Data Transformation], [Core Engineering Principle], [Verification]),
    [1. Raw Ingestion], [42,372 x 1,036 raw CSV], [SHA-256 verification against authors' original SGCC archive], [100% ID integrity],
    [2. Cleaning & Gate], [42,372 x 1,035 daily matrix to 39,613 active], [Strictly per-customer `clean()`, zeros kept, 2,759 all-zero excluded], [Single-meter = batch parity],
    [3. Features], [1,035 daily columns to 54 base features], [5 behavioral families (`lvl_`, `drop_`, `raw_`, `tmp_`, `v3_`)], [Zero NaN/Inf, fast vectorized],
    [4. SSL Split], [2,716 lab / 24,988 unlab / 3,995 val / 7,914 test], [Stratified 10% labelled vs. 90% unlabelled, `test` sealed], [~9% thief ratio in all splits],
    [5. Model Evolution], [v1 (0.2267) to v2 (0.3109) to v3 (0.3254)], [5-fold CV OOF AP selection, calibration, 5-model Stacking], [68% Test Top-100, 3.01% VacFA],
    [6. Deployment], [FastAPI + Next.js Control Room & PDF tickets], [Mondrian Conformal sets, TreeSHAP, Archetypes, Drift, Active Learning], [Automated `pytest` + `TestClient`],
  ),
  caption: [Six-stage architecture converting raw SGCC smart-meter streams into verified inspection decisions.],
) <tab-roadmap>

// =========================================================================
// CHAPTER 2
// =========================================================================
= Raw Data, Quality Audit, and Cleaning Pipeline

== The SGCC Benchmark Dataset and Integrity Audit
We train and evaluate our system on the State Grid Corporation of China (SGCC) dataset published by Zheng et al. [1]. The dataset contains 42,372 residential and commercial electricity subscribers identified by unique `CONS_NO` hashes, 1,034 daily kWh columns covering 1 January 2014 through 31 October 2016, and a ground-truth binary field-inspection label `FLAG` (1 for confirmed theft, 0 for honest). Out of 42,372 meters, 3,615 are confirmed thieves (8.53%) and 38,757 are honest (91.47%), roughly one thief for every 10.7 honest customers (@fig-class-balance).

Before running a single experiment, we verified the raw archive byte for byte using its cryptographic checksum (`SHA-256: 99F8FD315626B1F729A9A03A97CB52ED097AB4D43E5771E21554C9E0C369B9B7`). Auditing alternative public downloads revealed that a popular Kaggle re-upload (`bensalem14/sgcc-dataset`) silently detached and misaligned 6,190 `CONS_NO` identifiers onto wrong rows and labels. Because our deployed inspection application queries meters directly by `CONS_NO`, using the verified original GitHub release was essential.

#figure(
  figbox("/report/figures/dq_04_class_balance.png", width: 64%),
  caption: [Class balance in SGCC (8.53% thieves vs. 91.47% honest). Calling every customer honest scores 91.5% accuracy while catching zero thieves.],
) <fig-class-balance>

== Five Raw Data Problems and Deterministic Cleaning Rules
Raw utility telemetry is messy. Rather than applying blind global imputation, we audited every data-quality flaw in `notebooks/01_eda_and_cleaning.ipynb` and checked whether each artifact differed between honest meters and thieves, ensuring that cleaning never erased real theft clues.

=== Alphabetical Date Ordering and Missing Calendar Day
In `data/raw/data.csv`, date headers are ordered alphabetically as strings (`2014/1/1`, `2014/1/10`, `2014/1/11`, ..., `2014/1/2`), scrambling chronological order and breaking any rolling average, autocorrelation, or step-down calculation. Additionally, one calendar day (`2016-09-18`) is missing globally across all customers. Rule 1 parses column names to timestamps via `pd.to_datetime(..., format="%Y/%m/%d")`, sorts columns chronologically from oldest to newest, and reindexes onto the complete 1,035-day daily calendar (`2014-01-01` to `2016-10-31`), converting `2016-09-18` into a proper missing value (`NaN`).

=== Negative Readings
Although SGCC itself contains no negative entries, production utility uploads can contain meter-reset glitches or negative sentinel codes. Rule 2 converts any value below 0 into `NaN` first, before outlier capping or gap filling, so negative artifacts never distort customer medians or variances.

=== Extreme Meter Spikes (Up to 800,003 kWh)
While 99% of SGCC readings stay below 69.8 kWh, transmission glitches create severe single-day outliers reaching 800,003 kWh: 5,571 customers record a maximum above 10 times their median, and 1,214 exceed 100 times their median. We tested three per-customer capping thresholds in @tab-spikes.

#figure(
  booktable(
    columns: (2.8fr, 1.1fr, 2.1fr),
    align: (left, right, right),
    header: ([Per-Customer Cap Rule], [Readings Capped], [Worst Customer (Median 3.55 kWh) Capped At]),
    [Standard `mean + 2 std`], [3.87%], [56,889 kWh (spike corrupts mean and std)],
    [Standard `mean + 3 std`], [1.20%], [~84,800 kWh (spikes survive untouched)],
    [*Robust `mean + 3 std` (excluding top 1%)*], [*1.82%*], [*8.1 kWh (cleanly removes outlier)*],
  ),
  caption: [Comparison of three per-customer spike-capping rules. Ignoring each meter's top 1% before computing mean and standard deviation prevents extreme outliers from inflating their own cap.],
) <tab-spikes>

Standard `mean + 3 std` fails precisely where needed because an 800,003 kWh glitch inflates that meter's own standard deviation past the spike itself. Computing the trimmed mean and standard deviation after ignoring the customer's top 1% readings resolves this cleanly while capping thieves and honest meters at nearly identical rates (1.83% vs. 1.79%). Rule 3 applies this trimmed cap before interpolation so a gap beside a glitch never interpolates from an inflated reading (@fig-spikes).

#figure(
  figbox("/report/figures/dq_03_spike_capping.png", width: 88%),
  caption: [The three customers with the largest raw consumption spikes before and after applying the per-customer trimmed `mean + 3 std` cap.],
) <fig-spikes>

=== Missing Readings (25.7% of Cells): Late Starts vs. Transmission Gaps
Auditing the 25.7% missing (`NaN`) cells revealed two distinct mechanisms shown in @fig-dq-dates:

- *Late meter installations (18.55% of all cells):* Smart-meter deployment happened in two waves (January 2014 and over 12,000 new meters in January 2016), leaving long leading `NaN` stretches before a customer's first reading.
- *Real post-installation gaps (7.16% of all cells):* Transmission outages or meter disconnections after activation, including three grid-wide bad days (`2016-09-18` at 100%, `2014-10-03` at 99.96%, and `2014-03-19` at 50.75%), plus 5 completely empty meters.

Thieves also exhibit substantially more real post-install gaps than honest subscribers (12.4% vs. 7.4% of active days), showing that missingness itself carries predictive information. Rule 4 handles the two gap types differently: interior gaps bounded on both sides by valid readings are filled via *linear interpolation* (7.06% of cells), whereas leading late-start stretches and trailing gaps receive the *customer's own median* (18.64% of cells), avoiding artificial zeros before installation that would mimic step-ups. Completely empty customers receive 0 (0.01%).

#figure(
  pairbox("/report/figures/dq_01_first_reading_dates.png", "/report/figures/dq_02_missing_per_day.png", height: 52mm),
  caption: [Smart-meter rollout waves by first reading date (left) and daily missingness spikes across the SGCC fleet (right).],
) <fig-dq-dates>

=== Exact Zero Readings (17.8% of Measured Days)
Exactly 17.8% of measured readings equal 0.0 kWh (2,109 customers are always zero; 14,504 never record zero), peaking at 32.7% on `2014-01-31` during Chinese New Year travel. Thieves record *fewer* zero days than honest households (12.0% vs. 18.5%), and only 1.6% of always-zero meters are thieves. Zero readings largely reflect unoccupied homes rather than partial bypasses, so Rule 5 keeps all exact zeros untouched.

== The Strict `clean()` Contract and the Activity Gate (`is_active()`)
To prevent validation or test leakage and guarantee exact parity between batch training and single-meter live scoring, `clean()` enforces four rules:
1. Every computation (spike cap, median, interpolation) uses only that customer's own readings, never cross-customer statistics.
2. `FLAG` is dropped immediately so no downstream step can inspect the target.
3. Execution order is fixed: `sort dates -> negatives to NaN -> trimmed 3 std cap -> interior linear interpolation -> edge median -> 0`.
4. No global scaling occurs inside `clean()`; distance and linear models fit their own scalers strictly on training folds.

Across 42,372 customers, `clean()` finishes in roughly 20 seconds and lowers the fleet maximum from 800,003 kWh to 27,180 kWh (a genuine large industrial consumer whose median is 14,880 kWh). @fig-cleaning illustrates representative profiles before and after cleaning.

#figure(
  pairbox("/report/figures/dq_05_before_cleaning.png", "/report/figures/dq_06_before_after_cleaning.png", height: 56mm),
  caption: [Four problem customers (late start, internal gaps, zeros, extreme spike) before cleaning (left) and after `clean()` (right).],
) <fig-cleaning>

*Activity gate (`is_active()`):* Once cleaned, exactly 2,759 meters (6.51%) contain only zeros: the 2,109 always-zero meters, the 5 empty meters, and 645 ultra-low meters (typically $< 0.2$ kWh) whose tiny values fall below their own cap. Because all 2,759 zero rows are mathematically identical (containing 48 thieves, or 1.74%), no classifier can separate them from daily kWh alone. `is_active()` labels them `Not scorable`, leaving *39,613 active scorable meters* used identically across training, validation, and testing.

== Behavioral Discovery on the Non-Test Pool
To inform feature design without leaking test data, `notebooks/01b_behaviour_analysis.ipynb` analyzed raw patterns strictly within the 33,897 non-test customers (31,005 honest at 91.47%; 2,892 thieves at 8.53%; 8,475 test customers sealed). Visual inspection (@fig-behav-profiles) revealed four recurring profiles: steady honest consumption, temporary vacation dips that recover (`recovery_index` near 1.0), sustained line bypasses that stay collapsed (`recovery_index` $< 0.35$), and erratic intermittent tampering (`recovery_index` $> 1.5$).

#figure(
  figbox("/report/figures/behaviour_01_examples_4_profiles.png", width: 88%),
  caption: [Four real SGCC daily curves illustrating steady usage, a recovering vacation drop, a sustained bypass plateau, and erratic toggling.],
) <fig-behav-profiles>

Quantitative hypothesis tests across the 33,897 non-test meters confirm that thieves consume more power, experience higher missingness and volatility, suffer longer consecutive low-consumption runs, and shift more strongly across halves and seasons (@tab-behav-stats and @fig-behav-dists).

#figure(
  booktable(
    columns: (2.3fr, 1.5fr, 1.5fr, 1.0fr),
    align: (left, center, center, right),
    header: ([Behavioral Indicator (Non-Test Pool)], [Honest Median \[IQR\]], [Thief Median \[IQR\]], [Mann-Whitney _p_]),
    [Mean daily usage (kWh)], [5.30 \[1.65 to 9.68\]], [*8.43* \[4.18 to 16.54\]], [`0.00e+00`],
    [Raw missing (`NaN`) rate], [0.095 \[0.013 to 0.579\]], [*0.215* \[0.022 to 0.706\]], [`4.64e-35`],
    [Raw zero-reading rate], [*0.006* \[0.000 to 0.127\]], [0.003 \[0.000 to 0.071\]], [`5.58e-13`],
    [Volatility CV (`std / mean`, active)], [0.508 \[0.348 to 0.824\]], [*0.657* \[0.449 to 0.974\]], [`0.00e+00`],
    [Low-day share (`< 25%` P75, active)], [0.014 \[0.000 to 0.103\]], [*0.059* \[0.002 to 0.219\]], [`8.97e-63`],
    [Longest low-use run (days, active)], [4.0 \[0.0 to 33.0\]], [*15.0* \[1.0 to 73.0\]], [`9.35e-53`],
    [Recovery index (post/pre 60d, `>= 7d` drop)], [0.835 \[0.383 to 1.280\]], [*0.929* \[0.507 to 1.522\]], [`6.77e-08`],
    [2nd-half / 1st-half mean ratio (active)], [1.084 \[0.872 to 1.364\]], [*1.332* \[0.958 to 2.114\]], [`0.00e+00`],
    [Summer / winter ratio (active)], [1.138 \[0.905 to 1.511\]], [*1.197* \[0.926 to 1.671\]], [`7.23e-10`],
  ),
  caption: [Non-parametric separation between honest meters and thieves on the 33,897 non-test meters (all significant at $p < 10^(-7)$).],
) <tab-behav-stats>

#figure(
  grid(
    columns: (1fr, 1fr, 1fr),
    gutter: 7pt,
    figbox("/report/figures/behaviour_02_level_volatility_zeros.png", width: 100%, height: 42mm),
    figbox("/report/figures/behaviour_03_drops_and_recovery.png", width: 100%, height: 42mm),
    figbox("/report/figures/behaviour_04_seasonality_and_trend.png", width: 100%, height: 42mm),
  ),
  caption: [Behavioral separation across consumption level and volatility (left), drop runs and recovery (center), and seasonal/half-series shifts (right).],
) <fig-behav-dists>

// =========================================================================
// CHAPTER 3
// =========================================================================
= Feature Engineering: From 1,035 Daily Columns to 54 Behavioral Features

== Why Compress Raw Time Series into Tabular Descriptors?
Passing 1,035 raw calendar columns directly into tabular classifiers degrades generalization for four practical reasons:
1. *Tampering is phase-unaligned:* One household taps a feeder line in March 2015 while another disconnects in July 2016. Raw calendar columns treat every day as a fixed position, scattering identical behaviors across unrelated coordinates.
2. *Dimensionality versus scarce labels:* With only 250 labelled thieves in our training split, 1,035 correlated daily columns invite severe memorization of calendar dates instead of theft behavior.
3. *History length and single-meter deployment parity:* Newly installed meters (such as the January 2016 cohort) or 6-month utility uploads do not span 1,035 days. Per-customer invariant summaries work identically on 180 days or 1,035 days and yield the exact same values for 1 uploaded meter or 42,372 meters.
4. *Field explainability:* Dispatch crews cannot act on a weight assigned to day 614, whereas a 64-day drop with a 0.24 recovery index and 18% missing telemetry gives technicians a concrete on-site verification target.

== Overview of the Five Feature Categories
Our feature engineering expanded over three iterations (13 to 36 to 54 base features), each closing specific blind spots observed in validation diagnostics. Every feature in @tab-feat-overview is calculated strictly from one customer's own series with zero cross-customer leakage and zero missing or infinite outputs.

#figure(
  booktable(
    columns: (1.30fr, 0.50fr, 0.42fr, 0.48fr, 2.02fr, 2.00fr),
    align: (left, left, right, center, left, left),
    size: 7.4pt,
    raw_size: 6.7pt,
    inset_x: 3.5pt,
    header: ([Category], [Prefix], [Count], [Version], [Source Module], [Core Behavioral Question]),
    [1. Level & Volatility], [`lvl_`], [7], [v1], [`src/features_level.py`], [How much energy is used, and how strongly does it vary?],
    [2. Drop, Recovery & Season], [`drop_`], [6], [v1], [`src/features_consumption_drop.py`], [Does usage stay collapsed (bypass) or recover (vacation)?],
    [3. Pre-Cleaning Quality], [`raw_`], [6], [v2], [`src/features_v2.py`], [What gaps, spikes, and late starts did `clean()` repair?],
    [4. Temporal & Step-Change], [`tmp_`], [17], [v2], [`src/features_v2.py`], [Did weekly rhythms break or step down CUSUM / YoY?],
    [5. Deep Episodes & Velocity], [`v3_`], [18], [v3], [`src/features_v3.py`], [Are there repeated drops, 50% bypasses, or fast cliffs?],
    [*Live Base Vector*], [*All 5*], [*54*], [*v3*], [`build_features_v3()`], [*Complete per-customer behavioral signature*],
    [_Aux. Unlabelled Geometry_], [`unsup_`], [_9_], [_v2/v3_], [`src/unsupervised_features.py`], [_Position relative to 24,988 unlabelled peers (forensics)_],
  ),
  caption: [Taxonomy of the 54 live per-customer features plus 9 auxiliary unlabelled-pool features.],
) <tab-feat-overview>

== Category 1: Level and Volatility (`lvl_*`, 7 Features, v1)
Chapter 2 established that thieves consume noticeably more power (median 8.43 vs. 5.30 kWh/day) and vary more widely (CV 0.657 vs. 0.508) because heavy bills create financial motive and bypass toggling destabilizes readings. Implemented in `src/features_level.py`, the 7 `lvl_*` features (@tab-lvl) quantify absolute baseline load alongside short- and long-horizon variability.

#figure(
  booktable(
    columns: (1.25fr, 2.35fr, 2.4fr),
    align: (left, left, left),
    header: ([Feature], [Mathematical Definition], [Theft Signal & Domain Meaning]),
    [`lvl_mean`], [Arithmetic mean `mean(x)` across cleaned daily readings (kWh/day)], [Higher average demand correlates with stronger theft incentive],
    [`lvl_median`], [50th percentile `P50(x)` of cleaned daily readings (kWh/day)], [Typical daily consumption unaffected by isolated surges],
    [`lvl_std`], [Sample standard deviation `std(x, ddof=1)` across all days (kWh)], [Strongest single v1 feature (0.69 ROC-AUC, 0.253 val PR-AUC): captures large swings and regime collapses],
    [`lvl_iqr`], [Interquartile range `P75(x) - P25(x)` (kWh)], [Reflects wide bimodal distributions between normal and bypassed states],
    [`lvl_cv`], [`lvl_std / lvl_mean` (0 if `lvl_mean == 0`)], [Scale-free volatility decorrelated from size (`r = -0.47` with `lvl_mean`)],
    [`lvl_vol_7d`], [Mean standard deviation across sliding 7-day windows], [Captures high-frequency weekly jitter from intermittent tampering],
    [`lvl_vol_30d`], [Standard deviation of the 30-day rolling mean], [Captures macro month-to-month regime shifts (top global SHAP driver)],
  ),
  caption: [Complete specification of the 7 Level and Volatility (`lvl_*`) features.],
) <tab-lvl>

Across the 31,699 active non-test meters, thieves display nearly twice the median spread (4.9 vs. 2.6 kWh `lvl_std`). Although `lvl_std`/`lvl_vol_30d` correlate at 0.99 and `lvl_mean`/`lvl_median` at 0.97 (@fig-lvl), retaining all seven features benefits both linear and tree-based models, and SHAP analysis confirms that ensembles actively split on both `lvl_std` and `lvl_vol_30d`.

#figure(
  pairbox("/report/figures/lvl_01_by_class.png", "/report/figures/lvl_02_correlation.png", height: 54mm),
  caption: [Class distributions across the 7 `lvl_*` features on log scale (left) and pairwise Spearman correlations (right).],
) <fig-lvl>

== Category 2: Drop, Recovery, and Seasonality (`drop_*`, 6 Features, v1)
Level statistics alone cannot distinguish a 3-week holiday from a sustained meter bypass because both raise `lvl_std`. Applying relative drop rules to nearly empty residences (`P75 < 1.0` kWh/day) also produces false alarms on vacant apartments. Implemented in `src/features_consumption_drop.py`, the 6 `drop_*` features (@tab-drop) act as a vacation filter gated on active baseline demand (`P75 >= 1.0` kWh).

#figure(
  booktable(
    columns: (1.5fr, 2.35fr, 2.15fr),
    align: (left, left, left),
    header: ([Feature], [Mathematical Definition], [Theft Signal & Domain Meaning]),
    [`drop_longest_low_run`], [Max consecutive streak (days) with `x < 0.25 * P75(x)`, gated on `P75 >= 1.0` kWh], [Honest dips are short (median 3 days); sustained bypasses run weeks or months (median 14 days, P75 72 days)],
    [`drop_recovery_index`], [Ratio `mean_60d_post / (mean_60d_pre + 1e-4)` around longest drop (if `len >= 7d`, `start >= 15`, `pre > 0.5`), clipped to `[0, 5]`; defaults to 1.0], [Vacation filter: honest trips recover near 1.0, permanent bypasses remain below 0.35, erratic tampering rebounds above 1.5],
    [`drop_low_day_ratio`], [Fraction of days with `x < 0.25 * P75(x)` (gated on `P75 >= 1.0`)], [Total share of history spent in suspected bypass],
    [`drop_zero_ratio`], [Fraction of cleaned days with reading `<= 0.05` kWh], [Quantifies near-zero register shutoffs],
    [`drop_summer_winter_ratio`], [Ratio `(mean_JunAug + 0.1) / (mean_DecFeb + 0.1)`, clipped to `[0.05, 20.0]`], [Flags seasonal AC diversion where cooling months fail to rise as expected],
    [`drop_regime_shift`], [`abs(log2(clip((mean_half2 + 0.1) / (mean_half1 + 0.1), 0.05, 20.0)))`], [Measures structural shift between the first and second half of the series],
  ),
  caption: [Complete specification of the 6 Drop, Recovery, and Seasonality (`drop_*`) features.],
) <tab-drop>

On the 33,897 non-test customers, five of the six `drop_*` features separate classes at $p < 10^(-12)$ (@tab-drop-stats) while maintaining low pairwise correlations (@fig-drop) so Euclidean distances in k-NN remain well conditioned.

#figure(
  booktable(
    columns: (1.8fr, 1.5fr, 1.5fr, 1.0fr),
    align: (left, center, center, right),
    header: ([Feature (`drop_*`)], [Honest Median \[IQR\]], [Thief Median \[IQR\]], [Mann-Whitney _p_]),
    [`drop_longest_low_run`], [3.00 \[0.00 to 29.00\]], [*14.00* \[1.00 to 72.00\]], [`0.00e+00`],
    [`drop_recovery_index`], [1.00 \[1.00 to 1.00\]], [1.00 \[1.00 to 1.00\]], [`2.47e-03`],
    [`drop_low_day_ratio`], [0.01 \[0.00 to 0.09\]], [*0.06* \[0.00 to 0.22\]], [`0.00e+00`],
    [`drop_zero_ratio`], [0.01 \[0.00 to 0.20\]], [0.00 \[0.00 to 0.10\]], [`6.33e-13`],
    [`drop_summer_winter_ratio`], [1.08 \[0.91 to 1.45\]], [*1.18* \[0.92 to 1.64\]], [`1.89e-17`],
    [`drop_regime_shift`], [0.31 \[0.11 to 0.73\]], [*0.59* \[0.26 to 1.24\]], [`0.00e+00`],
  ),
  caption: [Non-parametric separation of `drop_*` features on the 33,897 non-test meters. (`drop_recovery_index` shares a median of 1.00 because meters without a `>= 7d` drop default to 1.0.)],
) <tab-drop-stats>

#figure(
  pairbox("/report/figures/features_01_distributions.png", "/report/figures/features_02_correlation_matrix.png", height: 54mm),
  caption: [Class distributions of the 6 `drop_*` features (left) and low inter-feature correlation structure (right).],
) <fig-drop>

== Category 3: Pre-Cleaning Raw Data Quality (`raw_*`, 6 Features, v2)
While `clean()` makes daily consumption matrices continuous for rolling statistics, imputation deliberately masks how the meter failed to report. Because thieves experience nearly twice the post-install gap rate (12.4% vs. 7.4%) as well as distinct reconnection surges, v2 (`src/features_v2.py`) computes 6 `raw_*` features directly from the aligned raw matrix *before* cleaning alters missing values or caps spikes (@tab-raw).

#figure(
  booktable(
    columns: (1.45fr, 2.35fr, 2.2fr),
    align: (left, left, left),
    header: ([Feature], [Mathematical Definition], [Theft Signal & Domain Meaning]),
    [`raw_missing_ratio`], [Share of calendar days with `NaN` or `< 0` before cleaning], [Preserves raw telemetry blackout intensity prior to interpolation],
    [`raw_longest_gap`], [Longest consecutive missing/negative run divided by `n_days`], [Separates isolated 1-day network dropouts from sustained meter unplugging],
    [`raw_late_start_ratio`], [Index of first valid non-negative reading divided by `n_days` (1.0 if empty)], [Prevents late meter installations (e.g. Jan 2016 wave) from looking like mid-life tampering],
    [`raw_spike_ratio`], [Share of measured valid days reduced by trimmed `3 std` cap (`clean < raw - 1e-9`)], [Captures reconnection current surges or anomalous spikes],
    [`raw_zero_ratio`], [Share of measured raw valid days equal to `0.0` kWh], [Exact un-imputed zero rate before edge median filling],
    [`raw_missing_trend`], [`missing_rate_half2 - missing_rate_half1` across timeline midpoint], [Positive shift flags progressive telemetry degradation or signal jamming],
  ),
  caption: [Complete specification of the 6 Pre-Cleaning Raw Data Quality (`raw_*`) features.],
) <tab-raw>

== Category 4: Temporal, Spectral, Distribution, and Step-Change (`tmp_*`, 17 Features, v2)
The 13 v1 descriptors lacked awareness of weekly household schedules, frozen/spoofed registers, the exact date and severity of step-down changepoints, and same-month year-over-year comparisons (which automatically remove seasonal weather cycles). Category 4 adds 17 `tmp_*` features in `src/features_v2.py` (@tab-tmp).

#block(breakable: true)[
#figure(
  booktable(
    columns: (1.55fr, 2.35fr, 2.1fr),
    align: (left, left, left),
    header: ([Feature], [Mathematical Definition], [Theft Signal & Domain Meaning]),
    [`tmp_weekend_weekday_ratio`], [`clip((mean_SatSun + 0.1) / (mean_MonFri + 0.1), 0.1, 10.0)`], [Separates residential weekend patterns from hidden commercial usage],
    [`tmp_autocorr_lag1`], [Lag-1 Pearson autocorrelation between `x[t]` and `x[t+1]`], [Measures day-to-day continuity vs. erratic switching],
    [`tmp_autocorr_lag7`], [Lag-7 Pearson autocorrelation between `x[t]` and `x[t+7]`], [Quantifies stability of the 7-day weekly lifestyle cycle],
    [`tmp_fft_weekly_ratio`], [Share of non-DC `rFFT` power in periods `6.5-7.5d` and `3.3-3.7d`], [Frequency-domain regularity of weekly household activity],
    [`tmp_flatline_ratio`], [Share of days with `abs(x[t] - x[t-1]) < 0.01` while `x[t] > 0.05` kWh], [Spots frozen registers, spoofed logs, or long interpolated blocks],
    [`tmp_skewness`], [Third standardized moment clipped to `[-10, 10]`], [Asymmetric load tails caused by floor-clamped partial bypasses],
    [`tmp_kurtosis`], [Excess fourth standardized moment clipped to `[-10, 50]`], [Heavy-tailed spikes from intermittent load toggling],
    [`tmp_p90_p50_ratio`], [`clip((P90 + 0.1) / (P50 + 0.1), 0.5, 30.0)`], [Peak-to-typical load disparity when baseline is bypassed],
    [`tmp_max_drop_cusum`], [`max_m [(mean_before_m - mean_after_m) / (overall_std + 0.1)]` across monthly splits `m` leaving `>= 2` months each side (`>= 0`)], [Changepoint detector measuring permanent step-down severity regardless of date],
    [`tmp_max_drop_pos`], [Normalized split index `m* / n_months` of strongest CUSUM drop (0.5 if none)], [Pinpoints when the steepest consumption collapse began],
    [`tmp_post_drop_ratio`], [`clip((mean_after_m* + 0.1) / (mean_before_m* + 0.1), 0.0, 5.0)` (1.0 if none)], [Measures how deeply usage stayed depressed after onset],
    [`tmp_yoy_max_drop`], [Worst relative drop across same-calendar-month pairs `(later - earlier) / (earlier + 0.1)` in `[-1, 1]`], [Weather-invariant check comparing e.g. July 2016 directly against July 2014/2015],
    [`tmp_yoy_mean_change`], [Mean `log2(clip((later + 0.1) / (earlier + 0.1), 0.05, 20.0))` over consecutive same-month pairs], [Captures multi-year load erosion independent of season],
    [`tmp_trend_slope_norm`], [OLS daily slope `* n_days / (mean + 0.1)` clipped to `[-5, 5]`], [Identifies steady downward consumption drift],
    [`tmp_monthly_cv`], [`std(monthly_means, ddof=1) / (mean(monthly_means) + 0.1)`], [Overall month-to-month variability across 34 months],
    [`tmp_recent_vs_hist_ratio`], [`clip((mean_last_90d + 0.1) / (mean_prior + 0.1), 0.05, 20.0)`], [Detects newly installed bypasses during the final quarter],
    [`tmp_half_vol_shift`], [`clip(log2((std_half2 + 0.1) / (std_half1 + 0.1)), -5, 5)`], [Detects sudden changes in variance even when average kWh shifts modestly],
  ),
  caption: [Complete specification of the 17 Temporal, Spectral, and Step-Change (`tmp_*`) features.],
) <tab-tmp>
]

== Category 5: Deep Behavioral Episodes, Quarters, and Rolling Velocity (`v3_*`, 18 Features, v3)
Post-v2 error analysis exposed two remaining blind spots. First, partial bypasses (such as wiring only an air conditioner before the meter) leave metered usage near 40% to 45% of baseline `P75`, missing v1's `< 25%` rule, while intermittent tamperers generate *multiple* medium-length dips rather than one longest run. Second, consecutive month-over-month crashes (`MoM`) and 30-day drop velocities sharpen tamper onset much better than half-series means. Implemented in `src/features_v3.py`, Category 5 adds 18 vectorized features (@tab-v3), completing the 54-feature live representation.

#block(breakable: true)[
#figure(
  booktable(
    columns: (1.6fr, 2.35fr, 2.05fr),
    align: (left, left, left),
    header: ([Feature], [Mathematical Definition], [Theft Signal & Domain Meaning]),
    [`v3_n_drop_episodes`], [Count of distinct streaks `< 0.25 * P75` lasting `>= 5` consecutive days (`P75 >= 1.0`)], [Separates a single holiday from repeated intermittent bypass toggling],
    [`v3_mean_drop_episode_len`], [Mean duration (days) of qualifying `>= 5d` low-use streaks (0 if none)], [Distinguishes brief recurring dips from prolonged tampering blocks],
    [`v3_zero_run_max`], [Longest consecutive near-zero streak (`<= 0.05` kWh) divided by `n_days`], [Normalized duration of maximum full meter blackout],
    [`v3_n_zero_episodes`], [Count of distinct near-zero streaks (`<= 0.05` kWh) lasting `>= 3` days], [Counts repeated meter unplugging or breaker-tripping events],
    [`v3_worst_month_drop`], [`clip(min_t [(m_t - m_{t-1}) / (m_{t-1} + 0.1)], -1.0, 5.0)` across consecutive months], [Captures the sharpest consecutive month-over-month billing cliff],
    [`v3_best_month_jump`], [`clip(max_t [(m_t - m_{t-1}) / (m_{t-1} + 0.1)], -1.0, 10.0)` across consecutive months], [Captures abrupt load restoration after tamper removal or inspection],
    [`v3_q1_share`], [Share of quarterly means `Q1 / (Q1 + Q2 + Q3 + Q4)` in Jan-Mar (default 0.25)], [Winter share; becomes unusually high if summer cooling is stolen],
    [`v3_q2_share`], [Share of quarterly means consumed in Q2 (Apr-Jun)], [Spring shoulder-season load share],
    [`v3_q3_share`], [Share of quarterly means consumed in Q3 (Jul-Sep)], [Peak cooling quarter: abnormally low `Q3` share flags summer AC bypass],
    [`v3_q4_share`], [Share of quarterly means consumed in Q4 (Oct-Dec)], [Autumn and early-winter baseline share],
    [`v3_p05_p50_ratio`], [`clip((P05 + 0.1) / (P50 + 0.1), 0.0, 2.0)`], [Lower-tail floor depth relative to median load],
    [`v3_p95_p50_ratio`], [`clip((P95 + 0.1) / (P50 + 0.1), 0.5, 40.0)`], [Upper-tail peak extremity relative to median load],
    [`v3_p75_p25_ratio`], [`clip((P75 + 0.1) / (P25 + 0.1), 0.5, 30.0)`], [Interquartile dynamic range ratio across bimodal regimes],
    [`v3_weekend_shift`], [`(weekend/weekday ratio half2) - (ratio half1)` clipped to `[-5, 5]`], [Detects mid-series behavioral changes in weekly living schedule],
    [`v3_rolling30_min_ratio`], [`clip(min(rolling_mean_30d) / (P75 + 0.1), 0.0, 2.0)`], [Deepest sustained 30-day consumption trough vs. personal peak],
    [`v3_rolling30_max_drop`], [`clip(max_t (rm_t - rm_{t+30}) / (mean + 0.1), 0.0, 10.0)`], [Velocity of the steepest 1-month rolling consumption collapse],
    [`v3_below_half_ratio`], [Share of days `< 0.50 * P75` (gated on `P75 >= 1.0` kWh)], [Partial-bypass detector: catches ~50% load diversion missed by `< 25%`],
    [`v3_day_diff_abs_mean_norm`], [`clip(mean(abs(x[t] - x[t-1])) / (mean + 0.1), 0.0, 10.0)`], [Normalized day-to-day churn measuring erratic manipulation],
  ),
  caption: [Complete specification of the 18 Deep Behavioral, Quarterly, and Rolling Velocity (`v3_*`) features.],
) <tab-v3>
]

== Auxiliary Unlabelled Grid-Geometry Features (`unsup_*`, 9 Features)
To test whether the 24,988 active unlabelled meters carry geometric structure usable without risky pseudo-labelling, `UnsupervisedGridFeaturizer` (`src/unsupervised_features.py`) fits `PowerTransformer` followed by four unsupervised estimators strictly on the active `unlabelled` pool (`FLAG` never seen) and projects any meter onto 9 grid-peer coordinates (@tab-unsup). Appending these coordinates expands the feature vector from 36 to 45 in v2 and 54 to 63 in v3. As shown in Chapter 6, the self-contained 54 base features slightly beat the 63-feature vector on 5-fold cross-validation stability, so the live `v3_stacking_54feat` model consumes the 54 base features directly while `unsup_*` supports our anomaly consensus and nearest-twin forensic views.

#figure(
  booktable(
    columns: (1.55fr, 1.55fr, 2.9fr),
    align: (left, left, left),
    header: ([Feature (`unsup_*`)], [Unsupervised Estimator], [Geometric Property Measured]),
    [`unsup_iforest_score`], [`IsolationForest(200)`], [Global tree-isolation anomaly score vs. 24,988 unlabelled peers],
    [`unsup_pca_recon_err`], [8-component `PCA`], [Euclidean reconstruction error orthogonal to normal grid variance],
    [`unsup_pca_1`, `unsup_pca_2`, `unsup_pca_3`, `unsup_pca_4`], [8-component `PCA` (top 4 PCs)], [Dominant global consumption and variability manifold coordinates],
    [`unsup_kmeans_min_dist`], [`MiniBatchKMeans(k=8)`], [Scaled distance to nearest unlabelled consumption cluster centroid],
    [`unsup_kmeans_dist_ratio`], [`MiniBatchKMeans(k=8)`], [`d_1 / (d_2 + 1e-6)`: cluster-boundary ambiguity ratio],
    [`unsup_knn30_dist`], [`NearestNeighbors(k=30)`], [Mean scaled distance to 30 closest unlabelled peers (local sparsity)],
  ),
  caption: [Auxiliary 9-feature grid geometry learned strictly from the 24,988 unlabelled active meters.],
) <tab-unsup>

// =========================================================================
// CHAPTER 4
// =========================================================================
= Semi-Supervised Learning Setup, Data Splitting, and Evaluation

== Why Semi-Supervised Learning Fits Utility Operations
In live electricity distribution, verified ground-truth labels exist only for the small subset of subscribers who received a physical crew inspection. Roughly 10% of meters carry confirmed `FLAG` labels, whereas roughly 90% stream consumption data without ever having been audited (`FLAG = -1`).

To test what value the 90% unlabelled stream offers under realistic utility constraints, we structured our modeling study across three paradigms plus a 100%-labels reference benchmark:
1. *Supervised learning on 10% labels:* Trains exclusively on the 2,716 active `labelled` meters (Random Forest, k-NN, Logistic Regression, LightGBM, XGBoost, CatBoost, HistGradientBoosting, and Stacking).
2. *Semi-supervised learning (10% labels + 90% unlabelled):* Combines the 2,716 labelled meters with the 24,988 unlabelled meters via Self-Training, graph Label Spreading, Conservative Weighted SSL, `unsup_*` geometric representations, and Conformal-Filtered SSL.
3. *Unsupervised anomaly detection (0% labels):* Trains Isolation Forest and Local Outlier Factor without any theft labels to establish a cold-start fallback for newly instrumented zones.
4. *100%-labels upper bound:* Trains Random Forest on all 27,704 active training meters (2,493 thieves) solely to measure the performance cost of hiding 90% of labels.

#v(4pt)
#takeaway[Semi-Supervised Learning Framework (10% Labelled + 90% Unlabelled)][
  Because confirmed `FLAG` labels exist for only 10% of the training fleet (2,716 active meters), our study centers on *Semi-Supervised Learning* across five mechanisms that leverage the 24,988 unlabelled meters: (1) wrapper *Self-Training* (`SelfTrainingClassifier`), (2) graph-based *Label Spreading*, (3) *Conservative Weighted SSL* (sample weight 0.25), (4) *Conformal-Filtered SSL* (`v4_conformal_ssl_stack` at `alpha = 0.05`, halving ECE to 0.0110), and (5) *unlabelled representation & operational intelligence* (`unsup_*` grid geometry, `TheftArchetypeClassifier`, PSI/KS drift baselines, and human-in-the-loop Active Learning).
]

== Stratified Data Splitting and Leakage Hygiene (`src/split.py`)
Calling `make_split(labels, seed=42)` partitions all 42,372 meters into four stratified subsets preserving the ~8.53% theft rate, then filters each subset by `is_active()` (@fig-split and @tab-split). Because all teams share `split.csv`, every model trains on the exact same customers and scores on the exact same validation and test populations.

#figure(
  figbox("/report/data_split_architecture.png", width: 96%),
  caption: [Four-way stratified split architecture (`seed=42`) mirroring 10% audited utilities alongside 90% uninspected streams.],
) <fig-split>

#figure(
  booktable(
    columns: (1.0fr, 0.75fr, 0.75fr, 0.85fr, 1.05fr, 2.2fr),
    align: (left, right, right, right, right, left),
    header: ([Split Partition], [Total], [All-Zero], [*Active Scorable*], [Active Thieves], [Strict Operational Role]),
    [`labelled`], [2,966], [250], [*2,716*], [250 (9.20%)], [10% of train pool; only labels visible during training and 5-fold CV],
    [`unlabelled`], [26,693], [1,705], [*24,988*], [Hidden (-1; 2,243 true)], [90% of train pool; used by SSL, `unsup_*`, drift baseline, archetypes],
    [`val`], [4,238], [243], [*3,995*], [361 (9.04%)], [Hyperparameter check, threshold freezing, conformal calibration],
    [`test`], [8,475], [561], [*7,914*], [713 (9.01%)], [Locked test split; evaluated once per winning generation],
    [*Total Fleet*], [*42,372*], [*2,759*], [*39,613*], [*3,567* (+48 inactive = 3,615)], [Complete SGCC customer population],
  ),
  caption: [Exact customer and active-thief distribution across all four partitions of `split.csv`.],
) <tab-split>

== Evaluation Metrics, Tie-Inflation Safeguard, and Selection Rules
Accuracy is excluded from all tables because calling every subscriber honest yields 91.5% accuracy while detecting zero theft. Instead, `src/evaluation.py` evaluates predicted theft probabilities using the metrics in @tab-metrics, anchored against a simple single-feature reference (`lvl_std` alone, scoring 0.253 PR-AUC and 52% Top-100 on `val`).

#figure(
  booktable(
    columns: (1.25fr, 2.65fr, 1.7fr),
    align: (left, left, left),
    header: ([Metric], [Meaning], [Role in Protocol]),
    [`PR-AUC` / `AP`], [Quality of ranking thieves above honest meters (random baseline = 0.090)], [Primary selection metric (5-fold CV OOF `AP` in v2-v4; `val` PR-AUC in v1)],
    [`top100_hits`], [Share of true thieves inside the top-100 highest-probability meters], [First tie-breaker and direct utility ROI driver],
    [`F1` (at val thr)], [Harmonic mean of precision and recall using `val`-frozen threshold], [Second tie-breaker (`Watchlist` threshold)],
    [`ROC-AUC`], [Global rank separation across all thresholds], [Reported diagnostic],
    [`Brier` & `ECE`], [Squared probability error and 10-bin Expected Calibration Error], [Verifies predicted probabilities match real odds],
    [`VacFA@High`], [False-alarm rate on the 518 vacation-like honest meters in `val` (`drop_longest_low_run >= 14d` and `0.75 <= drop_recovery_index <= 1.25`)], [Guards customer trust and dispatch quality],
  ),
  caption: [Evaluation suite defined in `src/evaluation.py` and extended across v2-v4 calibration benchmarks.],
) <tab-metrics>

*Tie-inflation safeguard:* During first-generation model auditing, we discovered that trapezoidal `auc(recall, precision)` (`pr_auc`) artificially inflates scores whenever a predictor emits tied discrete outputs. For example, `drop_zero_ratio` scored alone reached 0.256 trapezoidal PR-AUC despite having chance-level 0.500 ROC-AUC because 35% of meters tied at 0.0; uniform `k = 5` k-NN suffered +0.029 to +0.037 inflation for the same reason. Using step-function `average_precision_score` (`AP`) and distance-weighted continuous scores removes tie inflation completely.

*Pre-registered selection rules:* In v1, the team froze the selection rule on Day 5 before training any model: highest `val` PR-AUC (with 5-seed mean +/- std for stochastic algorithms), broken by `top100_hits` then `F1`, with one single `test` run at the end. In v2, v3, and v4, we upgraded selection to *5-fold Stratified CV Out-of-Fold `AP`* on the 2,716 `labelled` meters (verified on `val`), preventing overfitting to a single validation split.

// =========================================================================
// CHAPTER 5
// =========================================================================
= First-Generation Models on 13 Features (v1)

The first generation (`notebooks/04` to `10`) evaluated 17 candidate models across three independent modeling tracks (Supervised, Semi-Supervised, and Unsupervised) on the shared 13-feature table (`7 lvl_*` + `6 drop_*`). Each subsection traces the model's inputs, mechanism, tuning, validation outcome, and scientific lesson.

== Random Forest Baseline
*Inputs and mechanism:* Trained on the 13 v1 features across the 2,716 labelled active meters (`class_weight='balanced'`, 5 seeds `0..4`). Random Forest [2] averages 300 decorrelated bootstrap decision trees, each choosing splits from a random `max_features` subset without requiring input scaling. Weighting thieves roughly 10 times honest meters prevents trivial majority-class leaves, though unpruned leaves easily memorize individual suspects when only 250 thieves exist.

*Tuning and feature ablation:* Default fully grown trees (`min_samples_leaf=1`) overfit (`0.2109 +/- 0.0025` PR-AUC, 39.6% Top-100), trailing `lvl_std` alone (0.2527). Sweeping `min_samples_leaf` across `{1, 5, 20, 50, 100}` and `max_features` across `{sqrt, 0.5, 1.0}` showed steady gains from heavy leaf smoothing, peaking at `min_samples_leaf=50, max_features='sqrt'` (`0.2528 +/- 0.0033` PR-AUC, 45.4% Top-100, 0.7062 ROC-AUC, `val` F1 threshold 0.5587). Feature-set ablation (@tab-rf-feat) confirmed both feature families are necessary, whereas adding `miss_gap_ratio` yielded no improvement.

#figure(
  booktable(
    columns: (2.2fr, 0.7fr, 1.3fr, 1.0fr, 1.0fr),
    align: (left, right, center, right, right),
    header: ([Feature Subset (`Random Forest, tuned`)], [Count], [Val PR-AUC], [Val Top-100], [Val ROC-AUC]),
    [`lvl_` features only], [7], [0.2350 +/- 0.0029], [43.4%], [0.6852],
    [`drop_` features only], [6], [0.1421 +/- 0.0008], [19.4%], [0.6273],
    [*All 13 v1 features (`build_features()`)*], [*13*], [*0.2528 +/- 0.0033*], [*45.4%*], [*0.7062*],
    [All 13 + `miss_gap_ratio`], [14], [0.2498 +/- 0.0023], [45.6%], [0.7147],
  ),
  caption: [Random Forest feature-family ablation on active `val` (5-seed mean +/- std). Removing `drop_` features loses 0.018 PR-AUC (~6 std).],
) <tab-rf-feat>

*Lesson:* On 13 features with 250 labelled thieves, tuned Random Forest merely ties `lvl_std` alone (0.253), and `class_weight='balanced'` inflates raw probabilities (mean 0.422), causing 41.70% false alarms on vacationing honest meters at cutoff 0.50 (@fig-rf).

#figure(
  pairbox("/report/figures/rf_01_pr_curve.png", "/report/figures/rf_02_feature_importance.png", height: 52mm),
  caption: [Tuned Random Forest PR curve vs. `lvl_std` (left) and Gini feature importance: 79% `lvl_*`, 21% `drop_*` led by `drop_regime_shift` (right).],
) <fig-rf>

== Self-Training
*Inputs and mechanism:* Wrapped the tuned Random Forest inside scikit-learn's [13] `SelfTrainingClassifier` (`max_iter=10`) on the 2,716 labelled plus 24,988 unlabelled meters [3]. At each round, unlabelled meters predicted with probability $gt.eq tau$ receive hard pseudo-labels and join the training set.

*Confirmation bias failure:* As detailed in @tab-st, lowering $tau$ to 0.70 or 0.85 degraded validation PR-AUC by more than 10 standard deviations (to 0.2086 and 0.2114), while $tau = 0.95$ never triggered because initial theft probabilities topped out at 0.84. Auditing the hidden ground-truth labels on the 24,988 unlabelled meters exposed why: inside the forest's top 0.70-0.85 band, only 33% were real thieves (67% to 75% wrong pseudo-thieves). Once Round 3 started adding pseudo-thieves, the retrained model amplified its own errors until 89% (148 of 166) of Round-9 pseudo-thieves were honest (@fig-st). Adding clean honest-only pseudo-labels ($p lt.eq 0.15$) still scored 0.2493 because easy honest profiles carry no decision-boundary information.

#figure(
  booktable(
    columns: (1.7fr, 1.25fr, 0.9fr, 1.55fr, 1.55fr),
    align: (left, center, right, left, left),
    header: ([Self-Training Setting], [Val PR-AUC], [Val Top-100], [Pseudo-Thieves Wrong], [Pseudo-Honest Thieves]),
    [Baseline (no Self-Training)], [*0.2528 +/- 0.0033*], [*45.4%*], [None], [None],
    [`threshold = 0.70`], [0.2086 +/- 0.0043], [34.8%], [3,065 (*75% wrong*)], [21,410 (6.4%)],
    [`threshold = 0.85`], [0.2114 +/- 0.0037], [36.8%], [1,545 (*70% wrong*)], [10,842 (4.0%)],
    [`threshold = 0.95`], [0.2528 +/- 0.0033], [45.4%], [0 added], [0 added],
    [Honest-only (`p <= 0.15`)], [0.2493 +/- 0.0025], [44.8%], [0 added], [~1,390 total (2.3%)],
  ),
  caption: [Self-Training validation performance and pseudo-label error audit across confidence thresholds.],
) <tab-st>

#figure(
  figbox("/report/figures/st_01_pseudo_labels_per_round.png", width: 82%),
  caption: [Round-by-round confirmation bias in Self-Training (`threshold = 0.85`, seed 0): false pseudo-thieves surge from Round 3 onward.],
) <fig-st>

== k-Nearest Neighbours Baseline
*Inputs and mechanism:* Trained on the 13 v1 features across 2,716 labelled meters inside a training-fit scaling pipeline. Because `drop_longest_low_run` spans `[0, 1035]` while `drop_zero_ratio` lies in `[0, 1]` and kWh readings are strongly right-skewed, feature normalization is mandatory before computing Euclidean distances. Using `weights='distance'` ($1 / d$) assigns smooth continuous theft probabilities without tie inflation.

*Tuning outcome:* Sweeping `{StandardScaler, RobustScaler, PowerTransformer}` across $k in [5, 300]$ lifted performance dramatically from the unsmoothed default (`StandardScaler, k=5, uniform`: 0.1521 PR-AUC, 31% Top-100, +0.0291 tie inflation) through `StandardScaler, k=300, distance` (0.2545 PR-AUC, 57% Top-100) to *`PowerTransformer, k=150, distance` at 0.2678 PR-AUC (`AP = 0.2696`), 58.0% Top-100 hits, and 0.7070 ROC-AUC* (`val` F1 threshold 0.1448, F1 = 0.3007). Yeo-Johnson `PowerTransformer` stabilizes skewed kWh tails while `k = 150` smooths local sparse-label noise (@fig-knn).

#figure(
  pairbox("/report/figures/knn_01_tuning_curve.png", "/report/figures/knn_02_pr_curve.png", height: 53mm),
  caption: [k-NN validation PR-AUC vs. `k` across scalers (left) and precision-recall curve vs. default k-NN and `lvl_std` (right).],
) <fig-knn>

== Label Spreading
*Inputs and mechanism:* Built a weighted k-NN affinity graph $W$ over all 27,704 active training meters (2,716 labelled with $Y in {0, 1}$ and 24,988 unlabelled initialized at 0) and formed the normalized operator $S = D^(-1\/2) W D^(-1\/2)$, iterating [4]:

$ F(t + 1) = alpha S F(t) + (1 - alpha) Y $

with `max_iter = 200`, where $alpha in (0, 1)$ balances neighbor diffusion against clamping $(1 - alpha)$ to initial audit labels.

*Prior dilution diagnosis:* Sweeping the roadmap grid ($k in {10, 20, 30} times alpha in {0.2, 0.5, 0.8}$) peaked at `PowerTransformer, k=20, alpha=0.8` with 0.1943 PR-AUC (34% Top-100), while extending neighborhood size to `k = 100, alpha = 0.5` reached 0.2338 PR-AUC (43% Top-100, 0.6753 ROC-AUC). Auditing `label_distributions_` on the 24,988 unlabelled nodes explained why Label Spreading trailed supervised k-NN (0.2338 vs. 0.2678): only 250 out of 27,704 graph nodes (0.90%) begin with positive label 1, and thieves overlap with honest profiles in 13D space. Laplacian diffusion washes positive thief mass down toward the 91% honest prior (mean transduced probability 0.076-0.080), leaving 62% to 78% of high-scoring pseudo-thieves at `k = 20` as false alarms (@fig-ls).

#figure(
  pairbox("/report/figures/ls_01_grid_heatmap.png", "/report/figures/ls_02_transduction_analysis.png", height: 53mm),
  caption: [Label Spreading validation heatmap across `k` and `alpha` (left) and transductive score dilution vs. k-NN (right).],
) <fig-ls>

== Unsupervised Anomaly Detection: Zero-Label Cold Start
*Inputs and mechanism:* Trained on the 13 v1 features across all 27,704 training meters (`labelled + unlabelled`) *without reading a single label*, testing cold-start viability when verified audits do not yet exist:
- *Isolation Forest* [5]: Subsamples $psi = 256$ meters per random binary `iTree`; anomalies isolate closer to the root with shorter path length $E[h(x)]$, mapping monotonically to $s(x, psi) = 2^(-E[h(x)] \/ c(psi)) in [0, 1]$. Scale-invariant.
- *Local Outlier Factor (`LOF, novelty=True`)* [6]: Compares local reachability density against `k` neighbors, mapped via $1 - 1 / max("LOF"_k (x), 1)$ into $[0, 1)$.

*Validation outcome:* Tuned `Isolation Forest` (`n_estimators=200`) achieved *0.2259 +/- 0.0012 PR-AUC*, *43.4% Top-100 hits*, and *68.0% (34/50) in the Top-50* (7.53x random) using zero labels (@fig-anom). By contrast, `LOF` (`StandardScaler, k=100`) reached only 0.1427 PR-AUC (25.0% Top-100), and `PowerTransformer` hurt LOF (0.123-0.126) because compressing heavy-tailed consumption outliers into dense Gaussian regions made extreme suspects appear locally normal.

#figure(
  pairbox("/report/figures/anom_01_if_tuning.png", "/report/figures/anom_02_comparison.png", height: 53mm),
  caption: [Isolation Forest tuning sensitivity across 5 seeds (left) and unsupervised PR-AUC / Top-100 comparison (right).],
) <fig-anom>

== 100%-Labels Upper Bound, v1 Test Run, and Post-Audit Diagnostics
To quantify the cost of hiding 90% of labels, `notebooks/06b_rf_100pct_upper_bound.ipynb` trained Random Forest (`min_samples_leaf=10`) on all 27,704 active training meters (2,493 thieves). PR-AUC rose monotonically across 10%, 25%, 50%, and 100% label budgets (0.2750, 0.3007, 0.3002, and *0.3203 +/- 0.0030* PR-AUC; @fig-rf100), establishing a +0.067 label-scarcity ceiling on 13 features that post-hoc pseudo-labelling did not recover.

#figure(
  pairbox("/report/figures/rf100_01_learning_curve.png", "/report/figures/rf100_02_pr_curve.png", height: 55mm),
  caption: [Random Forest learning curve from 10% to 100% of labels (left) and PR comparison against 10%-label tracks (right).],
) <fig-rf100>

Scoring all 17 v1 candidates under the pre-registered selection rule crowned `k-NN, tuned` (`PowerTransformer, k=150, distance`) as the v1 winner (0.2678 val PR-AUC), delivering *0.2267 PR-AUC*, *50.0% Top-100 hits* (5.55x lift), *0.6958 ROC-AUC*, and *0.2284 F1* (threshold 0.1448) in a single untouched evaluation on the 7,914 active test meters.

Post-audit diagnostics in `notebooks/10_calibrated_cv_shap_stats.ipynb` (strictly on `labelled + val`) then revealed three technical findings that motivated the v2 and v3 upgrades (@fig-diag and @fig-diag-more):
1. *5-fold CV predicts generalization far better than static `val`:* `k-NN, tuned` scored `0.2296 +/- 0.0526` CV AP (almost matching its 0.2267 test PR-AUC), whereas `PowerTransformer + LogisticRegression` led 13D CV at `0.2514 +/- 0.0506` (`ECE = 0.0078`).
2. *Sigmoid calibration cuts tree vacation false alarms:* Wrapping tuned Random Forest in `CalibratedClassifierCV` reduced ECE from 0.3318 to 0.0094, cut vacation false alarms at $p gt.eq 0.20$ from 98.65% to 11.00%, and lowered thresholded vacation false alarms from 40.15% (raw $p gt.eq 0.50$) to 14.86% (sigmoid $p gt.eq 0.1724$, `McNemar exact p = 7.35e-40`).
3. *SHAP explains remaining vacation traps:* Exact additive SHAP (k-NN Permutation SHAP `err <= 6.1e-16`; RF TreeSHAP `err <= 3.5e-6`) showed `lvl_vol_30d`, `lvl_std`, and `lvl_mean` dominating global k-NN risk, while High-tier vacation false positives occurred when `drop_regime_shift` (`+0.0211` mean SHAP in false positives vs. `+0.0112` in thieves) overpowered `drop_recovery_index` (rank 13). Paired bootstrap ($B = 2,000$) confirmed `k-NN, tuned` significantly beat `HistGradientBoosting` ($Delta "AP" = +0.0415, p = .027$) and `Isolation Forest` ($Delta "AP" = +0.0421, p = .012$).

#block(breakable: false)[
  #figure(
    pairbox("/report/figures/diag_01_cv_calibration.png", "/report/figures/diag_02_shap_global.png", height: 56mm),
    caption: [5-fold CV calibration comparison (left) and global SHAP feature importance via k-NN Permutation SHAP and RF TreeSHAP on 13 v1 features (right).],
  ) <fig-diag>

  #v(8pt)

  #figure(
    pairbox("/report/figures/diag_03_shap_local_cases.png", "/report/figures/diag_04_statistical_comparison.png", height: 56mm),
    caption: [Local SHAP attributions on a true thief vs. a vacation false positive (left) and paired bootstrap difference tests (right).],
  ) <fig-diag-more>
]

// =========================================================================
// CHAPTER 6
// =========================================================================
= Feature Expansion, Gradient Boosting, and Stacking (v2, v3, and v4)

Post-audit diagnostics made the next step clear: improving performance beyond v1 required richer per-customer temporal features (Category 3 `raw_*`, Category 4 `tmp_*`, Category 5 `v3_*`), regularized gradient-boosted trees with explicit probability calibration, and 5-fold CV Out-of-Fold `AP` (`cv_ap_oof`) as the strict selection metric.

== Second Generation (v2): 36 Base and 45 Augmented Features (`src/train_v2.py`)
*Features fed in:* 36 base features (`13 v1 + 6 raw_* + 17 tmp_*`) compared against 45 features (`36 + 9 unsup_*`).

*Models evaluated:*
- *LightGBM [8] (`CalibratedClassifierCV`, sigmoid `cv=3`):* Leaf-wise histogram gradient boosting (250 trees, `lr=0.03`, `num_leaves=15`, `max_depth=4`, `min_child_samples=35`, `subsample=0.8`, `colsample_bytree=0.7`, `reg_alpha=1.0`, `reg_lambda=5.0`). Shallow depth and high minimum-child constraints prevent memorizing 250 thieves, while 3-fold sigmoid calibration aligns probabilities.
- *HistGradientBoosting, XGBoost [7], and ExtraTrees (calibrated):* Complementary depth-wise (`XGB max_depth=3, min_child_weight=12`), native histogram (`HGB max_leaf_nodes=15, min_samples_leaf=35`), and randomized-split (`ExtraTrees 250 trees, min_samples_leaf=15`) ensembles.
- *LogisticRegression (`PowerTransformer + C=0.2`):* Regularized linear baseline across normalized features.
- *Calibrated Soft Voting (`v2_calibrated_ensemble`):* Weighted average (`2x LGBM + 2x XGB + 1x ET + 1x LogReg + 1x kNN`) on 45 features.
- *Two-Stage Conservative SSL (`v2_calibrated_ssl_ensemble`):* Retrains tree learners after adding only high-confidence unlabelled pseudo-labels at weight 0.25.

#figure(
  booktable(
    columns: (2.75fr, 0.44fr, 0.78fr, 1.15fr, 0.70fr, 0.76fr, 0.74fr, 0.65fr, 0.85fr),
    align: (left, right, right, center, right, right, right, right, right),
    size: 7.4pt,
    raw_size: 6.9pt,
    inset_x: 3.5pt,
    header: ([v2 Candidate Model], [Feat], [CV OOF AP], [CV Mean +/- Std], [Val AP], [Val Top100], [Val ROC], [ECE], [VacFA\@Hi]),
    [*`v2_lgbm_36feat` (v2 Winner)*], [*36*], [*0.2564*], [0.2859 +/- 0.0781], [0.3213], [56.0%], [0.7555], [0.0130], [3.28%],
    [`v2_hgb_36feat`], [36], [0.2559], [0.2902 +/- 0.0759], [0.3166], [55.0%], [0.7554], [0.0139], [*2.90%*],
    [`v2_calibrated_ensemble`], [45], [0.2514], [0.2868 +/- 0.0698], [0.3246], [57.0%], [*0.7615*], [0.0141], [3.09%],
    [`v2_logreg_45feat`], [45], [0.2496], [0.2720 +/- 0.0647], [0.3048], [53.0%], [0.7585], [*0.0081*], [3.09%],
    [`v2_xgb_45feat`], [45], [0.2464], [0.2711 +/- 0.0615], [0.3111], [53.0%], [0.7555], [0.0135], [3.28%],
    [`v2_hgb_45feat`], [45], [0.2449], [0.2798 +/- 0.0729], [0.3154], [53.0%], [0.7540], [0.0145], [3.47%],
    [`v2_lgbm_45feat`], [45], [0.2411], [0.2805 +/- 0.0649], [*0.3254*], [56.0%], [0.7571], [0.0140], [3.67%],
    [`v2_calibrated_ssl_ensemble`], [45], [0.2365], [0.2753 +/- 0.0625], [0.3246], [55.0%], [0.7584], [0.0137], [3.47%],
    [`v2_extratrees_45feat`], [45], [0.2316], [0.2564 +/- 0.0593], [0.3032], [56.0%], [0.7455], [0.0111], [3.28%],
    [`v1_knn_13feat` (v1 ref.)], [13], [0.2150], [0.2296 +/- 0.0526], [0.2696], [*58.0%*], [0.7070], [0.0125], [4.25%],
    [`v2_knn_45feat`], [45], [0.2104], [0.2379 +/- 0.0675], [0.2802], [50.0%], [0.7283], [0.0110], [4.44%],
  ),
  caption: [Second-generation benchmark (`report/results/v2_cv_and_val_comparison.csv`). Ranked by 5-fold CV OOF AP on active `labelled`.],
) <tab-v2>

*v2 findings and test jump:* Ranked #1 by CV OOF AP (0.2564) in @tab-v2, `v2_lgbm_36feat` raised untouched test PR-AUC from 0.2267 to *0.3109* (+37%), lifted Test Top-100 from 50.0% to *69.0%* (7.66x random), improved Test ROC-AUC to 0.7614, achieved Test ECE 0.0121, and lowered Test `VacFA@High` to *2.73%*. Even with conservative 0.25 sample weighting, pseudo-label SSL (0.2365) trailed pure supervised boosting on 36 engineered features, and unweighted Euclidean k-NN fell behind (0.2104) in 45 dimensions.

== Third Generation (v3): 54 Features, CatBoost, and 5-Model Stacking (`src/train_v3.py`)
*Features fed in:* 54 base features (`36 v2 + 18 v3_*`) compared against 63 features (`54 + 9 unsup_*`).

*Two key architectural advances over v2:*
1. *CatBoost (`iterations=450, depth=4, lr=0.03, l2_leaf_reg=6.0, subsample=0.8`):* Unlike leaf-wise LightGBM, CatBoost builds symmetric (oblivious) trees where every split at a given depth shares the same feature and threshold [9]. That structural constraint resists small-sample overfitting and delivers well-calibrated raw probabilities (0.3300 Val AP, 61.0% Val Top-100, `ECE = 0.0122`).
2. *5-Model Out-of-Fold `StackingClassifier` (`v3_stacking_54feat`):* Combines five distinct inductive biases (LightGBM, CatBoost, XGBoost, HistGradientBoosting, and `PowerTransformer + LogisticRegression`) using internal 5-fold out-of-fold probabilities fed into a regularized `LogisticRegression(C=0.5)` meta-learner. Rather than hand-tuning voting weights, the meta-learner learns optimal combination weights from leak-free out-of-fold predictions. We also evaluated a 12-configuration inner-3-fold-CV tuned LightGBM (`v3_lgbm_tuned_54feat`).

#figure(
  booktable(
    columns: (2.75fr, 0.44fr, 0.78fr, 1.15fr, 0.70fr, 0.76fr, 0.74fr, 0.65fr, 0.85fr),
    align: (left, right, right, center, right, right, right, right, right),
    size: 7.4pt,
    raw_size: 6.9pt,
    inset_x: 3.5pt,
    header: ([v3 Candidate Model], [Feat], [CV OOF AP], [CV Mean +/- Std], [Val AP], [Val Top100], [Val ROC], [ECE], [VacFA\@Hi]),
    [*`v3_stacking_54feat` (Live Winner)*], [*54*], [*0.2542*], [0.2786 +/- *0.0491*], [0.3331], [60.0%], [0.7697], [0.0230], [3.09%],
    [`v3_stacking_63feat` (`+ unsup`)], [63], [0.2526], [*0.2817* +/- 0.0560], [*0.3385*], [*62.0%*], [*0.7704*], [0.0245], [3.28%],
    [`v3_logreg_63feat`], [63], [0.2508], [0.2675 +/- 0.0614], [0.3139], [56.0%], [0.7603], [*0.0059*], [3.86%],
    [`v3_lgbm_tuned_54feat` (inner CV)], [54], [0.2450], [0.2662 +/- 0.0535], [0.3186], [57.0%], [0.7636], [0.0148], [*2.70%*],
    [`v2_lgbm_36feat` (v3 pipeline rerun)], [36], [0.2441], [0.2714 +/- 0.0708], [0.3183], [56.0%], [0.7565], [0.0170], [*2.70%*],
    [`v3_lgbm_54feat`], [54], [0.2420], [0.2614 +/- 0.0486], [0.3239], [56.0%], [0.7643], [0.0159], [2.90%],
    [`v3_catboost_63feat`], [63], [0.2408], [0.2687 +/- 0.0661], [0.3216], [*62.0%*], [0.7577], [0.0101], [3.09%],
    [`v3_catboost_54feat`], [54], [0.2404], [0.2639 +/- 0.0678], [0.3300], [61.0%], [0.7623], [0.0122], [2.90%],
    [`v3_lgbm_63feat`], [63], [0.2397], [0.2660 +/- 0.0571], [0.3310], [55.0%], [0.7660], [0.0155], [3.28%],
    [`v3_xgb_54feat`], [54], [0.2396], [0.2524 +/- *0.0424*], [0.3144], [59.0%], [0.7629], [0.0203], [2.90%],
    [`v3_hgb_54feat`], [54], [0.2385], [0.2624 +/- 0.0532], [0.3224], [56.0%], [0.7638], [0.0157], [3.28%],
    [`v3_xgb_63feat`], [63], [0.2313], [0.2530 +/- 0.0508], [0.3197], [56.0%], [0.7675], [0.0219], [3.86%],
  ),
  caption: [Third-generation benchmark (`report/results/v3_cv_and_val_comparison.csv`). `v2_lgbm_36feat` is rerun inside the unified v3 CV pipeline (0.2441 vs. 0.2564 in its standalone v2 script).],
) <tab-v3-comp>

*v3 final test verification:* Outperforming the `v2_lgbm_36feat` reference in @tab-v3-comp on CV OOF AP (0.2542 vs. 0.2441 with fold std reduced from 0.0708 to 0.0491), `v3_stacking_54feat` earned promotion to `test` (`report/results/v3_final_test_results.csv`), reaching *0.3254 PR-AUC* (`AP = 0.3263`), *0.7693 ROC-AUC*, *68.0% Top-100 hits* (7.55x random), *0.3521 F1* (at `val` threshold 0.1314), *0.0725 Brier score*, *0.0227 ECE*, and *3.01% `VacFA@High`* (at threshold 0.3341).

== Fourth-Generation Ablation and Strict Promotion Gate (`src/train_v4.py`)
After v3 deployment, we evaluated 20 classical v4 architectures (@tab-v4; `report/results/v4_cv_and_val_comparison.csv`) testing three additions strictly on `labelled + unlabelled` and `val`:
1. *14 Frozen Grid-Residual Features (`src/features_v4.py`, 68D):* Compares each customer daily against the frozen daily median curve of the 27,704 active training meters (`v4_grid_corr`, `v4_heatwave_decouple`, `v4_summer_peer_gap`, `v4_rel_cusum_min`, etc.) to isolate tampering from grid-wide weather shocks.
2. *1,008 Deterministic MiniROCKET PPV Features (`src/minirocket_classical.py`):* Evaluates 84 balanced `{-1, +2}` length-9 convolutional kernels across 6 dilations `[1, 2, 4, 8, 16, 32]` and 2 training-calibrated quantile biases [12], extracting 1,008 Proportion-of-Positive-Values features without backpropagation.
3. *3-Seed Bagging and Conformal-Filtered SSL (`v4_conformal_ssl_stack`):* Uses an `alpha = 0.05` Mondrian Conformal filter to inject only high-certainty unlabelled pseudo-labels (+1,560 Theft, +1,200 Honest at weight 0.4) into the MiniROCKET Stack.

#figure(
  booktable(
    columns: (3.15fr, 0.55fr, 0.74fr, 1.08fr, 0.66fr, 0.74fr, 0.72fr, 0.62fr, 0.84fr),
    align: (left, right, right, center, right, right, right, right, right),
    size: 7.2pt,
    raw_size: 6.7pt,
    inset_x: 3.2pt,
    header: ([v4 Ablation Candidate], [Feat], [CV OOF AP], [CV Mean +/- Std], [Val AP], [Val Top100], [Val ROC], [ECE], [VacFA\@Hi]),
    [`v3_stacking_54feat` (Prod. Ref.)], [54], [0.2542], [0.2786 +/- *0.0491*], [0.3331], [60.0%], [0.7697], [0.0230], [3.09%],
    [`v4_conformal_ssl_stack` (`alpha=0.05`)], [1,076], [*0.2566*], [*0.2885* +/- 0.0735], [0.3316], [58.0%], [0.7731], [*0.0110*], [3.09%],
    [`v4_catboost_bag3_68`], [68], [0.2516], [0.2823 +/- 0.0777], [0.3296], [59.0%], [0.7742], [0.0150], [3.47%],
    [`v4_multiseed_bagged_stack_rocket`], [1,076], [0.2512], [0.2831 +/- 0.0654], [0.3399], [*62.0%*], [0.7822], [0.0294], [*2.70%*],
    [`v4_bagged_stack_77feat_rocket`], [1,085], [0.2498], [0.2805 +/- 0.0604], [0.3399], [61.0%], [*0.7847*], [0.0300], [3.09%],
    [`v4_stack_68feat_rocket`], [1,076], [0.2478], [0.2778 +/- 0.0650], [*0.3409*], [*62.0%*], [0.7821], [0.0301], [*2.70%*],
    [`v4_minirocket_logreg` (shape only)], [1,008], [0.1761], [0.1936 +/- 0.0533], [0.2154], [37.0%], [0.6817], [0.0053], [5.98%],
  ),
  caption: [Selected v4 ablation results (`report/results/v4_cv_and_val_comparison.csv`). No single candidate beat v3 on both CV OOF AP and Val AP.],
) <tab-v4>

*Promotion-gate discipline:* `src/train_v4.py` required a challenger to surpass `v3_stacking_54feat` on *both* pooled 5-fold CV OOF AP (0.2542) and Validation AP (0.3331) before unlocking `test`. While `v4_stack_68feat_rocket` improved Val AP to 0.3409 (62% Top-100, 2.70% VacFA) and `v4_conformal_ssl_stack` pushed CV OOF AP to 0.2566 while halving ECE to 0.0110, no single candidate improved both simultaneously. The promotion gate therefore kept `v3_stacking_54feat` live in production and left `test` untouched by v4.

// =========================================================================
// CHAPTER 7
// =========================================================================
= Master Model Comparison and Winner Selection

@fig-day8 consolidates all 17 first-generation validation candidates, while @tab-master brings every generation from v1 through the v4 gate onto one comparable scale.

#figure(
  figbox("/report/figures/day8_01_model_comparison.png", width: 78%),
  caption: [First-generation validation leaderboard across all 17 unique candidate models on 13 features (`09_model_comparison.ipynb`).],
) <fig-day8>

#figure(
  booktable(
    columns: (2.45fr, 1.35fr, 0.48fr, 0.88fr, 0.68fr, 0.70fr, 0.70fr, 0.85fr, 0.68fr, 0.85fr),
    align: (left, left, right, right, right, right, right, right, right, left),
    size: 7.3pt,
    raw_size: 6.8pt,
    inset_x: 3.2pt,
    header: ([Model & Version], [Paradigm], [Feat], [CV OOF AP], [Val PR-AUC], [Val Top100], [*Test PR-AUC*], [*Test Top100*], [*Test ROC*], [Status]),
    [`lvl_std` alone], [Single-feature floor], [1], [n/a], [0.2527], [52.0%], [n/a], [n/a], [n/a], [Floor],
    [`Isolation Forest, tuned`], [Unsup. (0 labels)], [13], [n/a], [0.2259], [43.4%], [n/a], [n/a], [n/a], [Cold-start],
    [`Self-Training` (`0.85`)], [SSL pseudo-labels], [13], [n/a], [0.2114], [36.8%], [n/a], [n/a], [n/a], [Rejected],
    [`Label Spreading` (`k=100`)], [SSL graph diffusion], [13], [n/a], [0.2338], [43.0%], [n/a], [n/a], [n/a], [Rejected],
    [`Random Forest, 100%`], [Oracle (all labels)], [13], [n/a], [0.3203], [56.4%], [n/a], [n/a], [n/a], [Ceiling],
    [`v1 k-NN, tuned`], [Supervised (`PowerTr.`)], [13], [0.2150], [0.2678], [58.0%], [0.2267], [50.0% (5.55x)], [0.6958], [v1 fallback],
    [`v2_lgbm_36feat`], [Calibrated LightGBM], [36], [0.2564 / 0.2441], [0.3201], [56.0%], [0.3109], [*69.0%* (7.66x)], [0.7614], [v2 fallback],
    [*`v3_stacking_54feat`*], [*5-Model Stacking*], [*54*], [*0.2542*], [*0.3319*], [*60.0%*], [*0.3254*], [*68.0%* (7.55x)], [*0.7693*], [*LIVE PROD*],
    [`v4_stack_68feat_rocket`], [Grid + MiniROCKET], [1,076], [0.2478], [*0.3395*], [*62.0%*], [Locked], [Locked], [Locked], [Held at gate],
    [`v4_conformal_ssl_stack`], [Conformal SSL Stack], [1,076], [*0.2566*], [0.3302], [58.0%], [Locked], [Locked], [Locked], [Held at gate],
  ),
  caption: [Master cross-generation leaderboard comparing classical v1, v2, v3, and v4 gate models.],
) <tab-master>

Four conclusions emerge clearly from this progression:
1. *Feature engineering delivered the decisive gain:* Moving from 13 to 36 to 54 behavioral features raised untouched Test PR-AUC by +43.5% (0.2267 to 0.3254) and Test Top-100 hits by +18 thieves per 100 inspections (50 to 68), lifting 100-visit net ROI from +92.6% to +161.9%.
2. *Hard pseudo-labelling failed under class overlap, while indirect SSL succeeded:* Naive Self-Training and Label Spreading generated 62% to 78% false pseudo-thieves because overlapping 13D distributions amplified errors toward the 91% honest majority. Instead, putting the 24,988 unlabelled meters to work in cold-start Isolation Forest scoring, drift baselines, theft archetypes, and Conformal-filtered SSL (`ECE 0.0110` in v4) added safe operational value.
3. *Why 54 base features beat 63 in live Stacking:* Appending 9 `unsup_*` features nudged static validation AP up slightly (0.3385 vs. 0.3331) but lowered 5-fold CV OOF AP (0.2526 vs. 0.2542) and increased cross-fold variance (+/-0.0560 vs. +/-0.0491). Keeping the live stack strictly on 54 per-customer features maximizes stability and avoids any dependency on external peer caches during single-meter inference.
4. *Why Stacking outscored single learners:* Combining leaf-wise, symmetric oblivious, depth-wise, histogram, and linear estimators lowered fold variance (+/-0.0491) while delivering the strongest Test PR-AUC (0.3254) and Test ROC-AUC (0.7693).

// =========================================================================
// CHAPTER 8
// =========================================================================
= Operational Intelligence and Field Safeguards

== Calibrated Risk Tiers and Mondrian Conformal Guarantees (`src/conformal.py`)
Production probabilities are partitioned using thresholds frozen strictly on `val`: *Low* ($< 0.1314$), *Watchlist* ($[0.1314, 0.3341)$, the `val` F1-optimal cutoff achieving 0.3646 F1 on `val` and 0.3521 on `test`), and *High* ($gt.eq 0.3341$, the Top-100 dispatch tier holding test vacation false alarms at 3.01%).

To communicate uncertainty reliably, `MondrianConformalClassifier` (`alpha = 0.10`) computes separate class-conditional non-conformity scores (`p` for honest, `1 - p` for thieves) calibrated on `val` (3,634 honest, 361 thieves) [11]. Empirical coverage reaches *90.04%* on honest meters and *90.30%* on thieves (*90.06%* overall), classifying meters into *Certain Honest* (36.07%), *Certain Theft* (12.92%), and *Uncertain* (51.01%).

== Forensic Explainability, Archetypes, and Counterfactuals
Every flagged meter includes four forensic explanations (`src/forensics.py`, `src/archetypes.py`, `src/counterfactuals.py`):
- *Tamper-onset and DZD loss estimator:* Scans valid changepoints (`pre_mean >= 1.0` kWh, `post_mean <= 0.72 * pre_mean`), pins the estimated tamper date, compares post-onset readings against pre-onset monthly baselines, and quantifies `estimated_stolen_kwh` and `estimated_loss_dzd` at 5.35 DZD/kWh.
- *TreeSHAP drivers, Nearest Twins, and 3-model consensus:* Reports exact TreeSHAP drivers [10], overlays the suspect's curve against its closest labelled thief and honest neighbor, and reports agreement across Stacking v3, calibrated k-NN, and Isolation Forest percentile.
- *Four operational theft archetypes:* `TheftArchetypeClassifier` (K-Means `k = 4` fit on labelled thieves plus top 500 suspicious unlabelled meters) assigns each alert to *Sustained Line Bypass*, *Seasonal / Summer AC Tampering*, *Meter Unplugging & Reporting Gaps*, or *Erratic / Intermittent Toggling*.
- *1-2 feature counterfactual recourse:* Searches across 10 actionable features toward honest medians to identify the minimal behavioral shift required to move a meter below the risk threshold.

== Audit Budget Efficiency and Vacation Protection
Evaluating realistic dispatch budgets of 50, 100, and 500 visits on the 3,995 active `val` meters (361 thieves) confirms substantial efficiency gains over random inspections (@tab-budget and @fig-audit). Even with zero labels, Isolation Forest catches 34 of 50 thieves (68.0%, 7.53x lift) at the extreme Top-50 budget, while `v3_stacking_54feat` delivers 60% on `val` and 68% on `test` at Top-100 while restricting High-tier false alarms on the 518 vacation-like honest meters to *3.09%* (`val`) and *3.01%* (`test`), compared with 41.70% for uncalibrated balanced Random Forest.

#figure(
  booktable(
    columns: (1.2fr, 2.2fr, 0.9fr, 0.9fr, 1.0fr, 1.1fr),
    align: (left, left, right, right, right, right),
    header: ([Budget], [Model], [Thieves], [Hit Rate], [Lift vs. Random], [Fleet Recall]),
    [Top 50 (1.3%)], [Random inspection], [4.5], [9.0%], [1.00x], [1.3%],
    [Top 50 (1.3%)], [`Isolation Forest, tuned` (0 labels)], [*34*], [*68.0%*], [*7.53x*], [*9.4%*],
    [Top 50 (1.3%)], [`k-NN, tuned` (v1 val)], [30], [60.0%], [6.64x], [8.3%],
    [Top 100 (2.5%)], [Random inspection], [9.0], [9.0%], [1.00x], [2.5%],
    [Top 100 (2.5%)], [`k-NN, tuned` (v1 val / test)], [58 / 50], [58.0% / 50.0%], [6.42x / 5.55x], [16.1% (val)],
    [Top 100 (2.5%)], [`v2_lgbm_36feat` (val / test)], [56 / *69*], [56.0% / *69.0%*], [6.20x / *7.66x*], [15.5% (val)],
    [Top 100 (2.5%)], [*`v3_stacking_54feat` (val / test)*], [*60* / *68*], [*60.0%* / *68.0%*], [*6.64x* / *7.55x*], [*16.6%* (val)],
    [Top 500 (12.5%)], [Random inspection], [45.2], [9.0%], [1.00x], [12.5%],
    [Top 500 (12.5%)], [`k-NN, tuned` (v1 val)], [*128*], [*25.6%*], [*2.83x*], [*35.5%*],
  ),
  caption: [Field audit yield across inspection budgets (`report/results/audit_impact_val.csv`, `v2_final_test_results.csv`, `v3_final_test_results.csv`).],
) <tab-budget>

#figure(
  pairbox("/report/figures/audit_01_budget_efficiency.png", "/report/figures/audit_02_vacation_false_alarms.png", height: 53mm),
  caption: [Thieves found across 50-500 visit budgets (left) and false-alarm rates on honest vs. vacation-like meters (right).],
) <fig-audit>

== Early Detection, Active Learning, and Drift Monitoring
- *Early detection horizons (`src/early_detection.py`):* Truncating histories to 180, 365, 730, and 1,034 days (@tab-early) shows CatBoost reaching 44% Top-100 hits after just 6 months and LightGBM reaching 55% after 12 months, proving utilities do not need three years of history before launching audits.
- *Active learning (`src/active_learning.py`):* Over 6 simulated rounds adding 25 verified audits per round (+150 labels) starting from `Val AP = 0.3125`, random querying uncovered only 11 thieves (`Val AP -> 0.3211`), `high_risk` querying recovered *110 thieves* (10x more, `Val AP -> 0.3388`), and `uncertainty` sampling recovered *78 thieves* while lifting validation AP to *0.3401* (`+0.0276`, 61% Top-100 at Round 5) with under-1-second retraining.
- *Batch drift monitor (`src/monitoring.py`):* `detect_batch_drift()` computes per-feature Population Stability Index (`PSI`: $< 0.10$ Healthy, `0.10-0.25` Moderate, $gt.eq 0.25$ Severe) and two-sample Kolmogorov-Smirnov tests against a 2,000-meter training reference before distribution shifts erode precision.

#figure(
  booktable(
    columns: (1.2fr, 0.9fr, 1.5fr, 1.5fr, 2.1fr),
    align: (right, right, center, center, left),
    header: ([Horizon], [Months], [LightGBM Val AP (`Top-100`)], [CatBoost Val AP (`Top-100`)], [Operational Implication]),
    [180 days], [5.9], [0.2095 (40%)], [*0.2217 (44%)*], [Nearly 5x random lift within 6 months],
    [365 days], [12.0], [*0.2488 (55%)*], [0.2361 (50%)], [Well above breakeven after 1 full year],
    [730 days], [24.0], [*0.2788 (59%)*], [0.2726 (58%)], [YoY comparison unlocks near-full accuracy],
    [1,034 days], [34.0], [0.3239 (56%)], [*0.3300 (61%)*], [Full multi-year benchmark],
  ),
  caption: [Early-detection performance across truncated meter history windows (`report/results/v3_early_detection_horizons.csv`).],
) <tab-early>

// =========================================================================
// CHAPTER 9
// =========================================================================
= Deployed System and Field Workflow

== Production Inference Contract (`src/predict.py`)
Every user interface and API endpoint calls the single unified `predict()` pipeline (`model_v3_bundle.joblib` with `v2 -> v1` fallback). It drops `FLAG` automatically, guarantees exact single-row versus batch feature parity, and explicitly labels inactive all-zero meters `Not scorable`. Automated verification runs through `pytest` unit and FastAPI `TestClient` integration tests (`tests/test_ml_pipeline.py`, `tests/test_api.py`).

== FastAPI and Next.js Control Room (`backend/`, `frontend/`)
The production web platform exposes 18 FastAPI endpoints (`backend/main.py`) consumed by a Next.js 15 + Tailwind + Recharts interface across six operational routes:
- `/` (Grid Overview): Active/inactive fleet telemetry, model metadata, and summary KPIs.
- `/queue` (Batch Ranking & ROI): Ranks batches or CSV uploads, plots utility audit ROI curves (`optimize_audit_roi()`), and exports CSV/Excel dispatch lists.
- `/inspector` (Meter Forensics & SQLite Case Tracker): Interactive time-series, missingness, and YoY charts, TreeSHAP drivers, tamper-onset DZD loss, Nearest-Twin overlay, Tamper Lab simulation (`/api/simulate`), one-click PDF ticket (`app/ticket.py`), and persistent SQLite workflow tracking (`backend/case_store.py`: `queued -> dispatched -> confirmed_theft | false_alarm`).
- `/active-learning`: Syncs confirmed field outcomes into sub-second retraining and recommends next queries.
- `/models` and `/grid-3d`: Benchmark leaderboards, conformal calibration summaries, PSI/KS drift checks, and a WebGL2 3D feeder/meter digital twin.

== Legacy Streamlit App and Printable Inspection Ticket (`app/`)
The original multi-page Streamlit app (`Home`, `Meter Inspector`, `Batch Ranking`) and shared ReportLab A4 PDF Inspection Ticket (`app/ticket.py`) remain preserved (@fig-ui-top and @fig-ui-bot), embedding the meter's risk tier, daily sparkline, automated alerts, and an on-site holiday check for dispatch technicians. All source modules, notebooks, trained model bundles, tests, and deployment services are hosted in the project GitHub repository (Chapter 11).

#figure(
  pairbox("/report/figures/home_overview_clean.png", "/docs/images/meter_inspector_overview.png", height: 41mm),
  caption: [Deployed Home leaderboard (left) and single-meter Inspector scoring `0387DD8A07E07FDA6271170F86AD9151` (right).],
) <fig-ui-top>

#figure(
  pairbox("/docs/images/meter_inspector_month_and_quality.png", "/docs/images/batch_ranking_overview.png", height: 41mm),
  caption: [Month-by-month YoY and availability heatmap (left) and ranked Batch Audit queue (right).],
) <fig-ui-bot>

// =========================================================================
// CHAPTER 10
// =========================================================================
= Conclusion, Limitations, and Utility Rollout Roadmap

== Summary of Results
Under a realistic semi-supervised regime (10% labelled audits alongside 90% unlabelled streams), converting 42,372 noisy daily smart-meter series into 54 strictly per-customer behavioral features and training a calibrated 5-model `StackingClassifier` (`v3_stacking_54feat`) improved untouched test PR-AUC from 0.2267 (v1) to 0.3109 (v2) to *0.3254 (v3)*. On a 100-meter inspection queue, precision reaches *68.0%* (7.55x random checks), turning utility field audit economics from a -65.3% loss into a +161.9% net gain while restricting High-tier false alarms on vacationing honest subscribers to *3.01%*. Meanwhile, label-free Isolation Forest reaches 68.0% precision in the Top-50 without a single audit label, offering immediate cold-start utility.

== Honest Limitations and Next Steps for Utility Deployment
1. *Regional tariff and baseline recalibration:* SGCC originates from China (2014-2016). Before deploying on any new regional distribution grid, fixed kWh parameters (such as the `P75 >= 1.0` kWh/day activity gate) and local tariff/visit costs must be calibrated on local pilot feeds via the active-learning loop.
2. *Unscoreable all-zero meters (6.51%):* The 2,759 identically zero meters cannot be ranked from kWh curves alone and still require routine administrative verification to distinguish vacant residences from total meter disconnections.
3. *Daily resolution vs. transformer feeder balance:* Daily kWh totals miss intra-day voltage sags, power factor ($cos phi$), and feeder energy balance (MV/LV substation meter minus sum of downstream subscriber meters). Combining utility feeder-balance residuals with our 54 behavioral features is the natural next upgrade to expose constant-fraction bypasses.
4. *Residual Watchlist vacation overlap:* While High-tier alerts hold vacation false alarms at 3.01%, Watchlist alerts (14.09% on `val`) still call for the on-site residency verification built into our PDF dispatch ticket.

// =========================================================================
// CHAPTER 11
// =========================================================================
= GitHub Repository

The complete source code, Jupyter notebooks, feature-engineering modules, training scripts, FastAPI/Next.js Control Room, Streamlit prototype, automated test suite, and technical documentation are available on GitHub:

#takeaway[Official Project Repository][
  *GitHub Repository:* #link("https://github.com/habdeselam/smart-meter-theft-watchdog")[https://github.com/habdeselam/smart-meter-theft-watchdog]
]

#figure(
  booktable(
    columns: (1.3fr, 3.7fr),
    align: (left, left),
    header: ([Directory], [Contents & Reproducibility Role]),
    [`src/`], [Deterministic `clean()`, `is_active()`, feature extractors (`v1`-`v4`, `unsup_*`), split/evaluation contracts, training pipelines (`train_v2.py` to `train_v4.py`), conformal, SHAP, archetypes, counterfactuals, drift/ROI monitoring, and unified `predict()` inference],
    [`notebooks/`], [End-to-end exploratory, cleaning, behavioral, semi-supervised (`04`-`08`), comparison (`09`), and post-audit diagnostic (`10`) Jupyter notebooks],
    [`backend/` & `frontend/`], [18-endpoint FastAPI REST server (`backend/main.py`), SQLite audit case tracker (`backend/case_store.py`), and Next.js 15 + Tailwind + Recharts Control Room],
    [`app/`], [Streamlit multi-page field console (`Home`, `Meter Inspector`, `Batch Ranking`) and ReportLab A4 PDF inspection ticket generator (`app/ticket.py`)],
    [`tests/`], [Automated `pytest` ML contract and FastAPI `TestClient` integration tests (`test_ml_pipeline.py`, `test_api.py`)],
    [`report/`], [Typst source (`report.typ`), Markdown companion (`report.md`), verified metrics CSVs (`report/results/`), and publication figures (`report/figures/`)],
  ),
  caption: [Repository structure available at `https://github.com/habdeselam/smart-meter-theft-watchdog`.],
) <tab-repo>

// =========================================================================
// REFERENCES
// =========================================================================
#heading(numbering: none, outlined: true)[References]
#set text(size: 9pt)
#set par(leading: 0.58em, spacing: 0.55em)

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
