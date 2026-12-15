from __future__ import annotations

import pathlib
import sys
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing import clean  # noqa: E402

OUT_DIR = ROOT / "presentation" / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PALETTE = {
    "navy": "#0F2942",
    "navy_mid": "#335C81",
    "amber": "#D97706",
    "amber_soft": "#FEF3C7",
    "teal": "#0D9488",
    "teal_soft": "#CCFBF1",
    "crimson": "#DC2626",
    "crimson_soft": "#FEE2E2",
    "slate": "#64748B",
    "slate_light": "#94A3B8",
    "text": "#1E293B",
    "grid": "#CBD5E1",
    "bg": "#FFFFFF",
}

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Liberation Sans", "Arial"],
    "axes.edgecolor": PALETTE["grid"],
    "axes.linewidth": 0.9,
    "figure.facecolor": PALETTE["bg"],
    "axes.facecolor": PALETTE["bg"],
    "savefig.facecolor": PALETTE["bg"],
})


def apply_slide_style(ax, title=None, xlabel=None, ylabel=None, grid_axis="y"):
    ax.set_facecolor(PALETTE["bg"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(PALETTE["grid"])
    ax.spines["bottom"].set_color(PALETTE["grid"])
    if grid_axis:
        ax.grid(axis=grid_axis, color=PALETTE["grid"], linestyle="-", linewidth=0.8, alpha=0.35)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=10.5, colors="#334155")
    if title:
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=PALETTE["navy"], pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=11.5, color="#334155", labelpad=6)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=11.5, color="#334155", labelpad=6)


def save_chart(fig, name: str):
    out_path = OUT_DIR / name
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.16, facecolor=PALETTE["bg"])
    plt.close(fig)
    print(f"Saved {out_path.name} ({out_path.stat().st_size:,} bytes)")


def longest_low_run_bounds(series: np.ndarray) -> tuple[int, int, int]:
    p75 = float(np.percentile(series, 75))
    low = series < (0.25 * p75)
    best_len = 0
    best_start = 0
    cur_len = 0
    cur_start = 0
    for idx, flag in enumerate(low):
        if flag:
            if cur_len == 0:
                cur_start = idx
            cur_len += 1
            if cur_len > best_len:
                best_len = cur_len
                best_start = cur_start
        else:
            cur_len = 0
    return best_start, best_start + best_len - 1, best_len


def load_target_meters(prefixes: list[str]) -> tuple[pd.DataFrame, dict[str, str]]:
    raw = pd.read_csv(ROOT / "data" / "raw" / "data.csv")
    selected = []
    mapping = {}
    for pref in prefixes:
        matches = raw[raw["CONS_NO"].str.startswith(pref)]
        if matches.empty:
            raise ValueError(f"Meter prefix not found: {pref}")
        row = matches.iloc[0:1]
        selected.append(row)
        mapping[pref] = row["CONS_NO"].iloc[0]
    return pd.concat(selected, ignore_index=True), mapping


