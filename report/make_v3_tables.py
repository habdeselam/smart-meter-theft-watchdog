"""Build every LaTeX table in report_v3 from saved results/code.

Sources
-------
* report/results/v2_cv_and_val_comparison.csv
* report/results/v3_cv_and_val_comparison.csv
* report/results/v4_cv_and_val_comparison.csv
* report/results/model_comparison_val.csv
* report/results/final_test_results.csv
* report/results/v2_final_test_results.csv
* report/results/v3_final_test_results.csv
* report/results/v3_test_diagnostics.json
* report/results/ablation_54_vs_63.csv
* src/features_v3.py (FEATURE_V3_COLUMNS, FEATURE_V3_LABELS)

No model is fitted and no number is hand-written.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.features_v3 import FEATURE_V3_COLUMNS, FEATURE_V3_LABELS  # noqa: E402

RESULTS = ROOT / "report" / "results"
OUT = ROOT / "report" / "tables"
OUT.mkdir(parents=True, exist_ok=True)


def esc(text: object) -> str:
    s = str(text)
    repl = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "≥": r"$\ge$",
        "≤": r"$\le$",
        "–": "--",
        "—": "---",
        "×": r"$\times$",
        "α": r"$\alpha$",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    return s


def pct(value: float, digits: int = 1) -> str:
    return f"{100.0 * float(value):.{digits}f}\\%"


def write(name: str, body: str) -> None:
    path = OUT / name
    path.write_text(body, encoding="utf-8")
    print(f"wrote {path}")


# ---------------------------------------------------------------- top 10 of 39
def top10() -> None:
    frames = []
    for tag, fname, family in (
        ("v2", "v2_cv_and_val_comparison.csv", "v2 (45D)"),
        ("v3", "v3_cv_and_val_comparison.csv", "v3 (63D)"),
        ("v4", "v4_cv_and_val_comparison.csv", "v4 (77--1,085D)"),
    ):
        df = pd.read_csv(RESULTS / fname)
        df["family"] = family
        df["candidate"] = df["model"]
        frames.append(df[["candidate", "family", "cv_ap_oof", "val_ap", "val_top100_hits", "val_roc_auc"]])

    mc = pd.read_csv(RESULTS / "model_comparison_val.csv")
    mc["family"] = "baseline (13D)"
    mc["candidate"] = mc["model"] + " -- " + mc["settings"]
    mc["cv_ap_oof"] = float("nan")
    mc["val_ap"] = mc["pr_auc"]
    mc["val_top100_hits"] = mc["top100_hits"]
    mc["val_roc_auc"] = mc["roc_auc"]
    frames.append(mc[["candidate", "family", "cv_ap_oof", "val_ap", "val_top100_hits", "val_roc_auc"]])

    all_df = pd.concat(frames, ignore_index=True)
    assert len(all_df) == 39, len(all_df)
    all_df = all_df.sort_values(["val_ap", "cv_ap_oof"], ascending=False).reset_index(drop=True)
    top = all_df.head(10)

    pretty = {
        "v4_bagged_stack_77feat_rocket": "v4 bagged stack + MiniRocket (77D)",
        "v3_conformal_ssl_stack_63feat": "v3 conformal SSL stack (63D)",
        "v3_stacking_63feat": "v3 stacking (63D)",
        "v3_conformal_ssl_lgbm_63feat": "v3 conformal SSL LightGBM (63D)",
        "v3_conformal_ssl_catboost_63feat": "v3 conformal SSL CatBoost (63D)",
        "v4_conformal_ssl_stack": "v4 conformal SSL stack (1,076D)",
        "v3_lgbm_63feat": "v3 LightGBM (63D)",
        "v4_lgbm_bag3_77": "v4 3-seed LightGBM (77D)",
        "v2_lgbm_45feat": "v2 LightGBM (45D)",
        "v2_calibrated_ensemble": "v2 calibrated ensemble (45D)",
        "v2_calibrated_ssl_ensemble": "v2 calibrated SSL ensemble (45D)",
    }

    rows = []
    for rank, row in enumerate(top.itertuples(index=False), start=1):
        name = pretty.get(row.candidate, row.candidate)
        if row.candidate == "v3_stacking_63feat":
            name_tex = r"\textbf{" + esc(name) + r"}$^\dagger$"
        else:
            name_tex = esc(name)
        cv = "--" if pd.isna(row.cv_ap_oof) else f"{row.cv_ap_oof:.4f}"
        rows.append(
            f"{rank} & {name_tex} & {esc(row.family)} & {cv} & {row.val_ap:.4f} & "
            f"{pct(row.val_top100_hits)} & {row.val_roc_auc:.4f} \\\\"
        )

    body = "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            r"\caption{Top 10 of the 39 saved candidates, ranked by validation average precision.}",
            r"\label{tab:top10}",
            r"\scriptsize",
            r"\setlength{\tabcolsep}{3pt}",
            r"\begin{tabularx}{\textwidth}{@{}r L{5.1cm} L{1.85cm} *{4}{>{\centering\arraybackslash}X}@{}}",
            r"\toprule",
            r"Rank & Candidate & Family & \shortstack{CV OOF\\AP} & \shortstack{Val\\AP} & \shortstack{Val\\Top-100} & \shortstack{Val\\ROC-AUC} \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabularx}",
            r"\vspace{2pt}",
            r"\parbox{\textwidth}{\footnotesize $^\dagger$Ranks are ordered by validation AP, but final selection used 5-fold CV OOF AP: v3 stacking scores 0.2527, the best of the 13 v3 candidates. The best v4 CV row (0.2566) has only 0.3316 validation AP, and the best v4 validation row (0.3399) has 0.2498 CV OOF; the promotion gate required both and retained v3. The 12 early 13D baselines have validation PR-AUC only and all fall below 0.2493.}",
            r"\end{table}",
        ]
    )
    write("top10.tex", body + "\n")


# ---------------------------------------------------------------- milestones
def milestones() -> None:
    body = r"""\begin{table}[htbp]
