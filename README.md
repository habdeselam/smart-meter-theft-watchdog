# Smart Meter Electricity Theft & Consumption Anomaly Watchdog
> **A Semi-Supervised Machine Learning System for Grid Integrity & Field Audit Optimization**

**Course:** Machine Learning Mini-Project  
**Institution:** ESI-SBA (École Supérieure en Informatique 08-Mai-1945, Sidi Bel Abbès)  
**Supervisor:** Dr. N. DIF  
**Team:** 2 Students  

---

## 📌 Executive Summary
Power distribution networks worldwide—and notably in Algeria under Sonelgaz—face severe operational challenges from unmetered electricity theft and illegal line tapping. These bypasses lead to:
1. **Transformer Overloads & Blackouts** during scorching summer heatwaves (e.g. in Sidi Bel Abbès, Oran, Biskra).
2. **Lethal Fire & Electrocution Hazards** caused by non-standard wiring bypassing circuit breakers.
3. **Severe Under-Voltage (*Sous-tension*)** damaging household appliances of honest subscribers.
4. **Prohibitive Field Audit Costs**, where random door-to-door checks yield $<10\%$ detection efficiency.

This project delivers an end-to-end **Semi-Supervised Learning (SSL)** solution (Self-Training and Graph-based Label Spreading) that leverages a small set of verified field audits (~10%) alongside massive uninspected smart meter streams (~90%) to detect theft with high precision while eliminating false alarms triggered by innocent traveling/vacationing citizens.

---

## 📑 Core Documentation
- **Current Roadmap (2 students, 3 weeks):** [`ROADMAP.md`](ROADMAP.md)
- **Original Roadmap (PDF, 4 students, replaced by `ROADMAP.md`):** [`Project_Roadmap_Smart_Meter_Watchdog.pdf`](Project_Roadmap_Smart_Meter_Watchdog.pdf)
- **Project Proposal Summary (PDF):** [`Project_Summary_Smart_Meter_Watchdog.pdf`](Project_Summary_Smart_Meter_Watchdog.pdf)
- **Course Assignment Guidelines (PDF):** [`Mini_Projet.pdf`](Mini_Projet.pdf)

---

## 🗂️ Project Architecture & Layout
```text
smart-meter-theft-watchdog/
├── data/
│   ├── raw/                 # Unpacked SGCC dataset (gitignored)
│   └── processed/           # Imputed, scaled, and feature matrices (gitignored)
├── notebooks/
│   ├── 01_eda_and_cleaning.ipynb
│   ├── 02_feature_engineering.ipynb
│   └── 03_semi_supervised_modeling.ipynb
├── src/
│   ├── __init__.py
│   ├── preprocessing.py     # Linear interpolation, outlier winsorizing, RobustScaler
│   ├── features.py          # Drop persistence ratio, recovery index, volatility
│   └── models.py            # SelfTrainingClassifier & LabelSpreading wrappers
├── app/
│   ├── app.py               # Streamlit web application
│   └── utils.py             # Plotly time-series visualizer & audit ticket generator
├── report/                  # LaTeX / Markdown report source & before/after figures
├── presentation/            # Oral defense slides (PPTX)
├── ROADMAP.md               # Current plan: 2 students, 3 weeks
├── Project_Roadmap_Smart_Meter_Watchdog.pdf
├── Project_Summary_Smart_Meter_Watchdog.pdf
├── requirements.txt
└── README.md
```

---

## 👥 Team Work Breakdown (2 Students, split by method)
Each student owns one semi-supervised method end to end: data analysis, features, baseline, model, tuning, evaluation, app page and report sections. Full plan, day by day: [`ROADMAP.md`](ROADMAP.md).

| Member | Track | Core Responsibility |
| :--- | :--- | :--- |
| **Student A** | **Self-Training** | Data-quality analysis, cleaning pipeline (`clean()`), level & volatility features, Random Forest baseline, Self-Training, meter inspector app page. |
| **Student B** | **Label Spreading** | Behaviour analysis, label hiding & metrics (`make_split()`, `evaluate()`), drop & recovery features, kNN baseline, Label Spreading, batch ranking app page. |

---

## 🚀 Getting Started
```bash
# 1. Clone repository
git clone https://github.com/habdeselam/smart-meter-theft-watchdog.git
cd smart-meter-theft-watchdog

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 📦 Dataset
**SGCC dataset** (State Grid Corporation of China): 42,372 customers, one kWh reading per day for 1,034 days (1 Jan 2014 – 31 Oct 2016), with a `FLAG` label (0 = honest, 1 = theft; 3,615 thieves, 8.53%).

The `data/` folder is gitignored, so each of us downloads the data locally:
1. Download `data.z01`, `data.z02` and `data.zip` from <https://github.com/henryRDlab/ElectricityTheftDetection> into `data/raw/`.
2. Open `data.zip` with **7-Zip** or **WinRAR** to extract `data.csv` (175 MB). Windows' built-in zip cannot open split archives.
3. Check: `pd.read_csv("data/raw/data.csv").shape` must be `(42372, 1036)`.

⚠️ The date columns in `data.csv` are sorted as text (`2014/1/1`, `2014/1/10`, …). Re-sort them by date before any time-based work.

**Citation (required by the dataset authors):** Z. Zheng, Y. Yang, X. Niu, H.-N. Dai, Y. Zhou, "Wide and Deep Convolutional Neural Networks for Electricity-Theft Detection to Secure Smart Grids", *IEEE Transactions on Industrial Informatics*, vol. 14, no. 4, pp. 1606–1615, 2018.