def build_chart1_vacation_vs_bypass(raw_sub: pd.DataFrame, mapping: dict[str, str]):
    cleaned = clean(raw_sub)
    dates = cleaned.columns

    fig, axes = plt.subplots(2, 1, figsize=(9.2, 5.2), sharex=True)
    fig.subplots_adjust(hspace=0.38)

    configs = [
        (
            axes[0],
            mapping["DFE7C9E480"],
            PALETTE["teal"],
            "Honest — Vacation Dip  (DFE7C9E480…)",
            "20-day vacation dip\nrecovers to 1.00× baseline",
            (0.03, 0.80),
        ),
        (
            axes[1],
            mapping["1AB6DF6673"],
            PALETTE["crimson"],
            "Confirmed Thief — Sustained Bypass Collapse  (1AB6DF6673…)",
            "156-day flat collapse\nrecovery = 0.00× (never rebounds)",
            (0.03, 0.80),
        ),
    ]

    for ax, cid, color, title, note, _ in configs:
        vals = cleaned.loc[cid].to_numpy(dtype=float)
        roll = pd.Series(vals, index=dates).rolling(21, min_periods=5, center=True).mean()
        s_idx, e_idx, run_len = longest_low_run_bounds(vals)

        ax.plot(dates, vals, color=color, alpha=0.22, linewidth=0.9, label="Daily kWh")
        ax.plot(dates, roll, color=color, linewidth=2.4, label="21-day trend")
        if run_len > 0:
            ax.axvspan(dates[s_idx], dates[e_idx], color=PALETTE["amber"], alpha=0.20, zorder=0)
            mid_dt = dates[min(s_idx + run_len // 2, len(dates) - 1)]
            ymax = float(np.nanmax(vals))
            if cid.startswith("DFE7"):
                ax.annotate(
                    f"Low run: {run_len}d\nRecovers to 1.00×",
                    xy=(mid_dt, max(float(roll.iloc[s_idx + run_len // 2]), 2.0)),
                    xytext=(dates[int(len(dates) * 0.42)], 19.5),
                    fontsize=9.5,
                    fontweight="bold",
                    color=PALETTE["navy"],
                    bbox=dict(boxstyle="round,pad=0.35", fc="#FFFBEB", ec=PALETTE["amber"], lw=1.2),
                    arrowprops=dict(arrowstyle="->", color=PALETTE["amber"], lw=1.5),
                )
            else:
                ax.annotate(
                    f"Bypass run: {run_len}d\nRecovery: 0.00×",
                    xy=(mid_dt, 1.8),
                    xytext=(dates[int(len(dates) * 0.40)], 16.5),
                    fontsize=9.5,
                    fontweight="bold",
                    color=PALETTE["crimson"],
                    bbox=dict(boxstyle="round,pad=0.35", fc="#FEF2F2", ec=PALETTE["crimson"], lw=1.2),
                    arrowprops=dict(arrowstyle="->", color=PALETTE["crimson"], lw=1.5),
                )

        apply_slide_style(ax, title=title, ylabel="kWh / day")
        ax.set_ylim(bottom=-1.0, top=max(float(np.nanmax(vals)) * 1.12, 26))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))

    axes[0].legend(loc="lower right", bbox_to_anchor=(1.0, 1.02), frameon=False, fontsize=9.1, ncol=2)
    axes[1].set_xlabel("SGCC Daily Telemetry (Jan 2014 – Oct 2016)", fontsize=11, color="#334155", labelpad=6)
    save_chart(fig, "chart1_vacation_vs_bypass.png")


def build_chart2_before_after_clean(raw_sub: pd.DataFrame, mapping: dict[str, str]):
    cleaned = clean(raw_sub)
    date_cols = [c for c in raw_sub.columns if c not in ("CONS_NO", "FLAG")]
    parsed_dates = pd.to_datetime(date_cols, format="%Y/%m/%d")
    order = np.argsort(parsed_dates)
    sorted_dates = parsed_dates[order]

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 4.4), sharex="col")
    fig.subplots_adjust(hspace=0.45, wspace=0.18)

    cases = [
        (0, mapping["0387DD8A"], "Internal Gap + Late Start  (0387DD8A… · Thief)", "Before — Raw Missingness", "After — clean(): Median Pad + Linear Gap Fill"),
        (1, mapping["C096AE4A"], "Extreme Glitch Spike  (C096AE4A… · Honest)", "Before — 800,003 kWh Sensor Spike", "After — clean(): Top-1% Trimmed (mean + 3σ) Cap"),
    ]

    for row_idx, cid, label, left_title, right_title in cases:
        raw_row = raw_sub[raw_sub["CONS_NO"] == cid].iloc[0]
        raw_vals = raw_row[date_cols].to_numpy(dtype=float)[order]
        clean_vals = cleaned.loc[cid].to_numpy(dtype=float)
        c_dates = cleaned.columns

        ax_l = axes[row_idx, 0]
        ax_r = axes[row_idx, 1]

        if row_idx == 0:
            ax_l.plot(sorted_dates, raw_vals, color="#475569", linewidth=1.0)
            ax_l.axvspan(pd.Timestamp("2015-01-25"), pd.Timestamp("2015-12-28"), color="#E2E8F0", alpha=0.55, zorder=0)
            ax_l.text(pd.Timestamp("2015-07-10"), 26, "Interior gap\n(missing)", ha="center", va="center", fontsize=8.8, color="#475569", fontweight="bold")
            ax_r.plot(c_dates, clean_vals, color=PALETTE["teal"], linewidth=1.1)
            ax_r.text(pd.Timestamp("2015-07-10"), 26, "Linearly\ninterpolated", ha="center", va="center", fontsize=8.8, color=PALETTE["teal"], fontweight="bold")
        else:
            max_idx = int(np.nanargmax(raw_vals))
            max_val = float(raw_vals[max_idx])
            ax_l.plot(sorted_dates, raw_vals, color=PALETTE["crimson"], linewidth=1.1)
            ax_l.annotate(
                f"Peak: {max_val:,.0f} kWh",
                xy=(sorted_dates[max_idx], max_val),
                xytext=(pd.Timestamp("2015-08-01"), max_val * 0.72),
                fontsize=9.2,
                fontweight="bold",
                color=PALETTE["crimson"],
                arrowprops=dict(arrowstyle="->", color=PALETTE["crimson"], lw=1.3),
            )
            ax_r.plot(c_dates, clean_vals, color=PALETTE["teal"], linewidth=1.0)
            clean_max = float(np.nanmax(clean_vals))
            ax_r.axhline(clean_max, color=PALETTE["amber"], linestyle="--", linewidth=1.1, alpha=0.85)
            ax_r.text(
                pd.Timestamp("2014-01-20"),
                clean_max * 0.87,
                f"Cap ≈ {clean_max:.1f} kWh",
                fontsize=8.6,
                color=PALETTE["amber"],
                fontweight="bold",
                va="top",
                bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec="none", alpha=0.88),
            )

        apply_slide_style(ax_l, title=left_title, ylabel="kWh / day")
        apply_slide_style(ax_r, title=right_title, ylabel="")
        ax_l.xaxis.set_major_locator(mdates.MonthLocator(interval=9))
        ax_l.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax_r.xaxis.set_major_locator(mdates.MonthLocator(interval=9))
        ax_r.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax_l.tick_params(axis="both", labelsize=9.2)
        ax_r.tick_params(axis="both", labelsize=9.2)
        ax_l.set_title(left_title, loc="left", fontsize=11, fontweight="bold", color=PALETTE["navy"], pad=6)
        ax_r.set_title(right_title, loc="left", fontsize=11, fontweight="bold", color=PALETTE["teal"], pad=6)

    save_chart(fig, "chart2_before_after_clean.png")


def build_chart3_three_approaches():
    df = pd.read_csv(ROOT / "report" / "results" / "model_comparison_val.csv")

    rows = [
        ("Self-Training · Honest-Only (τ=0.85)", "Self-Training, honest only", "threshold=0.85", PALETTE["teal"], "44.8% T100"),
        ("Self-Training · Naive (τ=0.85)", "Self-Training", "threshold=0.85", "#EF4444", "67–89% false thieves"),
        ("Self-Training · Naive (τ=0.70)", "Self-Training", "threshold=0.7", "#FCA5A5", "34.8% T100"),
        ("Label Spreading · PT, k=100, α=0.5", "Label Spreading, extended k", "PowerTransformer, k=100, alpha=0.5", PALETTE["navy"], "43.0% T100"),
        ("Label Spreading · StdScaler, k=30", "Label Spreading, StandardScaler", "StandardScaler, k=30, alpha=0.5", "#94A3B8", "31.0% T100"),
        ("Isolation Forest · Tuned (0 labels)", "Isolation Forest, tuned", "n_estimators=200, max_samples=auto, max_features=1.0", PALETTE["amber"], "64% Top-50 cold-start"),
        ("Local Outlier Factor · Tuned (0 labels)", "Local Outlier Factor, tuned", "StandardScaler, n_neighbors=100, novelty=True", "#CBD5E1", "25.0% T100"),
    ]

    labels, vals, colors, notes = [], [], [], []
    for lbl, m, s, col, note in rows:
        match = df[(df["model"] == m) & (df["settings"] == s)]
        if match.empty:
            raise ValueError(f"Row missing in model_comparison_val.csv: {m} | {s}")
        labels.append(lbl)
        vals.append(float(match["pr_auc"].iloc[0]))
        colors.append(col)
        notes.append(note)

    y = np.arange(len(labels))[::-1]
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    bars = ax.barh(y, vals, color=colors, height=0.62, edgecolor="none")

    # Subtle group dividers between the 3 tracks
    ax.axhline(3.5, color="#E2E8F0", linestyle="-", linewidth=1.2)
    ax.axhline(1.5, color="#E2E8F0", linestyle="-", linewidth=1.2)

    # Random baseline line (val base rate = 0.0904)
    ax.axvline(0.0904, color=PALETTE["slate"], linestyle="--", linewidth=1.2, alpha=0.8)
    ax.text(0.0904, 6.52, "Random (0.090)", fontsize=8.8, color=PALETTE["slate"], va="bottom", ha="center", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec="#E2E8F0", lw=0.8))

    for yi, v, note in zip(y, vals, notes):
        ax.text(v + 0.005, yi, f"{v:.3f}  ·  {note}", va="center", ha="left", fontsize=9.8, fontweight="bold", color=PALETTE["text"])

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=10.3, fontweight="bold", color=PALETTE["navy"])
    ax.set_xlim(0, 0.41)
    ax.set_ylim(-0.6, 6.95)
    apply_slide_style(ax, title="13D Validation PR-AUC — Three SSL & Unsupervised Tracks (n = 3,995)", xlabel="Validation PR-AUC (Random baseline = 0.090)", grid_axis="x")
    ax.spines["left"].set_color(PALETTE["grid"])
    save_chart(fig, "chart3_three_approaches.png")


