from __future__ import annotations

import pathlib
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, PathPatch
from matplotlib.path import Path

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "presentation" / "assets_pptx"
OUT_DIR.mkdir(parents=True, exist_ok=True)

P = {
    "dark": "#081426",
    "dark_hub": "#10253F",
    "navy": "#0F2942",
    "navy_mid": "#335C81",
    "amber": "#D97706",
    "amber_l": "#F59E0B",
    "teal": "#0D9488",
    "teal_l": "#14B8A6",
    "sky_l": "#38BDF8",
    "crimson": "#DC2626",
    "slate": "#64748B",
    "slate_l": "#94A3B8",
    "slate_xl": "#CBD5E1",
    "stone": "#D5CEC2",
    "text": "#1E293B",
    "text_w": "#F8FAFC",
    "ivory": "#F6F2EB",
}

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "axes.linewidth": 0.9,
})


def save_trans(fig, name: str, pad: float = 0.08):
    path = OUT_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=pad, transparent=True)
    plt.close(fig)
    print(f"Saved {path.name} ({path.stat().st_size:,} bytes)")


# 1. Slide 6: 3-column visual illustration of HOW the 3 approaches work
def build_diag_3_approaches():
    fig, ax = plt.subplots(figsize=(12.2, 3.35))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 3.35)
    ax.axis("off")

    # Subtle vertical hairlines separating 3 open zones (ZERO boxes!)
    ax.plot([3.85, 3.85], [0.16, 3.20], color=P["stone"], lw=1.2)
    ax.plot([7.65, 7.65], [0.16, 3.20], color=P["stone"], lw=1.2)

    # --- Zone 1: Self-Training Loop (center x=1.92) ---
    cx1, cy1 = 1.92, 1.66
    r_loop = 0.76
    ax.text(cx1, 3.12, "APPROACH 1 · SELF-TRAINING", ha="center", va="center", fontsize=9.6, fontweight="bold", color=P["teal"], family="Consolas")
    ax.text(cx1, 2.86, "Random Forest (v1) / LightGBM (63D)", ha="center", va="center", fontsize=7.6, fontweight="bold", color=P["slate"])

    ax.add_patch(Circle((cx1, cy1), r_loop, fill=False, edgecolor=P["teal"], lw=2.0, ls="--", alpha=0.55))
    loop_angles = [(60, 30), (-30, -60), (-120, -150), (150, 120)]
    for a1, a2 in loop_angles:
        rad1, rad2 = np.deg2rad(a1), np.deg2rad(a2)
        p0 = (cx1 + r_loop * np.cos(rad1), cy1 + r_loop * np.sin(rad1))
        p1 = (cx1 + r_loop * np.cos(rad2), cy1 + r_loop * np.sin(rad2))
        ax.add_patch(FancyArrowPatch(
            p0, p1, connectionstyle="arc3,rad=-0.20",
            arrowstyle="-|>,head_length=5.5,head_width=3.8",
            color=P["teal"], lw=1.9, mutation_scale=1.0, zorder=3
        ))
    loop_nodes = [
        (cx1, cy1 + r_loop, P["amber"], "10%\nLabelled", "white", 7.2),
        (cx1 + r_loop, cy1, P["teal"], "Train RF\n/ LGBM", "white", 7.0),
        (cx1, cy1 - r_loop, P["navy"], "Predict\n90%", "white", 7.2),
        (cx1 - r_loop, cy1, P["teal"], "Add Safe\nHonest", "white", 6.8),
    ]
    for nx, ny, col, lbl, tc, fs in loop_nodes:
        ax.add_patch(Circle((nx, ny), 0.33, facecolor=col, edgecolor=P["ivory"], lw=1.9, zorder=4))
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc, zorder=5)
    ax.text(cx1, cy1, "Repeat\nrounds", ha="center", va="center", fontsize=7.9, fontweight="bold", color=P["teal"])

    # Zone 1 bottom performance pill
    ax.add_patch(FancyBboxPatch((cx1 - 1.60, 0.14), 3.20, 0.28, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor="#E6F4F1", edgecolor=P["teal"], lw=1.1, zorder=3))
    ax.text(cx1, 0.28, "48% Test Top-100 · 0.249 Val PR", ha="center", va="center", fontsize=7.3, fontweight="bold", color=P["teal"], family="Consolas", zorder=4)

    # --- Zone 2: Graph Label Spreading (center x=5.75) ---
    cx2 = 5.75
    ax.text(cx2, 3.12, "APPROACH 2 · GRAPH SPREADING", ha="center", va="center", fontsize=9.6, fontweight="bold", color=P["navy"], family="Consolas")
    ax.text(cx2, 2.86, "LabelSpreading (k-NN Similarity Graph)", ha="center", va="center", fontsize=7.6, fontweight="bold", color=P["slate"])

    gnodes = [
        (4.70, 2.34, P["amber"], "T", "white", 0.22),       # Thief seed
        (6.75, 2.28, P["teal"], "H", "white", 0.22),        # Honest seed
        (5.03, 1.42, "#CBD5E1", "?", P["navy"], 0.20),      # Unlabelled
        (5.83, 1.98, "#CBD5E1", "?", P["navy"], 0.21),      # Unlabelled
        (6.43, 1.36, "#CBD5E1", "?", P["navy"], 0.20),      # Unlabelled
        (5.61, 0.94, "#CBD5E1", "?", P["navy"], 0.19),      # Unlabelled
        (4.26, 0.98, P["teal"], "H", "white", 0.20),        # Honest seed
        (6.97, 0.98, "#CBD5E1", "?", P["navy"], 0.19),      # Unlabelled
    ]
    edges = [
        (0, 2, P["amber"]), (0, 3, P["amber"]),
        (1, 3, P["teal"]), (1, 4, P["teal"]),
        (6, 2, P["teal"]), (6, 5, P["teal"]),
        (2, 5, P["slate_l"]), (3, 4, P["slate_l"]), (4, 7, P["slate_l"]), (5, 4, P["slate_l"]),
    ]
    for i, j, ecol in edges:
        x0, y0 = gnodes[i][0], gnodes[i][1]
        x1, y1 = gnodes[j][0], gnodes[j][1]
        if i in (0, 1, 6):
            ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), shrinkA=16, shrinkB=15,
                                         arrowstyle="-|>,head_length=5,head_width=3.4", color=ecol, lw=1.7, alpha=0.85, zorder=2))
        else:
            ax.plot([x0, x1], [y0, y1], color=ecol, lw=1.4, alpha=0.55, zorder=1)
    for nx, ny, col, lbl, tc, nr in gnodes:
        ax.add_patch(Circle((nx, ny), nr, facecolor=col, edgecolor=P["ivory"], lw=1.7, zorder=4))
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=9.2, fontweight="bold", color=tc, zorder=5)
    ax.text(cx2, 0.56, "T = Thief seed · H = Honest seed · ? = Unlabelled", ha="center", va="center", fontsize=7.2, color=P["slate"])

    # Zone 2 bottom performance pill
    ax.add_patch(FancyBboxPatch((cx2 - 1.56, 0.14), 3.12, 0.28, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor="#E8EEF5", edgecolor=P["navy"], lw=1.1, zorder=3))
    ax.text(cx2, 0.28, "43% Val Top-100 · 0.234 Val PR", ha="center", va="center", fontsize=7.3, fontweight="bold", color=P["navy"], family="Consolas", zorder=4)

    # --- Zone 3: Unsupervised + Stacking (x=7.65..12.20, center x=9.93) ---
    cx3 = 9.93
    ax.text(cx3, 3.12, "APPROACH 3 · STACKING WINNER", ha="center", va="center", fontsize=9.6, fontweight="bold", color=P["amber"], family="Consolas")
    ax.text(cx3, 2.86, "Unsup. Peers + 5 Base Models → LogReg Meta", ha="center", va="center", fontsize=7.5, fontweight="bold", color=P["amber"])

    def bez(p0, p1, col, lw=1.5):
        mx = (p0[0] + p1[0]) / 2.0
        verts = [p0, (mx, p0[1]), (mx, p1[1]), p1]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
        ax.add_patch(PathPatch(Path(verts, codes), fill=False, edgecolor=col, lw=lw, alpha=0.80, zorder=2))

    # Left mini inputs (x=7.80..8.78)
    ax.add_patch(FancyBboxPatch((7.80, 1.82), 0.98, 0.60, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=P["navy"], edgecolor="none", zorder=3))
    ax.text(8.29, 2.12, "54 Behav.\nFeatures", ha="center", va="center", fontsize=7.4, fontweight="bold", color="white", zorder=4)

    ax.add_patch(FancyBboxPatch((7.80, 0.84), 0.98, 0.68, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=P["amber"], edgecolor="none", zorder=3))
    ax.text(8.29, 1.18, "9 Peer\nIF · PCA\nKM · 30-NN", ha="center", va="center", fontsize=6.6, fontweight="bold", color="white", zorder=4)

    # Middle 5 named base-model pills (x=9.16..10.70)
    base_models_s6 = [
        (2.46, "LightGBM",          P["teal"]),
        (2.06, "CatBoost",          P["navy"]),
        (1.66, "XGBoost",           P["navy_mid"]),
        (1.26, "HistGradientBoost", P["teal"]),
        (0.86, "Logistic Reg.",     P["amber"]),
    ]
    for my, name, mc in base_models_s6:
        bez((8.80, 2.12), (9.14, my), P["navy"], lw=1.05)
        bez((8.80, 1.18), (9.14, my), P["amber"], lw=1.05)
        ax.add_patch(FancyBboxPatch((9.16, my - 0.15), 1.54, 0.30, boxstyle="round,pad=0.01,rounding_size=0.12",
                                    facecolor=mc, edgecolor=P["ivory"], lw=1.1, zorder=4))
        ax.text(9.93, my, name, ha="center", va="center", fontsize=7.4, fontweight="bold", color="white", zorder=5)
        bez((10.72, my), (11.14, 1.66), mc, lw=1.35)

    # Final Meta-Model hub
    ax.add_patch(Circle((11.58, 1.66), 0.42, facecolor=P["teal"], edgecolor=P["ivory"], lw=2.2, zorder=4))
    ax.text(11.58, 1.66, "LogReg\nMeta\n(5-CV)", ha="center", va="center", fontsize=7.5, fontweight="bold", color="white", zorder=5)

    # Zone 3 bottom performance pill
    ax.add_patch(FancyBboxPatch((cx3 - 2.09, 0.14), 4.18, 0.28, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor="#FEF3C7", edgecolor=P["amber"], lw=1.3, zorder=3))
    ax.text(cx3, 0.28, "69% Test Top-100 · 0.326 Test PR · +165.8% ROI", ha="center", va="center", fontsize=7.1, fontweight="bold", color=P["navy"], family="Consolas", zorder=4)

    save_trans(fig, "diag_3_approaches.png", pad=0.05)