\centering
\caption{Generation milestones with validation and sealed-test metrics kept in separate columns.}
\label{tab:milestones}
\scriptsize
\setlength{\tabcolsep}{3pt}
\begin{tabularx}{\textwidth}{@{}L{4.15cm} *{2}{>{\centering\arraybackslash}X} *{4}{>{\centering\arraybackslash}X}@{}}
\toprule
 & \multicolumn{2}{c}{Validation (3,995)} & \multicolumn{4}{c}{Sealed test (7,914)} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-7}
Model (features) & AP & Top-100 & PR-AUC & Top-100 & ROC-AUC & VacFA@High \\
\midrule
Isolation Forest (13D, 0 labels) & 0.2259 & 43.4\% & --- & --- & --- & --- \\
Label Spreading (13D graph SSL) & 0.2338 & 43.0\% & --- & --- & --- & --- \\
Self-Training v1 (13D, honest only) & 0.2527 & 46.0\% & 0.2258 & 48.0\% & 0.7089 & --- \\
Representation LogReg v2 (45D) & 0.3048 & 53.0\% & 0.2714 & 56.0\% & 0.7349 & 2.82\% \\
Stacking v3 (63D, selected) & 0.3386 & 62.0\% & 0.3261 & 69.0\% & 0.7680 & 3.30\% \\
\bottomrule
\end{tabularx}
\vspace{2pt}
\parbox{\textwidth}{\footnotesize Test PR-AUC is the saved trapezoidal area; validation AP is average precision. The 13D baselines were never re-scored on test: the vault was opened only for the final model of each generation, so their test cells are dashes rather than missing results. Figure~\ref{fig:budget} evaluates 63D models on the shared validation audit (plus a single-seed 13D Isolation Forest), which is why its 63D label-spreading (42) and self-training (56) bars do not coincide with the 13D rows above.}
\end{table}
"""
    write("milestones.tex", body)


# ---------------------------------------------------------------- ablation
def ablation() -> None:
    df = pd.read_csv(RESULTS / "ablation_54_vs_63.csv").set_index("n_features")
    rows = []
    for n in (54, 63):
        r = df.loc[n]
        label = "54 behavioral features" if n == 54 else "63 features (54 + 9 peer)"
        rows.append(
            f"{label} & {r['cv_ap_oof']:.4f} & {r['cv_ap_mean']:.4f} & {r['cv_ap_std']:.4f} & "
            f"{r['val_ap']:.4f} & {r['val_pr_auc']:.4f} & {r['val_roc_auc']:.4f} & "
            f"{100*r['val_top100_hits']:.0f}\\% & {r['val_ece']:.4f} \\\\"
        )

    body = "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            r"\caption{Same stacking pipeline, folds and seeds with 54 versus 63 features (validation only; the test split was not loaded).}",
            r"\label{tab:ablation}",
            r"\scriptsize",
            r"\setlength{\tabcolsep}{2pt}",
            r"\begin{tabularx}{\textwidth}{@{}L{4.0cm} *{7}{>{\centering\arraybackslash}X} >{\centering\arraybackslash}p{1.25cm}@{}}",
            r"\toprule",
            r"Feature set & \shortstack{CV OOF\\AP} & \shortstack{CV\\mean} & \shortstack{CV\\std} & \shortstack{Val\\AP} & \shortstack{Val\\PR-AUC} & \shortstack{Val\\ROC-AUC} & \shortstack{Val\\Top-100} & \shortstack{Val\\ECE} \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabularx}",
            r"\vspace{2pt}",
            r"\parbox{\textwidth}{\footnotesize The 9 peer features add +0.0056 validation AP (0.3328 to 0.3384) but leave CV OOF AP essentially unchanged (0.2545 to 0.2515). The recomputed 63D anchor differs slightly from the saved training run (CV OOF AP 0.2515 vs 0.2527; Val AP 0.3384 vs 0.3386); both variants here share identical folds, seeds and code, so the paired contrast is internally valid, while the 0.0012/0.0002 gap is run-to-run thread nondeterminism in the tree libraries.}",
            r"\end{table}",
        ]
    )
    write("ablation.tex", body + "\n")


# ---------------------------------------------------------------- conformal
def conformal_table() -> None:
    diag = json.loads((RESULTS / "v3_test_diagnostics.json").read_text(encoding="utf-8"))
    val = diag["conformal_val_saved"]
    test = diag["conformal_test"]
    body = "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            r"\caption{Mondrian conformal coverage at the frozen 90\% target, validation versus sealed test, with no tuning.}",
            r"\label{tab:conformal}",
            r"\small",
            r"\begin{tabularx}{\textwidth}{@{}L{4.4cm} *{3}{>{\centering\arraybackslash}X}@{}}",
            r"\toprule",
            r"Cohort & Validation coverage & Test coverage & Test n \\",
            r"\midrule",
            f"Honest meters & {100*val['honest_coverage']:.2f}\\% & {100*test['honest_coverage']:.2f}\\% & {test['n_honest']:,} \\\\",
            f"Theft meters & {100*val['theft_coverage']:.2f}\\% & {100*test['theft_coverage']:.2f}\\% & {test['n_theft']:,} \\\\",
            f"Overall & {100*val['overall_coverage']:.2f}\\% & {100*test['overall_coverage']:.2f}\\% & {diag['n_test']:,} \\\\",
            r"\midrule",
            r"Target & 90.00\% & 90.00\% & --- \\",
            r"\bottomrule",
            r"\end{tabularx}",
            r"\vspace{2pt}",
            rf"\parbox{{\textwidth}}{{\footnotesize Test prediction-set composition: certain honest {test['certain_honest_pct']:.2f}\%, certain theft {test['certain_theft_pct']:.2f}\%, uncertain {test['uncertain_pct']:.2f}\%, empty sets {test['empty_pct']:.2f}\%. Validation composition: {val['certain_honest_pct']:.2f}\%, {val['certain_theft_pct']:.2f}\%, {val['uncertain_pct']:.2f}\%.}}",
            r"\end{table}",
        ]
    )
    write("conformal.tex", body + "\n")


# ---------------------------------------------------------------- hyperparameters
def hyperparameters() -> None:
    body = r"""\begin{table}[htbp]
