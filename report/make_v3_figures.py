"""Generate print-ready v3 report figures from saved results only.

Sources:
  * report/results/audit_impact_val.csv
  * report/results/shap_feature_importance_val.csv
  * report/results/v3_test_predictions.csv
  * report/results/v3_test_diagnostics.json
  * data/processed/{features_v3,split}.csv + data/raw/data.csv (profiles)
  * data/processed/split.csv (split counts)

No model is fitted and no test threshold is tuned here.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Patch
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    average_precision_score,
    auc,
    brier_score_loss,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation import expected_calibration_error  # noqa: E402
from src.features_v3 import FEATURE_V3_COLUMNS  # noqa: E402

RESULTS = ROOT / "report" / "results"
FIG_DIR = ROOT / "report" / "figures" / "v3"
FIG_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#1B365D"
BLUE = "#257DE0"
LIGHT = "#84B9F3"
ORANGE = "#F47230"
GRAY = "#5F6B7A"
GREEN = "#0AAC23"
TEAL = "#0F766E"
PURPLE = "#7C3AED"
RED = "#DC2626"

plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "font.size": 9.5,
        "axes.titlesize": 10,
        "axes.labelsize": 9.5,
        "legend.fontsize": 8,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
    }
)


def save(fig: plt.Figure, name: str) -> None:
    out = FIG_DIR / name
    fig.savefig(out.with_suffix(".pdf"))
    fig.savefig(out.with_suffix(".png"), dpi=200)
    plt.close(fig)
    print(f"saved {out.with_suffix('.pdf')} and .png")


# ---------------------------------------------------------------------------
# Figure 3.1: four real daily profiles from the non-test pool
# ---------------------------------------------------------------------------
def make_profiles() -> None:
    feats = pd.read_csv(ROOT / "data" / "processed" / "features_v3.csv", index_col="CONS_NO")
    split_df = pd.read_csv(ROOT / "data" / "processed" / "split.csv", index_col="CONS_NO")
    labels = pd.read_csv(ROOT / "data" / "raw" / "data.csv", usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
    split_df = split_df.reindex(feats.index)
    labels = labels.reindex(feats.index).astype(int)

    pool = feats[
        split_df["split"].ne("test").to_numpy()
        & (feats["raw_missing_ratio"] < 0.10).to_numpy()
        & feats["lvl_mean"].between(5.0, 30.0).to_numpy()
    ].copy()
    pool["FLAG"] = labels.loc[pool.index]

    def first(mask: pd.Series, fallback: pd.Series) -> str:
        ids = pool.index[mask]
        if len(ids):
            return str(ids[0])
        ids = pool.index[fallback]
        if len(ids):
            return str(ids[0])
        return str(pool.index[0])

    steady = first(
        (pool["FLAG"].eq(0)) & (pool["drop_longest_low_run"] <= 3) & (pool["lvl_cv"] < 0.35),
        (pool["FLAG"].eq(0)) & (pool["lvl_cv"] < 0.50),
    )
    vacation = first(
        (pool["FLAG"].eq(0))
        & pool["drop_longest_low_run"].between(10, 25)
        & pool["drop_recovery_index"].between(0.85, 1.20),
        (pool["FLAG"].eq(0)) & (pool["drop_recovery_index"].between(0.75, 1.25)),
    )
    bypass = first(
        (pool["FLAG"].eq(1)) & (pool["drop_longest_low_run"] >= 120) & (pool["drop_recovery_index"] < 0.35),
        (pool["FLAG"].eq(1)) & (pool["drop_recovery_index"] < 0.50),
    )
    erratic = first(
        (pool["FLAG"].eq(1)) & pool["drop_longest_low_run"].between(40, 150) & (pool["lvl_cv"] > 0.75),
        (pool["FLAG"].eq(1)) & (pool["lvl_cv"] > 0.50),
    )
    cases = [
        (steady, "(a) Honest: steady household"),
        (vacation, "(b) Honest: vacation dip, then recovery"),
        (bypass, "(c) Thief: sustained bypass"),
        (erratic, "(d) Thief: erratic / toggling"),
    ]
    print("profile ids:", cases)

    head = pd.read_csv(ROOT / "data" / "raw" / "data.csv", nrows=0)
    date_cols = [c for c in head.columns if c not in ("CONS_NO", "FLAG")]
    dates = pd.to_datetime(date_cols, format="%Y/%m/%d")
    order = np.argsort(dates.values)
    date_cols = [date_cols[i] for i in order]
    dates = dates[order]

    raw = pd.read_csv(
        ROOT / "data" / "raw" / "data.csv",
        usecols=["CONS_NO"] + date_cols,
        index_col="CONS_NO",
        dtype={c: "float32" for c in date_cols},
    )
    raw = raw.loc[[cid for cid, _ in cases]]

    fig, axes = plt.subplots(2, 2, figsize=(7.6, 4.9), sharex=True)
    for ax, (cid, title) in zip(axes.flat, cases):
        series = raw.loc[cid].astype(float)
        series.index = dates
        series = series.where(series >= 0)
        series = series.interpolate(limit_direction="both").fillna(series.median())
        trend = series.rolling(21, min_periods=1, center=True).mean()
        row = feats.loc[cid]

        ax.plot(series.index, series.values, color=LIGHT, lw=0.75, alpha=0.75, label="Daily kWh")
        ax.plot(trend.index, trend.values, color=NAVY, lw=1.9, label="21-day trend")
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_ylabel("Daily kWh")
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.set_ylim(0, max(1.0, float(series.quantile(0.995)) * 1.12))
        ax.text(
            0.98,
            0.93,
            f"mean {row['lvl_mean']:.1f} kWh/d\n"
            f"longest low run {row['drop_longest_low_run']:.0f} d\n"
            f"recovery index {row['drop_recovery_index']:.2f}",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=8.0,
            bbox={"facecolor": "white", "edgecolor": "#CBD5E1", "boxstyle": "round,pad=0.3", "alpha": 0.92},
        )
        if ax is axes.flat[0]:
            ax.legend(loc="upper left", frameon=True, fontsize=7.6)

    fig.supxlabel("Reading date (2014-01 to 2016-10)", fontsize=8.8)
    fig.suptitle("Four real SGCC daily profiles from the non-test pool", fontsize=10, fontweight="bold", y=1.01)
    fig.tight_layout()
    save(fig, "profiles")


# ---------------------------------------------------------------------------
# Figure 5.1: split architecture with actual counts
# ---------------------------------------------------------------------------
def make_split() -> None:
    split_df = pd.read_csv(ROOT / "data" / "processed" / "split.csv", index_col="CONS_NO")
    labels = pd.read_csv(ROOT / "data" / "raw" / "data.csv", usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
    split_df = split_df.reindex(labels.index)
    active = split_df["active"].astype(bool)
    counts = {
        "raw": len(split_df),
        "inactive": int((~active).sum()),
        "active": int(active.sum()),
        "train": int((active & split_df["split"].isin(["labelled", "unlabelled"])).sum()),
        "labelled": int((active & split_df["split"].eq("labelled")).sum()),
        "unlabelled": int((active & split_df["split"].eq("unlabelled")).sum()),
        "val": int((active & split_df["split"].eq("val")).sum()),
        "test": int((active & split_df["split"].eq("test")).sum()),
    }
    thieves = {
        "labelled": int(labels[active & split_df["split"].eq("labelled")].sum()),
        "val": int(labels[active & split_df["split"].eq("val")].sum()),
        "test": int(labels[active & split_df["split"].eq("test")].sum()),
    }
    print("split counts:", counts, "thieves:", thieves)

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    def box(x, y, w, h, title, body, color, title_size=8.8, body_size=7.8):
        patch = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
            linewidth=1.1, edgecolor=color, facecolor=color + "12",
        )
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="top", fontsize=title_size, fontweight="bold", color=color)
        ax.text(x + w / 2, y + h - 0.52, body, ha="center", va="top", fontsize=body_size, color="#1E293B", linespacing=1.35)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops={"arrowstyle": "-|>", "color": GRAY, "lw": 1.2})

    box(3.9, 4.55, 4.2, 0.9, f"{counts['raw']:,} raw customers", "SGCC daily smart-meter benchmark", NAVY)
    box(2.0, 3.25, 3.4, 0.95, f"{counts['active']:,} active", f"{counts['active']/counts['raw']*100:.1f}% of raw", BLUE)
    box(6.8, 3.25, 3.3, 0.95, f"{counts['inactive']:,} inactive", "all-zero / unscorable", GRAY)
    box(1.0, 1.75, 3.2, 0.95, f"{counts['train']:,} train pool", "labelled + unlabelled", TEAL)
    box(4.5, 1.75, 3.2, 0.95, f"{counts['val']:,} validation", f"{thieves['val']} thieves", ORANGE)
    box(8.0, 1.75, 3.2, 0.95, f"{counts['test']:,} test", f"{thieves['test']} thieves · sealed", RED)
    box(0.45, 0.25, 3.15, 1.0, f"{counts['labelled']:,} labelled", f"{thieves['labelled']} thieves", NAVY)
    box(3.85, 0.25, 3.35, 1.0, f"{counts['unlabelled']:,} unlabelled", "SSL representation pool", PURPLE)

    arrow(6.0, 4.52, 3.8, 4.22)
    arrow(4.4, 3.20, 2.6, 2.72)
    arrow(8.0, 3.20, 10.0, 2.72)
    arrow(2.6, 1.72, 2.05, 1.27)
    arrow(3.2, 1.72, 5.35, 1.27)
    arrow(10.0, 4.2, 10.0, 2.72, ) if False else None

    ax.set_title("Leakage-free semi-supervised split (seed 42)", fontsize=10, fontweight="bold", pad=6)
    save(fig, "split")


# ---------------------------------------------------------------------------
# Figure 5.2: validation audit budget efficiency
# ---------------------------------------------------------------------------
def make_audit() -> None:
    df = pd.read_csv(RESULTS / "audit_impact_val.csv")
    order = [
        ("Random inspection", "Random", GRAY),
        ("Isolation Forest, tuned (13D, 0 labels)", "Isolation forest (13D)", LIGHT),
        ("Label Spreading (63D Graph SSL)", "Label spreading (63D)", PURPLE),
        ("Self-Training (63D SSL)", "Self-training (63D)", TEAL),
        ("v3_stacking_63feat (SSL Winner)", "v3 stack (63D)", BLUE),
    ]
    budgets = [50, 100, 500]
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    x = np.arange(len(budgets))
    width = 0.155
    for j, (key, label, color) in enumerate(order):
        sub = df[df["model"].eq(key)].set_index("budget").loc[budgets]
        vals = sub["hit_rate_pct"].to_numpy()
        found = sub["thieves_found"].to_numpy()
        bars = ax.bar(x + (j - 2) * width, vals, width=width, color=color, label=label)
        for bar, v, f in zip(bars, vals, found):
            if label == "Random":
                ax.text(bar.get_x() + bar.get_width() / 2, v + 1.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.0, rotation=90)
            else:
                ax.text(bar.get_x() + bar.get_width() / 2, v + 1.2, f"{v:.1f}% ({f:g})", ha="center", va="bottom", fontsize=6.6, rotation=90)
    ax.axhline(9.0, color=ORANGE, ls="--", lw=1.2, label="Random baseline (9.0%)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"Top {b} visits\n({b/3995*100:.1f}% of val fleet)" for b in budgets])
    ax.set_ylabel("Validation audit hit rate (%)")
    ax.set_ylim(0, 98)
    ax.set_title("Field audit budget efficiency on validation (3,995 meters, 361 thieves)", fontsize=9.4, fontweight="bold", pad=6)
    ax.legend(ncol=3, loc="upper center", frameon=False, fontsize=6.8)
    save(fig, "audit")


# ---------------------------------------------------------------------------
# Figure 6.1: top-15 SHAP importance
# ---------------------------------------------------------------------------
def make_shap() -> None:
    df = pd.read_csv(RESULTS / "shap_feature_importance_val.csv")
    top = df.sort_values("mean_abs_shap", ascending=False).head(15).iloc[::-1]
    colors = []
    for feat in top["feature"]:
        if feat.startswith("unsup_"):
            colors.append(ORANGE)
        elif feat.startswith("v3_"):
            colors.append(GREEN)
        else:
            colors.append(NAVY)

    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    bars = ax.barh(top["feature"], top["mean_abs_shap"], color=colors, height=0.68)
    for bar, value in zip(bars, top["mean_abs_shap"]):
        ax.text(value + 0.008, bar.get_y() + bar.get_height() / 2, f"{value:.3f}", va="center", fontsize=7.4)
    ax.set_xlim(0, float(top["mean_abs_shap"].max()) * 1.17)
    ax.set_xlabel("Mean |TreeSHAP value| (model output units)")
    ax.set_title("Top 15 of 63 features by global SHAP importance (validation)", fontsize=10.2, fontweight="bold")
    handles = [
        Patch(facecolor=NAVY, label="Behavioral / telemetry"),
        Patch(facecolor=GREEN, label="v3 episode / tail"),
        Patch(facecolor=ORANGE, label="Unlabelled peer geometry"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, fontsize=7.8)
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    save(fig, "shap")


# ---------------------------------------------------------------------------
# Figure 6.3: test diagnostics (PR, ROC, calibration, confusion)
# ---------------------------------------------------------------------------
def make_test_diagnostics() -> None:
    df = pd.read_csv(RESULTS / "v3_test_predictions.csv")
    diag = json.loads((RESULTS / "v3_test_diagnostics.json").read_text(encoding="utf-8"))
    y = df["y"].to_numpy(dtype=int)
    p = df["proba"].to_numpy(dtype=float)

    precision, recall, _ = precision_recall_curve(y, p)
    ap = float(average_precision_score(y, p))
    pr_auc = float(auc(recall, precision))
    fpr, tpr, _ = roc_curve(y, p)
    roc_auc = float(roc_auc_score(y, p))
    frac_pos, mean_pred = calibration_curve(y, p, n_bins=10, strategy="quantile")
    brier = float(brier_score_loss(y, p))
    ece = float(expected_calibration_error(y, p))
    high = float(diag["high_threshold"])
    cm = confusion_matrix(y, (p >= high).astype(int), labels=[0, 1])

    fig, axes = plt.subplots(2, 2, figsize=(7.4, 7.4))

    ax = axes[0, 0]
    ax.plot(recall, precision, color=BLUE, lw=1.8, label=f"v3 stack (AP={ap:.4f}, PR-AUC={pr_auc:.4f})")
    ax.axhline(y.mean(), color=ORANGE, ls="--", lw=1.1, label=f"Prevalence ({y.mean():.4f})")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("(a) Precision-recall curve")
    ax.legend(loc="upper right", fontsize=7.6)
    ax.grid(alpha=0.25)

    ax = axes[0, 1]
    ax.plot(fpr, tpr, color=NAVY, lw=1.8, label=f"v3 stack (ROC-AUC={roc_auc:.4f})")
    ax.plot([0, 1], [0, 1], color=GRAY, ls=":", lw=1.0, label="Chance")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("False-positive rate")
    ax.set_ylabel("True-positive rate")
    ax.set_title("(b) ROC curve")
    ax.legend(loc="lower right", fontsize=7.6)
    ax.grid(alpha=0.25)

    ax = axes[1, 0]
    ax.plot([0, 1], [0, 1], color=GRAY, ls="--", lw=1.0, label="Perfect calibration")
    ax.plot(mean_pred, frac_pos, marker="o", color=GREEN, lw=1.7, ms=4.5, label="v3 stack (quantile bins)")
    ax.set_xlim(0, 0.38)
    ax.set_ylim(0, 0.38)
    ax.set_xlabel("Mean predicted theft probability")
    ax.set_ylabel("Observed theft fraction")
    ax.set_title(f"(c) Calibration (Brier={brier:.4f}, ECE={ece:.4f})")
    ax.legend(loc="lower right", fontsize=7.4)
    ax.text(0.03, 0.95, "Axes zoomed to the occupied score range", transform=ax.transAxes,
            fontsize=7.2, color=GRAY, style="italic", va="top")
    ax.grid(alpha=0.25)

    ax = axes[1, 1]
    im = ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max())
    for i in range(2):
        for j in range(2):
            count = int(cm[i, j])
            row_total = int(cm[i].sum())
            pct = 100.0 * count / row_total if row_total else 0.0
            ax.text(j, i, f"{count:,}\n({pct:.1f}%)", ha="center", va="center",
                    color="white" if count > cm.max() * 0.55 else "#1E293B", fontsize=8.8, fontweight="bold")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Pred. honest", "Pred. theft"])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["True honest", "True theft"])
    ax.set_title(f"(d) High-tier confusion, row % (cutoff {high:.4f})")
    ax.grid(False)
    ax.text(0.5, -0.22, f"Precision={diag['confusion_high']['precision']:.3f} · Recall={diag['confusion_high']['recall']:.3f} · FPR={diag['confusion_high']['false_positive_rate']:.4f}",
            transform=ax.transAxes, ha="center", fontsize=7.4, color=GRAY)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)

    fig.suptitle("Final v3 model on the sealed test split (n=7,914; 713 thieves)", fontsize=10, fontweight="bold", y=1.005)
    fig.tight_layout()
    save(fig, "test_diagnostics")


# ---------------------------------------------------------------------------
# Figure 6.4: test conformal coverage and prediction-set composition
# ---------------------------------------------------------------------------
def make_conformal() -> None:
    diag = json.loads((RESULTS / "v3_test_diagnostics.json").read_text(encoding="utf-8"))
    cov = diag["conformal_test"]
    labels = ["Honest", "Theft", "Overall"]
    values = [cov["honest_coverage"] * 100, cov["theft_coverage"] * 100, cov["overall_coverage"] * 100]
    target = cov["target_coverage"] * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.0, 1.05]})
    bars = ax1.bar(labels, values, color=[BLUE, ORANGE, NAVY], width=0.55)
    ax1.axhline(target, color=GRAY, ls="--", lw=1.1, label=f"Target {target:.0f}%")
    for bar, value in zip(bars, values):
        ax1.text(bar.get_x() + bar.get_width() / 2, value + 0.35, f"{value:.2f}%", ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax1.set_ylim(86, 94)
    ax1.set_ylabel("Empirical coverage (%)")
    ax1.set_title("(a) Mondrian coverage by class", fontsize=9.0, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=7.0)
    ax1.grid(axis="y")

    comp_labels = ["Certain\nhonest", "Certain\ntheft", "Uncertain"]
    comp_values = [cov["certain_honest_pct"], cov["certain_theft_pct"], cov["uncertain_pct"]]
    bars = ax2.bar(comp_labels, comp_values, color=[LIGHT, ORANGE, GRAY], width=0.55)
    for bar, value in zip(bars, comp_values):
        ax2.text(bar.get_x() + bar.get_width() / 2, value + 0.8, f"{value:.2f}%", ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax2.set_ylim(0, 66)
    ax2.set_ylabel("Share of test meters (%)")
    ax2.set_title("(b) Prediction-set composition", fontsize=9.0, fontweight="bold")
    ax2.grid(axis="y")

    fig.suptitle(f"Conformal behaviour on test (alpha={cov['alpha']:.2f}; n={diag['n_test']:,})", fontsize=9.6, fontweight="bold", y=1.02)
    fig.tight_layout()
    save(fig, "conformal")


if __name__ == "__main__":
    make_profiles()
    make_split()
    make_audit()
    make_shap()
    make_test_diagnostics()
    make_conformal()