# 2. Slide 7 (DARK): Crystal-clear Stacking Ensemble diagram with exact 5 base models
def build_diag_stacking_simple():
    fig, ax = plt.subplots(figsize=(12.2, 3.85))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 12.55)
    ax.set_ylim(0, 3.85)
    ax.axis("off")

    def bez(p0, p1, col, lw=2.1, alpha=0.80):
        mx = (p0[0] + p1[0]) / 2.0
        verts = [p0, (mx, p0[1]), (mx, p1[1]), p1]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
        ax.add_patch(PathPatch(Path(verts, codes), fill=False, edgecolor=col, lw=lw, alpha=alpha, capstyle="round", zorder=2))

    # Stage headers
    for hx, txt, col in [
        (1.25, "STEP 1 · INPUTS", P["sky_l"]),
        (3.70, "STEP 2 · UNIFIED", P["teal_l"]),
        (6.45, "STEP 3 · 5 BASE MODELS", P["sky_l"]),
        (9.35, "STEP 4 · META-MODEL", P["amber_l"]),
        (11.48, "OUTPUT", P["teal_l"]),
    ]:
        ax.text(hx, 3.58, txt, ha="center", va="center", fontsize=8.8, fontweight="bold", color=col, family="Consolas")

    # Step 1: Two glowing input hubs
    in_specs = [
        (2.58, P["sky_l"], "54D", "Behavioral", "Drops · Swings · Gaps"),
        (1.28, P["amber_l"], "9D", "Unlabelled Peers", "IForest · PCA · KMeans · kNN"),
    ]
    for cy, col, code, title, sub in in_specs:
        bez((1.62, cy), (3.24, 1.93 + (0.12 if cy > 2 else -0.12)), col, lw=2.4)
        ax.add_patch(Circle((1.25, cy), 0.42, facecolor=col, edgecolor="none", alpha=0.14, zorder=3))
        ax.add_patch(Circle((1.25, cy), 0.34, facecolor=P["dark_hub"], edgecolor=col, lw=2.3, zorder=4))
        ax.text(1.25, cy, code, ha="center", va="center", fontsize=10.2, fontweight="bold", color=P["text_w"], family="Consolas", zorder=5)
        ax.text(1.25, cy - 0.50, title, ha="center", va="top", fontsize=9.8, fontweight="bold", color=P["text_w"])
        ax.text(1.25, cy - 0.72, sub, ha="center", va="top", fontsize=7.8, color=P["slate_xl"])

    # Step 2: 63 Features hub
    ax.add_patch(Circle((3.70, 1.93), 0.56, facecolor=P["teal_l"], edgecolor="none", alpha=0.14, zorder=3))
    ax.add_patch(Circle((3.70, 1.93), 0.46, facecolor=P["dark_hub"], edgecolor=P["teal_l"], lw=2.6, zorder=4))
    ax.text(3.70, 2.00, "63", ha="center", va="center", fontsize=16, fontweight="bold", color=P["text_w"], family="Consolas", zorder=5)
    ax.text(3.70, 1.74, "features", ha="center", va="center", fontsize=7.8, color=P["teal_l"], zorder=5)
    ax.text(3.70, 1.24, "Same input for\nevery model", ha="center", va="top", fontsize=8.0, color=P["slate_xl"])

    # Step 3: Exact 5 Base Models from src/train_v3.py
    base_models = [
        (3.04, "LightGBM", "Fast leaf-wise trees", P["teal_l"], "p₁"),
        (2.49, "CatBoost", "Symmetric balanced trees", P["sky_l"], "p₂"),
        (1.93, "XGBoost", "Regularized boosted trees", P["teal_l"], "p₃"),
        (1.37, "HistGradientBoosting", "Fast histogram trees", P["sky_l"], "p₄"),
        (0.81, "Logistic Regression", "Smooth linear baseline", P["amber_l"], "p₅"),
    ]
    for my, name, desc, col, prob_lbl in base_models:
        bez((4.18, 1.93), (5.05, my), col, lw=1.7, alpha=0.72)
        ax.add_patch(FancyBboxPatch((5.08, my - 0.21), 2.74, 0.42, boxstyle="round,pad=0.02,rounding_size=0.18",
                                    facecolor=P["dark_hub"], edgecolor=col, lw=1.7, zorder=4))
        ax.text(5.26, my + 0.05, name, ha="left", va="center", fontsize=9.8, fontweight="bold", color=P["text_w"], zorder=5)
        ax.text(5.26, my - 0.11, desc, ha="left", va="center", fontsize=7.0, color=P["slate_xl"], zorder=5)
        ax.text(7.66, my, prob_lbl, ha="right", va="center", fontsize=9.5, fontweight="bold", color=col, family="Consolas", zorder=5)
        bez((7.86, my), (8.82, 1.93), col, lw=1.7, alpha=0.72)

    # Step 4: Meta-Model hub
    ax.add_patch(Circle((9.35, 1.93), 0.62, facecolor=P["amber_l"], edgecolor="none", alpha=0.16, zorder=3))
    ax.add_patch(Circle((9.35, 1.93), 0.52, facecolor=P["dark_hub"], edgecolor=P["amber_l"], lw=2.6, zorder=4))
    ax.text(9.35, 2.04, "LogReg", ha="center", va="center", fontsize=11.0, fontweight="bold", color=P["text_w"], family="Consolas", zorder=5)
    ax.text(9.35, 1.80, "Meta-Model", ha="center", va="center", fontsize=8.0, color=P["amber_l"], fontweight="bold", zorder=5)
    ax.text(9.35, 1.18, "Trained with 5-fold CV\nLearns best vote weights", ha="center", va="top", fontsize=7.9, color=P["slate_xl"])

    # Connector Meta -> Output
    bez((9.90, 1.93), (10.54, 1.93), P["teal_l"], lw=2.6, alpha=0.95)

    # Step 5: Clean Risk Score Output pills (stacked vertically, generous width)
    for oy, col, txt in [
        (2.44, "#EF4444", "HIGH RISK ≥ 0.32"),
        (1.93, P["amber_l"], "WATCHLIST 0.13–0.32"),
        (1.42, P["teal_l"], "LOW RISK < 0.13"),
    ]:
        ax.add_patch(FancyBboxPatch((10.56, oy - 0.18), 1.84, 0.36, boxstyle="round,pad=0.02,rounding_size=0.16",
                                    facecolor=P["dark_hub"], edgecolor=col, lw=1.7, zorder=4))
        ax.text(11.48, oy, txt, ha="center", va="center", fontsize=6.9, fontweight="bold", color=col, family="Consolas", zorder=5)

    ax.text(11.48, 1.02, "Calibrated theft\nrisk probability", ha="center", va="top", fontsize=7.9, color=P["slate_xl"])
    save_trans(fig, "diag_stacking_simple.png", pad=0.05)