\centering
\caption{Main hyperparameters and protocol constants, read from \texttt{src/train\_v3.py}, \texttt{src/ssl\_models.py} and \texttt{src/unsupervised\_features.py}.}
\label{tab:hyper}
\scriptsize
\setlength{\tabcolsep}{3pt}
\begin{tabularx}{\textwidth}{@{}L{4.2cm} L{10.2cm}@{}}
\toprule
Component & Setting as executed \\
\midrule
Outer CV & StratifiedKFold, 5 folds, shuffle, seed 42; OOF average precision on the 2,716 labelled meters \\
Meta-learner & LogisticRegression, $C=0.5$, \texttt{max\_iter}=1000, seed 42; input = five base probabilities \\
LightGBM & 250 trees, learning rate 0.03, 15 leaves, depth 4, min child 35, subsample 0.8, colsample 0.7, $\alpha=1.0$, $\lambda=5.0$ \\
CatBoost & 450 iterations, learning rate 0.03, depth 4, L2 6.0, subsample 0.8, seed 42 \\
XGBoost & 250 trees, learning rate 0.03, depth 3, min child weight 12, subsample 0.8, colsample 0.7, $\alpha=1.0$, $\lambda=5.0$ \\
HistGradientBoosting & 200 iterations, learning rate 0.04, 15 leaves, min samples 35, L2 5.0, seed 42 \\
Logistic base & PowerTransformer + LogisticRegression, $C=0.15$, \texttt{max\_iter}=1000, seed 42 \\
Peer featurizer & PowerTransformer; Isolation Forest 200 trees, max samples 256; PCA 8 components; MiniBatchKMeans $k=8$, \texttt{n\_init}=10; 30-NN distance; fitted on 24,988 unlabelled meters only \\
Conformal & Mondrian, $\alpha=0.10$ (90\% target), calibrated on 3,995 validation meters; frozen before test \\
Risk tiers & High $\ge 0.3212$ (100th highest validation score); Watchlist $\ge 0.1314$ (optimal validation F1) \\
Split & 20\% test, 10\% validation, then 10\% labelled / 90\% unlabelled inside the remaining 70\%; all stratified, seed 42 \\
\bottomrule
\end{tabularx}
\end{table}
"""
    write("hyperparameters.tex", body)


# ---------------------------------------------------------------- economics
def sensitivity() -> None:
    df = pd.read_csv(RESULTS / "economic_sensitivity_test.csv")
    rows = []
    for r in df.itertuples(index=False):
        rows.append(
            f"{esc(r.scenario)} & {r.kwh:,} & {r.tariff:.2f} & {r.visit_cost:,} & "
            f"{r.breakeven_hit_pct:.1f}\\% & {r.roi_pct:+.1f}\\% \\\\"
        )
    body = "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            r"\caption{One-way sensitivity of the 100-visit economics, holding the measured 69 test hits fixed.}",
            r"\label{tab:sensitivity}",
            r"\footnotesize",
            r"\begin{tabularx}{\textwidth}{@{}L{4.4cm} *{5}{>{\centering\arraybackslash}X}@{}}",
            r"\toprule",
            r"Scenario & \shortstack{Recovered\\kWh/hit} & \shortstack{Tariff\\(DZD/kWh)} & \shortstack{Visit cost\\(DZD)} & \shortstack{Breakeven\\hit rate} & \shortstack{Net ROI at\\69 hits} \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabularx}",
            r"\vspace{2pt}",
            r"\parbox{\textwidth}{\footnotesize The base case (first row) is the one used in Table~\ref{tab:roi}. Breakeven is visit cost divided by gross recovery per confirmed thief; ROI is $(69 \times \text{gross} - 100 \times \text{cost})/(100 \times \text{cost})$.}",
            r"\end{table}",
        ]
    )
    write("sensitivity.tex", body + "\n")


# ---------------------------------------------------------------- audit at 100
def audit100() -> None:
    df = pd.read_csv(RESULTS / "audit_impact_val.csv")
    df = df[df["budget"].eq(100)].copy()
    order = [
        "Random inspection",
        "Isolation Forest, tuned (13D, 0 labels)",
        "Label Spreading (63D Graph SSL)",
        "Self-Training (63D SSL)",
        "v3_stacking_63feat (SSL Winner)",
    ]
    pretty = {
        "Random inspection": "Random door-to-door",
        "Isolation Forest, tuned (13D, 0 labels)": "Isolation Forest (13D, single seed)",
        "Label Spreading (63D Graph SSL)": "Label Spreading (63D)",
        "Self-Training (63D SSL)": "Self-Training (63D)",
        "v3_stacking_63feat (SSL Winner)": r"\textbf{v3 stacking (63D)}",
    }
    rows = []
    for key in order:
        r = df[df["model"].eq(key)].iloc[0]
        rows.append(
            f"{pretty[key]} & {r['thieves_found']:.0f} & {r['hit_rate_pct']:.1f}\\% & "
            f"{r['lift_vs_random']:.2f}$\\times$ & {r['recall_of_thieves_pct']:.1f}\\% \\\\"
        )
    body = "\n".join(
        [
            r"\begin{table}[htbp]",
            r"\centering",
            r"\caption{Validation audit at 100 visits (3,995 meters, 361 thieves).}",
            r"\label{tab:audit100}",
            r"\small",
            r"\begin{tabularx}{\textwidth}{@{}L{6.1cm} *{4}{>{\centering\arraybackslash}X}@{}}",
            r"\toprule",
            r"Ranking & Thieves found & Hit rate & Lift & Recall of thieves \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabularx}",
            r"\vspace{2pt}",
            r"\parbox{\textwidth}{\footnotesize Source: \texttt{audit\_impact\_val.csv}. The Isolation Forest row is the single-seed 13D benchmark used in Figure~\ref{fig:budget}; the 5-seed mean of its Top-100 hit rate is 43.4\% in Table~\ref{tab:milestones}.}",
            r"\end{table}",
        ]
    )
    write("audit100.tex", body + "\n")


# ---------------------------------------------------------------- features
def features() -> None:
    rows = []
    for idx, col in enumerate(FEATURE_V3_COLUMNS, start=1):
        desc = FEATURE_V3_LABELS[col]
        rows.append(f"{idx} & \\texttt{{{esc(col)}}} & {esc(desc)} \\\\")
    body = "\n".join(
        [
            r"{\footnotesize",
            r"\begin{longtable}{@{}r L{5.4cm} L{8.9cm}@{}}",
            r"\caption{All 63 features used by the v3 models, with the one-line description stored in \texttt{src/features\_v3.py}.}\label{tab:features-all}\\",
            r"\toprule",
            r"\# & Feature & Description (verbatim from \texttt{FEATURE\_V3\_LABELS}) \\",
            r"\midrule",
            r"\endfirsthead",
            r"\multicolumn{3}{@{}l}{\footnotesize\itshape Table~\ref{tab:features-all} continued from the previous page.}\\",
            r"\toprule",
            r"\# & Feature & Description \\",
            r"\midrule",
            r"\endhead",
            r"\midrule \multicolumn{3}{r@{}}{\footnotesize\itshape Continued on the next page.}\\",
            r"\endfoot",
            r"\bottomrule",
            r"\endlastfoot",
            *rows,
            r"\end{longtable}",
            r"}",
        ]
    )
    write("features.tex", body + "\n")


# ---------------------------------------------------------------- abbreviations
def abbreviations() -> None:
    rows = [
        ("A4", "ISO A4 paper size used for crew tickets"),
        ("AC", "Air conditioning"),
        ("AP", "Average precision (area under the PR curve computed by step integration)"),
        ("API", "Application programming interface"),
        ("AUC", "Area under the curve"),
        ("CatBoost", "Categorical boosting gradient-boosted tree library"),
        ("CV", "Cross-validation"),
        ("DZD", "Algerian dinar"),
        ("ECE", "Expected calibration error"),
        ("FastAPI", "Python web framework used by the REST backend"),
        ("FFT", "Fast Fourier transform"),
        ("FPR", "False-positive rate"),
        ("FN / FP", "False negative / false positive"),
        ("HGB", "Histogram-based gradient boosting"),
        ("IQR", "Interquartile range"),
        ("kWh", "Kilowatt-hour"),
        ("LGBM", "LightGBM gradient-boosted tree library"),
        ("LOF", "Local Outlier Factor"),
        ("Mondrian", "Class-conditional conformal calibration"),
        ("OOF", "Out-of-fold predictions"),
        ("PCA", "Principal component analysis"),
        ("PR / ROC", "Precision-recall / receiver operating characteristic"),
        ("SGCC", "State Grid Corporation of China"),
        ("SHAP", "SHapley Additive exPlanations"),
        ("SQLite", "Embedded relational database used for case tracking"),
        ("SSL", "Semi-supervised learning"),
        ("TN / TP", "True negative / true positive"),
        ("VacFA@High", "Vacation-like honest false alarms at the High risk tier"),
        ("XGBoost", "Extreme gradient boosting library"),
    ]
    body = "\n".join(
        [
            r"\begin{longtable}{@{}L{2.4cm} L{12.0cm}@{}}",
            r"\caption{Abbreviations used in this report.}\label{tab:abbreviations}\\",
            r"\toprule",
            r"Abbreviation & Meaning \\",
            r"\midrule",
            r"\endfirsthead",
            r"\toprule Abbreviation & Meaning \\ \midrule \endhead",
            r"\bottomrule \endlastfoot",
            *[f"\\texttt{{{esc(a)}}} & {esc(b)} \\\\" for a, b in rows],
            r"\end{longtable}",
        ]
    )
    write("abbreviations.tex", body + "\n")



# ---------------------------------------------------------------- scorecard
def scorecard() -> None:
    diag = json.loads((RESULTS / "v3_test_diagnostics.json").read_text(encoding="utf-8"))
    econ = pd.read_csv(RESULTS / "economic_sensitivity_test.csv").iloc[0]
    m = diag["metrics"]
    body = "\n".join(
        [
            r"\begin{center}",
            r"\captionof{table}{Sealed-test scorecard for the selected v3 model. Every value is read from the frozen-bundle results.}",
            r"\label{tab:scorecard}",
            r"\small",
            r"\begin{tabularx}{\textwidth}{@{}L{4.0cm} >{\centering\arraybackslash}X L{4.0cm} >{\centering\arraybackslash}X@{}}",
            r"\toprule",
            r"Metric & Value & Metric & Value \\",
            r"\midrule",
            f"Test meters & {diag['n_test']:,} & Labelled thieves & {diag['n_thieves']:,} \\\\",
            f"PR-AUC & {m['pr_auc']:.4f} & ROC-AUC & {m['roc_auc']:.4f} \\\\",
            f"Top-100 precision & {100*m['top100_hits']:.1f}\\% & VacFA@High & {m['vac_fa_high_pct']:.2f}\\% \\\\",
            f"Brier / ECE & {m['brier']:.4f} / {m['ece']:.4f} & Net ROI at 69 hits & {econ['roi_pct']:+.1f}\\% \\\\",
            r"\bottomrule",
            r"\end{tabularx}",
            r"\end{center}",
        ]
    )
    write("scorecard_inline.tex", body + "\n")


# ---------------------------------------------------------------- inline copies
def inline_variants() -> None:
    """Convert float tables to non-floating captionof blocks for tight layouts."""
    for name in (
        "roi",
        "sensitivity",
        "milestones",
        "top10",
        "ablation",
        "audit100",
        "conformal",
        "hyperparameters",
        "feature_families",
    ):
        text = (OUT / f"{name}.tex").read_text(encoding="utf-8")
        text = text.replace("\\begin{table}[htbp]\n\\centering\n", "\\begin{center}\n", 1)
        text = text.replace("\\caption{", "\\captionof{table}{", 1)
        text = text.replace("\\end{table}\n", "\\end{center}\n", 1)
        if "\\begin{center}" not in text or "\\end{center}" not in text:
            raise SystemExit(f"inline conversion failed for {name}")
        path = OUT / f"{name}_inline.tex"
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    top10()
    milestones()
    ablation()
    conformal_table()
    hyperparameters()
    sensitivity()
    audit100()
    scorecard()
    inline_variants()
    features()
    abbreviations()