def build_chart4_shap_63d():
    df = pd.read_csv(ROOT / "report" / "results" / "shap_feature_importance_val.csv")
    top8 = df.iloc[:8].copy()
    extra = df[df["feature"].isin(["unsup_knn30_dist", "unsup_iforest_score"])].copy()
    plot_df = pd.concat([top8, extra], ignore_index=True)

    labels = [f"#{int(r['rank'])}  {r['feature']}" for _, r in plot_df.iterrows()]
    vals = plot_df["mean_abs_shap"].to_numpy(dtype=float)
    is_unsup = plot_df["feature"].str.startswith("unsup_").to_numpy()
    colors = [PALETTE["amber"] if u else PALETTE["navy"] for u in is_unsup]

    y_positions = np.array([10.0, 9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 1.5, 0.5])
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    ax.barh(y_positions, vals, color=colors, height=0.66)
    ax.axhline(2.25, color="#CBD5E1", linestyle="--", linewidth=1.1)
    ax.text(0.61, 2.38, "Additional top unlabelled-pool signals", fontsize=8.8, color=PALETTE["slate"], ha="right", style="italic")

    for yp, v, u in zip(y_positions, vals, is_unsup):
        ax.text(v + 0.012, yp, f"{v:.3f}", va="center", ha="left", fontsize=9.8, fontweight="bold", color=PALETTE["amber"] if u else PALETTE["navy"])

    ax.set_yticks(y_positions)
    ax.set_yticklabels(labels, fontsize=10.2, fontweight="bold", color=PALETTE["text"])
    ax.set_xlim(0, 0.72)
    ax.set_ylim(-0.2, 10.8)

    legend_handles = [
        Patch(facecolor=PALETTE["navy"], label="Behavioral features (54D)"),
        Patch(facecolor=PALETTE["amber"], label="Unlabelled-pool unsup_* (24,988 meters)"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="#F8FAFC", edgecolor="#E2E8F0", fontsize=9.4)

    apply_slide_style(ax, title="63D TreeSHAP Importance — Unlabelled Geometry Ranks Top-17", xlabel="Mean |SHAP value| (Validation, n = 3,995)", grid_axis="x")
    save_chart(fig, "chart4_shap_63d.png")


def build_chart5_test_progression_roi():
    v1 = pd.read_csv(ROOT / "report" / "results" / "final_test_results.csv")
    v2 = pd.read_csv(ROOT / "report" / "results" / "v2_final_test_results.csv")
    v3 = pd.read_csv(ROOT / "report" / "results" / "v3_final_test_results.csv")

    t1 = float(v1[v1["split"] == "test"]["top100_hits"].iloc[0]) * 100
    t2 = float(v2[v2["split"] == "test"]["top100_hits"].iloc[0]) * 100
    t3 = float(v3[v3["split"] == "test"]["top100_hits"].iloc[0]) * 100
    p1 = float(v1[v1["split"] == "test"]["pr_auc"].iloc[0])
    p2 = float(v2[v2["split"] == "test"]["pr_auc"].iloc[0])
    p3 = float(v3[v3["split"] == "test"]["pr_auc"].iloc[0])

    # Unit economics: 9,630 DZD/thief recovered, 2,500 DZD/visit (100 visits = 250,000 DZD cost)
    def net_k_dzd(hits_pct: float) -> float:
        return (hits_pct * 9630 - 250000) / 1000.0

    stages = ["Random\nBaseline", "v1 SSL\n13D", "v2 SSL\n45D", "v3 Live\n63D"]
    hits = [9.01, t1, t2, t3]
    pr_labels = ["PR 0.090", f"PR {p1:.3f}", f"PR {p2:.3f}", f"PR {p3:.3f}"]
    pnl = [net_k_dzd(h) for h in hits]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.6))
    fig.subplots_adjust(wspace=0.28)
    x = np.arange(len(stages))

    # Left: Top-100 Precision
    c_left = [PALETTE["slate_light"], "#64748B", PALETTE["navy_mid"], PALETTE["teal"]]
    ax1.bar(x, hits, width=0.66, color=c_left)
    ax1.axhline(26.0, color=PALETTE["amber"], linestyle="--", linewidth=1.5, zorder=2)
    ax1.text(
        0.0,
        28.0,
        "Breakeven\n26.0%",
        ha="center",
        va="bottom",
        fontsize=8.3,
        color=PALETTE["amber"],
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.16", fc="#FFFBEB", ec=PALETTE["amber"], lw=0.8),
    )
    for xi, h, pl in zip(x, hits, pr_labels):
        pr_num = pl.replace("PR ", "")
        ax1.text(xi, h + 2.0, f"{h:.0f}%", ha="center", va="bottom", fontsize=12, fontweight="bold", color=PALETTE["navy"])
        if h >= 35:
            ax1.text(xi, h * 0.56, f"PR-AUC\n{pr_num}", ha="center", va="center", fontsize=8.4, color="#FFFFFF", fontweight="bold")
        else:
            ax1.text(xi, h + 8.5, f"PR {pr_num}", ha="center", va="bottom", fontsize=8.0, color=PALETTE["slate"], fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(stages, fontsize=10, fontweight="bold", color=PALETTE["navy"])
    ax1.set_ylim(0, 86)
    ax1.set_xlim(-0.55, 3.55)
    apply_slide_style(ax1, title="Sealed Test Top-100 Precision (%)", ylabel="Thieves caught per 100 visits")

    # Right: Net P&L (k DZD)
    c_right = [PALETTE["crimson"], PALETTE["navy_mid"], PALETTE["navy"], PALETTE["teal"]]
    ax2.bar(x, pnl, width=0.58, color=c_right)
    ax2.axhline(0, color=PALETTE["navy"], linewidth=1.1)
    roi_labels = ["-65.3%", "+84.9%", "+115.7%", "+165.8%"]
    for xi, val, rl in zip(x, pnl, roi_labels):
        if val >= 0:
            ax2.text(xi, val + 18, f"+{val:.0f}k\n({rl})", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=PALETTE["teal"] if xi == 3 else PALETTE["navy"])
        else:
            ax2.text(xi, val - 18, f"{val:.0f}k\n({rl})", ha="center", va="top", fontsize=9.8, fontweight="bold", color=PALETTE["crimson"])
    ax2.set_xticks(x)
    ax2.set_xticklabels(stages, fontsize=10, fontweight="bold", color=PALETTE["navy"])
    ax2.set_ylim(-275, 520)
    apply_slide_style(ax2, title="100-Visit Net P&L (k DZD · ROI)", ylabel="Net profit / loss (thousand DZD)")

    save_chart(fig, "chart5_test_progression_roi.png")


def build_chart6_early_detection():
    df = pd.read_csv(ROOT / "report" / "results" / "v3_early_detection_horizons.csv")
    horizons = sorted(df["horizon_days"].unique())
    labels_x = ["6 mo\n(180d)", "12 mo\n(365d)", "24 mo\n(730d)", "34 mo\n(1,034d)"]
    x = np.arange(len(horizons))

    series_spec = [
        ("SSL CatBoost (63D)", PALETTE["teal"], "o", 2.6),
        ("SSL LightGBM (63D)", PALETTE["navy"], "s", 2.4),
        ("Unsup. Isolation Forest (0-label)", PALETTE["slate_light"], "^", 2.0),
    ]

    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    for model_name, color, marker, lw in series_spec:
        sub = df[df["model"] == model_name].sort_values("horizon_days")
        ys = sub["val_top100_hits"].to_numpy(dtype=float) * 100
        ax.plot(x, ys, color=color, marker=marker, markersize=7.5, linewidth=lw, label=model_name)
        if "CatBoost" in model_name:
            ax.annotate("44% at 6 mo\n(profitable!)", xy=(0, ys[0]), xytext=(0.15, ys[0] - 13.0),
                        fontsize=8.8, fontweight="bold", color=PALETTE["teal"],
                        arrowprops=dict(arrowstyle="->", color=PALETTE["teal"], lw=1.2))
            ax.text(3.04, ys[-1] + 2.0, f"{ys[-1]:.0f}%", fontsize=10, fontweight="bold", color=color, ha="center")
        elif "LightGBM" in model_name:
            ax.text(1.0, ys[1] + 3.0, f"{ys[1]:.0f}%", fontsize=9.2, fontweight="bold", color=color, ha="center")
            ax.text(2.0, ys[2] + 3.0, f"{ys[2]:.0f}%", fontsize=9.2, fontweight="bold", color=color, ha="center")
        else:
            ax.text(3.0, ys[-1] - 4.8, f"{ys[-1]:.0f}%", fontsize=9.0, fontweight="bold", color=PALETTE["slate"], ha="center")

    ax.axhline(26.0, color=PALETTE["amber"], linestyle="--", linewidth=1.4)
    ax.text(3.38, 27.2, "26% breakeven", ha="right", fontsize=8.8, fontweight="bold", color=PALETTE["amber"])

    ax.set_xticks(x)
    ax.set_xticklabels(labels_x, fontsize=9.8, fontweight="bold", color=PALETTE["navy"])
    ax.set_ylim(5, 72)
    ax.set_xlim(-0.25, 3.45)
    ax.legend(loc="upper left", frameon=True, facecolor="#F8FAFC", edgecolor="#E2E8F0", fontsize=8.7)
    apply_slide_style(ax, title="Early Detection (Val Top-100 %)", ylabel="Top-100 hit rate (%)")
    save_chart(fig, "chart6_early_detection.png")


def main():
    print("Loading target SGCC meters...")
    raw_sub, mapping = load_target_meters(["DFE7C9E480", "1AB6DF6673", "0387DD8A", "C096AE4A"])
    print("Loaded:", mapping)
    build_chart1_vacation_vs_bypass(raw_sub, mapping)
    build_chart2_before_after_clean(raw_sub, mapping)
    build_chart3_three_approaches()
    build_chart4_shap_63d()
    build_chart5_test_progression_roi()
    build_chart6_early_detection()
    print("All 6 slide charts generated.")


if __name__ == "__main__":
    main()