# 3. Slide 8: Simple 2-panel comparison of the 3 approaches + ROI (exact verified CSV numbers)
def build_chart_3way_simple():
    v1_val = pd.read_csv(ROOT / "report" / "results" / "model_comparison_val.csv")
    v1_tst = pd.read_csv(ROOT / "report" / "results" / "final_test_results.csv")
    v3_tst = pd.read_csv(ROOT / "report" / "results" / "v3_final_test_results.csv")

    ls_t100 = float(v1_val[v1_val["model"] == "Label Spreading, extended k"]["top100_hits"].iloc[0]) * 100
    st_t100 = float(v1_tst[v1_tst["split"] == "test"]["top100_hits"].iloc[0]) * 100
    v3_t100 = float(v3_tst[v3_tst["split"] == "test"]["top100_hits"].iloc[0]) * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 3.50))
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(wspace=0.28)

    # Left: Thieves caught per 100 visits
    labels1 = ["Random\nVisits", "Approach 2\nLabelSpreading\n(val)", "Approach 1\nSelf-Training RF\n(test)", "Approach 3\n5-Model Stacking\n(test)"]
    vals1 = [9.0, ls_t100, st_t100, v3_t100]
    cols1 = [P["slate_l"], P["navy_mid"], P["navy"], P["teal"]]
    x1 = np.arange(4)

    ax1.set_facecolor("none")
    ax1.bar(x1, vals1, width=0.58, color=cols1)
    ax1.axhline(26.0, color=P["amber"], ls="--", lw=1.6)
    ax1.text(0.0, 28.0, "Breakeven\n26%", ha="center", va="bottom", fontsize=8.3, color=P["amber"], fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.14", fc="#FFFBEB", ec=P["amber"], lw=0.8))
    for xi, v in zip(x1, vals1):
        sub = " (7.66×)" if xi == 3 else ""
        ax1.text(xi, v + 2.0, f"{v:.0f}%{sub}", ha="center", va="bottom", fontsize=10.6 if xi == 3 else 10.2,
                 fontweight="bold", color=P["teal"] if xi == 3 else P["navy"])
    ax1.set_xticks(x1)
    ax1.set_xticklabels(labels1, fontsize=8.2, fontweight="bold", color=P["navy"])
    ax1.set_ylim(0, 86)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_color(P["stone"]); ax1.spines["bottom"].set_color(P["stone"])
    ax1.grid(axis="y", color=P["stone"], lw=0.8, alpha=0.45); ax1.set_axisbelow(True)
    ax1.set_ylabel("Thieves caught per 100 visits", fontsize=10.2, color="#334155")
    ax1.set_title("Thieves Caught in First 100 Inspections", loc="left", fontsize=12.4, fontweight="bold", color=P["navy"], pad=10)

    # Right: 100-Visit Profit / Loss (k DZD) — exact unit economics (9,630 DZD/thief, 2,500 DZD/visit)
    labels2 = ["Random\nVisits", "Approach 2\nLabelSpreading\n(val)", "Approach 1\nSelf-Training RF\n(test)", "Approach 3\n5-Model Stacking\n(test)"]
    pnl = [
        (9.01 * 9630 - 250000) / 1000.0,
        (ls_t100 * 9630 - 250000) / 1000.0,
        (st_t100 * 9630 - 250000) / 1000.0,
        (v3_t100 * 9630 - 250000) / 1000.0,
    ]
    rois = ["-65.3%", f"+{(ls_t100 * 9630 - 250000) / 2500.0:.1f}%", "+84.9%", "+165.8%"]
    cols2 = [P["crimson"], P["navy_mid"], P["navy"], P["teal"]]
    x2 = np.arange(4)

    ax2.set_facecolor("none")
    ax2.bar(x2, pnl, width=0.56, color=cols2)
    ax2.axhline(0, color=P["navy"], lw=1.1)
    for xi, v, rl in zip(x2, pnl, rois):
        if v >= 0:
            ax2.text(xi, v + 18, f"+{v:.0f}k DZD\n({rl} ROI)", ha="center", va="bottom", fontsize=8.8,
                     fontweight="bold", color=P["teal"] if xi == 3 else P["navy"])
        else:
            ax2.text(xi, v - 18, f"{v:.0f}k DZD\n({rl} ROI)", ha="center", va="top", fontsize=8.8,
                     fontweight="bold", color=P["crimson"])
    ax2.set_xticks(x2)
    ax2.set_xticklabels(labels2, fontsize=8.2, fontweight="bold", color=P["navy"])
    ax2.set_ylim(-290, 540)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color(P["stone"]); ax2.spines["bottom"].set_color(P["stone"])
    ax2.grid(axis="y", color=P["stone"], lw=0.8, alpha=0.45); ax2.set_axisbelow(True)
    ax2.set_ylabel("Net profit / loss (thousand DZD)", fontsize=10.2, color="#334155")
    ax2.set_title("100-Visit Financial Impact (k DZD)", loc="left", fontsize=12.4, fontweight="bold", color=P["navy"], pad=10)

    save_trans(fig, "chart_3way_simple.png")


if __name__ == "__main__":
    build_diag_3_approaches()
    build_diag_stacking_simple()
    build_chart_3way_simple()
    print("All 3 simple assets generated.")
