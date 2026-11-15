# Smart Meter Electricity Theft & Consumption Anomaly Watchdog
> **A Semi-Supervised Machine Learning System for Grid Integrity & Field Audit Optimization**

**Course:** Machine Learning Mini-Project  
**Institution:** ESI-SBA (École Supérieure en Informatique 08-Mai-1945, Sidi Bel Abbès)  
**Supervisor:** Dr. N. DIF  
**Team:** 4 Students  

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
- **Execution Roadmap (PDF):** [`Project_Roadmap_Smart_Meter_Watchdog.pdf`](Project_Roadmap_Smart_Meter_Watchdog.pdf)
- **Project Proposal Summary (PDF):** [`Project_Summary_Smart_Meter_Watchdog.pdf`](Project_Summary_Smart_Meter_Watchdog.pdf)
- **Course Assignment Guidelines (PDF):** [`Mini_Projet.pdf`](Mini_Projet.pdf)

---

## 🗂️ Project Architecture & Layout
```text
miniProjet/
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
├── Project_Roadmap_Smart_Meter_Watchdog.pdf
├── Project_Summary_Smart_Meter_Watchdog.pdf
├── requirements.txt
└── README.md
```

---

## 👥 Team Work Breakdown (4-Student Ownership)
| Member | Role | Core Responsibility |
| :--- | :--- | :--- |
| **Student 1** | **Lead ML / Semi-Supervised** | Self-Training, Label Spreading (RBF & KNN graphs), hyperparameter sweeps, F1-score optimization. |
| **Student 2** | **Data & Feature Engineering** | Preprocessing, sensor fault handling, Vacation Filter formulation (persistence & recovery index). |
| **Student 3** | **Deployment & UI/UX** | Interactive Streamlit web app, customer search, risk gauge, Plotly anomaly curves, PDF ticket generator. |
| **Student 4** | **Benchmarking, Report & Defense** | Evaluation metrics (PR-AUC, false alarm matrix), final PDF report compilation, Sonelgaz strategic deck (PPTX). |

---

## 🚀 Getting Started
```bash
# 1. Clone repository
git clone <repo-url>
cd miniProjet

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```
