from __future__ import annotations

import pathlib
import sys
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Circle, Wedge, FancyBboxPatch, PathPatch, Patch
from matplotlib.path import Path

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing import clean  # noqa: E402

OUT_DIR = ROOT / "presentation" / "assets_pptx"
OUT_DIR.mkdir(parents=True, exist_ok=True)

P = {
    "dark": "#081426",
    "dark2": "#0C1E35",
    "dark_line": "#1E3A5F",
    "navy": "#0F2942",
    "navy_mid": "#335C81",
    "amber": "#D97706",
    "amber_l": "#F59E0B",
    "teal": "#0D9488",
    "teal_l": "#14B8A6",
    "sky_l": "#38BDF8",
    "crimson": "#DC2626",
    "coral": "#F87171",
    "slate": "#64748B",
    "slate_l": "#94A3B8",
    "slate_xl": "#CBD5E1",
    "text": "#1E293B",
    "text_w": "#F8FAFC",
    "grid": "#D5CEC2",
    "grid_d": "#244060",
}

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "axes.linewidth": 0.9,
})


def save_trans(fig, name: str, pad: float = 0.14):
    path = OUT_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=pad, transparent=True)
    plt.close(fig)
    print(f"Saved {path.name} ({path.stat().st_size:,} bytes)")


def style_light(ax, title=None, xlabel=None, ylabel=None, grid_axis="y"):
    ax.set_facecolor("none")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(P["grid"])
    ax.spines["bottom"].set_color(P["grid"])
    if grid_axis:
        ax.grid(axis=grid_axis, color=P["grid"], linewidth=0.8, alpha=0.45)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=10.2, colors="#334155")
    if title:
        ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=P["navy"], pad=9)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10.8, color="#334155", labelpad=6)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.8, color="#334155", labelpad=6)


def longest_low_run_bounds(series: np.ndarray) -> tuple[int, int, int]:
    p75 = float(np.percentile(series, 75))
    low = series < (0.25 * p75)
    best_len = best_start = cur_len = cur_start = 0
    for idx, flag in enumerate(low):
        if flag:
            if cur_len == 0:
                cur_start = idx
            cur_len += 1
            if cur_len > best_len:
                best_len, best_start = cur_len, cur_start
        else:
            cur_len = 0
    return best_start, best_start + best_len - 1, best_len


def load_target_meters(prefixes: list[str]) -> tuple[pd.DataFrame, dict[str, str]]:
    raw = pd.read_csv(ROOT / "data" / "raw" / "data.csv")
    selected, mapping = [], {}
    for pref in prefixes:
        matches = raw[raw["CONS_NO"].str.startswith(pref)]
        if matches.empty:
            raise ValueError(f"Meter prefix not found: {pref}")
        selected.append(matches.iloc[0:1])
        mapping[pref] = matches["CONS_NO"].iloc[0]
    return pd.concat(selected, ignore_index=True), mapping


# 1. Cover organic concentric radar/grid arcs + smooth telemetry wave
def build_cover_visual():
    fig, ax = plt.subplots(figsize=(6.2, 6.2))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.axis("off")

    # Layered translucent radar/grid rings
    for r, lw, col, a in [
        (1.06, 1.2, P["sky_l"], 0.14),
        (0.86, 1.6, P["teal_l"], 0.24),
        (0.64, 1.1, P["sky_l"], 0.18),
        (0.42, 1.0, P["amber_l"], 0.20),
    ]:
        ax.add_patch(Circle((0, 0), r, fill=False, edgecolor=col, linewidth=lw, alpha=a))

    # Subtle filled glow core
    for r, a in [(0.78, 0.08), (0.56, 0.09), (0.34, 0.12)]:
        ax.add_patch(Circle((0, 0), r, facecolor=P["teal_l"], edgecolor="none", alpha=a))

    # Subtle crosshairs
    ax.plot([-1.08, 1.08], [0, 0], color=P["sky_l"], alpha=0.09, lw=0.9)
    ax.plot([0, 0], [-1.08, 1.08], color=P["sky_l"], alpha=0.09, lw=0.9)

    # Smooth smart-meter telemetry wave dropping into amber bypass segment
    t = np.linspace(-0.98, 0.98, 420)
    base = 0.08 + 0.24 * np.sin(t * 7.2) + 0.11 * np.cos(t * 14.5) + 0.05 * np.sin(t * 23.0)
    drop_mask = (t > 0.06) & (t < 0.56)
    wave = np.where(drop_mask, -0.32 + 0.03 * np.sin(t * 36.0), base)
    # Smooth transition edges
    wave = pd.Series(wave).rolling(7, center=True, min_periods=1).mean().to_numpy()

    # Soft fill under normal wave and amber anomaly dip
    ax.plot(t[~(t > 0.03)], wave[~(t > 0.03)], color=P["teal_l"], lw=3.2, solid_capstyle="round")
    ax.fill_between(t[~(t > 0.03)], wave[~(t > 0.03)], -0.78, color=P["teal_l"], alpha=0.12)
    mask_right = t > 0.57
    ax.plot(t[mask_right], wave[mask_right], color=P["teal_l"], lw=3.2, solid_capstyle="round")
    ax.fill_between(t[mask_right], wave[mask_right], -0.78, color=P["teal_l"], alpha=0.12)

    mask_mid = (t >= 0.01) & (t <= 0.59)
    ax.plot(t[mask_mid], wave[mask_mid], color=P["amber_l"], lw=3.8, solid_capstyle="round")
    ax.fill_between(t[mask_mid], wave[mask_mid], -0.78, color=P["amber_l"], alpha=0.18)

    # Orbiting detection pulse dots
    for px, py, col, sz in [
        (-0.56, 0.65, P["teal_l"], 55),
        (0.72, 0.48, P["sky_l"], 40),
        (0.31, -0.31, P["amber_l"], 130),
        (0.31, -0.31, P["amber_l"], 420),
        (-0.78, -0.42, P["teal_l"], 35),
    ]:
        ax.scatter([px], [py], s=sz, color=col, alpha=0.22 if sz > 200 else 0.92, zorder=5, edgecolors="none")

    ax.text(0.31, -0.52, "ANOMALY DETECTED", ha="center", va="top", fontsize=9.8, fontweight="bold",
            color=P["amber_l"], family="Consolas")
    save_trans(fig, "cover_visual.png", pad=0.05)


# 2. Slide 2: Real SGCC Vacation vs Bypass (transparent)
def build_chart1_trans(raw_sub: pd.DataFrame, mapping: dict[str, str]):
    cleaned = clean(raw_sub)
    dates = cleaned.columns
    fig, axes = plt.subplots(2, 1, figsize=(8.0, 4.8), sharex=True)
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(hspace=0.40)

    specs = [
        (axes[0], mapping["DFE7C9E480"], P["teal"], "Honest — Vacation Dip  (DFE7C9E480…)", "20d dip → recovers 1.00×"),
        (axes[1], mapping["1AB6DF6673"], P["crimson"], "Confirmed Thief — Bypass Collapse  (1AB6DF6673…)", "157d collapse → recovery 0.00×"),
    ]
    for ax, cid, col, title, note in specs:
        vals = cleaned.loc[cid].to_numpy(dtype=float)
        roll = pd.Series(vals, index=dates).rolling(21, min_periods=5, center=True).mean()
        s_idx, e_idx, run_len = longest_low_run_bounds(vals)
        ax.plot(dates, vals, color=col, alpha=0.22, lw=0.85, label="Daily kWh")
        ax.plot(dates, roll, color=col, lw=2.3, label="21-day trend")
        if run_len > 0:
            ax.axvspan(dates[s_idx], dates[e_idx], color=P["amber_l"], alpha=0.20, zorder=0)
            mid_dt = dates[min(s_idx + run_len // 2, len(dates) - 1)]
            if cid.startswith("DFE7"):
                ax.annotate(
                    note, xy=(mid_dt, 1.4), xytext=(dates[int(len(dates) * 0.42)], 21),
                    fontsize=9.2, fontweight="bold", color=P["navy"],
                    bbox=dict(boxstyle="round,pad=0.3", fc="#FFFBEB", ec=P["amber"], lw=1.1),
                    arrowprops=dict(arrowstyle="->", color=P["amber"], lw=1.4),
                )
            else:
                ax.annotate(
                    note, xy=(mid_dt, 1.8), xytext=(dates[int(len(dates) * 0.36)], 17.5),
                    fontsize=9.2, fontweight="bold", color=P["crimson"],
                    bbox=dict(boxstyle="round,pad=0.3", fc="#FEF2F2", ec=P["crimson"], lw=1.1),
                    arrowprops=dict(arrowstyle="->", color=P["crimson"], lw=1.4),
                )
        style_light(ax, title=title, ylabel="kWh / day")
        ax.set_ylim(bottom=-1.0, top=max(float(np.nanmax(vals)) * 1.12, 26))
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    axes[0].legend(loc="lower right", bbox_to_anchor=(1.0, 1.03), frameon=False, fontsize=8.8, ncol=2)
    axes[1].set_xlabel("SGCC Daily Telemetry (Jan 2014 – Oct 2016)", fontsize=10.4, color="#475569", labelpad=5)
    save_trans(fig, "chart1_trans.png")


# 3. Slide 3: Twin Circular Rings comparing interior gaps (12.4% vs 7.4%)
def build_ring_gap_signal():
    fig, axes = plt.subplots(1, 2, figsize=(4.8, 2.55))
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(wspace=0.12)
    specs = [
        (axes[0], 12.4, P["crimson"], "Confirmed\nThieves", "12.4%"),
        (axes[1], 7.4, P["teal"], "Honest\nMeters", "7.4%"),
    ]
    for ax, pct, col, lbl, val_txt in specs:
        ax.set_facecolor("none")
        ax.pie(
            [pct, 100 - pct],
            startangle=90,
            counterclock=False,
            colors=[col, "#E5DFD3"],
            wedgeprops=dict(width=0.22, edgecolor="none"),
            radius=0.95,
        )
        ax.text(0, 0.08, val_txt, ha="center", va="center", fontsize=17, fontweight="bold", color=col, family="Consolas")
        ax.text(0, -0.22, "interior gaps", ha="center", va="center", fontsize=8.2, color=P["slate"])
        ax.set_title(lbl, fontsize=10.2, fontweight="bold", color=P["navy"], y=-0.13)
        ax.set_aspect("equal")
    save_trans(fig, "ring_gap_signal.png", pad=0.06)


# 4. Slide 4: Before / After clean() (transparent)
def build_chart2_trans(raw_sub: pd.DataFrame, mapping: dict[str, str]):
    cleaned = clean(raw_sub)
    date_cols = [c for c in raw_sub.columns if c not in ("CONS_NO", "FLAG")]
    parsed = pd.to_datetime(date_cols, format="%Y/%m/%d")
    order = np.argsort(parsed)
    s_dates = parsed[order]

    fig, axes = plt.subplots(2, 2, figsize=(11.8, 4.1), sharex="col")
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(hspace=0.46, wspace=0.16)

    cases = [
        (0, mapping["0387DD8A"], "Before — Raw Interior Gap & Late Start", "After — clean(): Median Pad + Linear Gap Fill"),
        (1, mapping["C096AE4A"], "Before — 800,003 kWh Sensor Glitch Spike", "After — clean(): Top-1% Trimmed (mean + 3σ) Cap"),
    ]
    for r, cid, lt, rt in cases:
        raw_vals = raw_sub[raw_sub["CONS_NO"] == cid].iloc[0][date_cols].to_numpy(dtype=float)[order]
        clean_vals = cleaned.loc[cid].to_numpy(dtype=float)
        ax_l, ax_r = axes[r, 0], axes[r, 1]
        if r == 0:
            ax_l.plot(s_dates, raw_vals, color="#475569", lw=1.0)
            ax_l.axvspan(pd.Timestamp("2015-01-25"), pd.Timestamp("2015-12-28"), color="#CBD5E1", alpha=0.42, zorder=0)
            ax_l.text(pd.Timestamp("2015-07-10"), 26, "Interior gap\n(missing)", ha="center", va="center", fontsize=8.8, color="#334155", fontweight="bold")
            ax_r.plot(cleaned.columns, clean_vals, color=P["teal"], lw=1.05)
            ax_r.text(pd.Timestamp("2015-07-10"), 26, "Linearly\ninterpolated", ha="center", va="center", fontsize=8.8, color=P["teal"], fontweight="bold")
        else:
            mi = int(np.nanargmax(raw_vals))
            mv = float(raw_vals[mi])
            ax_l.plot(s_dates, raw_vals, color=P["crimson"], lw=1.1)
            ax_l.annotate(f"Peak: {mv:,.0f} kWh", xy=(s_dates[mi], mv), xytext=(pd.Timestamp("2015-07-15"), mv * 0.68),
                          fontsize=9.2, fontweight="bold", color=P["crimson"],
                          arrowprops=dict(arrowstyle="->", color=P["crimson"], lw=1.3))
            ax_r.plot(cleaned.columns, clean_vals, color=P["teal"], lw=1.0)
            cm = float(np.nanmax(clean_vals))
            ax_r.axhline(cm, color=P["amber"], ls="--", lw=1.1)
            ax_r.text(pd.Timestamp("2014-01-20"), cm * 0.87, f"Cap ≈ {cm:.1f} kWh", fontsize=8.5, color=P["amber"],
                      fontweight="bold", va="top", bbox=dict(boxstyle="round,pad=0.14", fc="#F6F2EB", ec="none", alpha=0.9))
        style_light(ax_l, title=lt, ylabel="kWh / day")
        style_light(ax_r, title=rt, ylabel="")
        ax_r.set_title(rt, loc="left", fontsize=11.0, fontweight="bold", color=P["teal"], pad=6)
        ax_l.set_title(lt, loc="left", fontsize=11.0, fontweight="bold", color=P["navy"], pad=6)
        for ax in (ax_l, ax_r):
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=9))
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            ax.tick_params(labelsize=9.0)
    save_trans(fig, "chart2_trans.png")


# 5. Slide 6: 3 Approaches PR-AUC (transparent)
def build_chart3_trans():
    df = pd.read_csv(ROOT / "report" / "results" / "model_comparison_val.csv")
    rows = [
        ("Self-Training · Honest-Only (τ=0.85)", "Self-Training, honest only", "threshold=0.85", P["teal"], "44.8% T100"),
        ("Self-Training · Naive (τ=0.85)", "Self-Training", "threshold=0.85", "#EF4444", "67–89% wrong"),
        ("Self-Training · Naive (τ=0.70)", "Self-Training", "threshold=0.7", "#FCA5A5", "34.8% T100"),
        ("Label Spreading · PT, k=100, α=0.5", "Label Spreading, extended k", "PowerTransformer, k=100, alpha=0.5", P["navy"], "43.0% T100"),
        ("Label Spreading · StdScaler, k=30", "Label Spreading, StandardScaler", "StandardScaler, k=30, alpha=0.5", "#94A3B8", "31.0% T100"),
        ("Isolation Forest · Tuned (0 labels)", "Isolation Forest, tuned", "n_estimators=200, max_samples=auto, max_features=1.0", P["amber"], "64% Top-50"),
        ("LOF · Tuned (0 labels)", "Local Outlier Factor, tuned", "StandardScaler, n_neighbors=100, novelty=True", "#CBD5E1", "25.0% T100"),
    ]
    labels, vals, cols, notes = [], [], [], []
    for l, m, s, c, n in rows:
        hit = df[(df["model"] == m) & (df["settings"] == s)]
        labels.append(l); vals.append(float(hit["pr_auc"].iloc[0])); cols.append(c); notes.append(n)
    y = np.arange(len(labels))[::-1]
    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    fig.patch.set_alpha(0.0)
    ax.barh(y, vals, color=cols, height=0.60)
    ax.axhline(3.5, color="#CBD5E1", lw=1.0, alpha=0.7)
    ax.axhline(1.5, color="#CBD5E1", lw=1.0, alpha=0.7)
    ax.axvline(0.0904, color=P["slate"], ls="--", lw=1.2, alpha=0.8)
    ax.text(0.0904, 6.55, "Random 0.090", fontsize=8.4, color=P["slate"], ha="center", va="bottom", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.14", fc="#F6F2EB", ec="#D8D1C5", lw=0.7))
    for yi, v, n in zip(y, vals, notes):
        ax.text(v + 0.005, yi, f"{v:.3f}  ·  {n}", va="center", ha="left", fontsize=9.6, fontweight="bold", color=P["text"])
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.9, fontweight="bold", color=P["navy"])
    ax.set_xlim(0, 0.39)
    ax.set_ylim(-0.6, 7.0)
    style_light(ax, title="13D Validation PR-AUC (n = 3,995 active meters)", xlabel="PR-AUC  (higher is better)", grid_axis="x")
    save_trans(fig, "chart3_trans.png")


# 6. Slide 7 Top: Sleek curved Bezier converging flow with circular hubs (dark theme, ZERO boxes!)
def build_diag_v3_flow():
    fig, ax = plt.subplots(figsize=(12.2, 1.85))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 1.9)
    ax.axis("off")

    # Nodes (cx, cy, r, ring_col, code, title, sub)
    hubs = [
        (2.40, 1.34, 0.30, P["sky_l"], "54D", "Behavioral", "Gaps · Drops · Spec"),
        (2.40, 0.46, 0.30, P["amber_l"], "9D", "unsup_*", "24,988 Unlabelled"),
        (5.15, 0.90, 0.42, P["teal_l"], "63D", "Rep. SSL", "Unified Geometry"),
        (8.00, 0.90, 0.42, P["sky_l"], "5×", "OOF Stack", "Calibrated Models"),
        (10.85, 0.90, 0.42, P["amber_l"], "90%", "Conformal", "0.1314 / 0.3212"),
    ]

    # Smooth cubic Bezier connectors
    def bezier(p0, p1, col, lw=2.4, alpha=0.82):
        mx = (p0[0] + p1[0]) / 2.0
        verts = [p0, (mx, p0[1]), (mx, p1[1]), p1]
        codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
        ax.add_patch(PathPatch(Path(verts, codes), fill=False, edgecolor=col, lw=lw, alpha=alpha, capstyle="round"))
        # Small arrow head near p1
        ax.scatter([p1[0] - 0.04], [p1[1]], s=28, color=col, zorder=4)

    bezier((2.76, 1.34), (4.66, 0.98), P["sky_l"])
    bezier((2.76, 0.46), (4.66, 0.82), P["amber_l"])
    bezier((5.62, 0.90), (7.52, 0.90), P["teal_l"])
    bezier((8.47, 0.90), (10.37, 0.90), P["amber_l"])

    for cx, cy, r, col, code, title, sub in hubs:
        # Outer glow halo
        ax.add_patch(Circle((cx, cy), r + 0.09, facecolor=col, edgecolor="none", alpha=0.14))
        ax.add_patch(Circle((cx, cy), r, facecolor="#10253F", edgecolor=col, linewidth=2.4))
        ax.text(cx, cy, code, ha="center", va="center", fontsize=11 if r > 0.35 else 9.5, fontweight="bold", color=P["text_w"], family="Consolas")
        if r < 0.35:
            ax.text(cx - 0.44, cy + 0.09, title, ha="right", va="center", fontsize=10.5, fontweight="bold", color=P["text_w"])
            ax.text(cx - 0.44, cy - 0.13, sub, ha="right", va="center", fontsize=8.5, color=P["slate_xl"])
        else:
            ax.text(cx, cy - 0.62, title, ha="center", va="top", fontsize=10.8, fontweight="bold", color=P["text_w"])
            ax.text(cx, cy - 0.82, sub, ha="center", va="top", fontsize=8.5, color=P["slate_xl"])
    save_trans(fig, "diag_v3_flow.png", pad=0.05)


# 7. Slide 7 Bottom-Left: DARK-THEME TreeSHAP (transparent, ZERO white box!)
def build_chart4_dark_trans():
    df = pd.read_csv(ROOT / "report" / "results" / "shap_feature_importance_val.csv")
    top8 = df.iloc[:8].copy()
    extra = df[df["feature"].isin(["unsup_knn30_dist", "unsup_iforest_score"])].copy()
    plot_df = pd.concat([top8, extra], ignore_index=True)

    labels = [f"#{int(r['rank'])}  {r['feature']}" for _, r in plot_df.iterrows()]
    vals = plot_df["mean_abs_shap"].to_numpy(dtype=float)
    is_unsup = plot_df["feature"].str.startswith("unsup_").to_numpy()
    cols = [P["amber_l"] if u else P["sky_l"] for u in is_unsup]
    yp = np.array([10.0, 9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 1.5, 0.5])

    fig, ax = plt.subplots(figsize=(7.4, 4.35))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.barh(yp, vals, color=cols, height=0.64, edgecolor="none")
    ax.axhline(2.25, color=P["grid_d"], ls="--", lw=1.1)
    ax.text(0.65, 2.40, "Other top unlabelled signals", fontsize=8.3, color=P["slate_l"], ha="right", style="italic")
    for y, v, u in zip(yp, vals, is_unsup):
        ax.text(v + 0.012, y, f"{v:.3f}", va="center", ha="left", fontsize=9.5, fontweight="bold",
                color=P["amber_l"] if u else P["text_w"], family="Consolas")
    ax.set_yticks(yp)
    ax.set_yticklabels(labels, fontsize=9.8, fontweight="bold", color=P["text_w"], family="Consolas")
    ax.set_xlim(0, 0.72)
    ax.set_ylim(-0.2, 10.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(P["grid_d"])
    ax.spines["bottom"].set_color(P["grid_d"])
    ax.grid(axis="x", color=P["grid_d"], lw=0.7, alpha=0.55)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", labelsize=9.5, colors=P["slate_xl"])
    ax.set_xlabel("Mean |SHAP value|  (Validation, n = 3,995)", fontsize=10.2, color=P["slate_xl"], labelpad=6)
    ax.set_title("Exact 63D TreeSHAP — Unlabelled Pool Ranks Top-17", loc="left", fontsize=12.2, fontweight="bold", color=P["text_w"], pad=10)
    ax.legend(
        handles=[
            Patch(facecolor=P["sky_l"], label="Behavioral (54D)"),
            Patch(facecolor=P["amber_l"], label="Unlabelled unsup_* (24,988 meters)"),
        ],
        loc="lower right", frameon=True, facecolor="#10253F", edgecolor=P["grid_d"],
        labelcolor=P["text_w"], fontsize=8.8,
    )
    save_trans(fig, "chart4_dark_trans.png")


# 8. Slide 7 Bottom-Right: Dark-Theme Mondrian Conformal Donut
def build_ring_mondrian():
    fig, ax = plt.subplots(figsize=(4.4, 2.95))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    sizes = [31.09, 55.87, 13.04]
    cols = [P["teal_l"], "#3B6289", P["amber_l"]]
    wedges, _ = ax.pie(
        sizes,
        startangle=90,
        counterclock=False,
        colors=cols,
        wedgeprops=dict(width=0.30, edgecolor=P["dark"], linewidth=2.4),
        radius=0.92,
    )
    ax.text(0, 0.08, "90.06%", ha="center", va="center", fontsize=19, fontweight="bold", color=P["text_w"], family="Consolas")
    ax.text(0, -0.18, "coverage (α=0.10)", ha="center", va="center", fontsize=8.2, color=P["slate_xl"])
    legend_labels = [
        "Certain Honest · 31.1%",
        "Uncertain Band · 55.9%",
        "Certain Theft · 13.0%",
    ]
    ax.legend(
        wedges, legend_labels,
        loc="upper center", bbox_to_anchor=(0.5, 0.04),
        frameon=False, ncol=1, fontsize=9.0, labelcolor=P["text_w"],
    )
    ax.set_aspect("equal")
    save_trans(fig, "ring_mondrian.png", pad=0.05)


# 9. Slide 8 Top: Three sleek Radial Arc KPI Gauges (ZERO boxes!)
def build_rings_s8_kpis():
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 2.0))
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(wspace=0.28)
    specs = [
        (axes[0], 69.0, 100.0, P["teal"], "69.0%", "Test Top-100 Precision", "7.66× random · PR 0.3261"),
        (axes[1], 3.30, 41.7, P["navy"], "3.30%", "Vacation False Alarms", "VacFA@High · 14× lower"),
        (axes[2], 165.8, 200.0, P["amber"], "+165.8%", "100-Visit Net ROI", "+414k vs −163k random"),
    ]
    for ax, val, vmax, col, big, title, sub in specs:
        ax.set_facecolor("none")
        ax.set_xlim(-1.15, 3.65)
        ax.set_ylim(-1.08, 1.08)
        ax.set_aspect("equal")
        ax.axis("off")
        frac = min(max(val / vmax, 0.04), 1.0)
        # Background ring
        ax.add_patch(Wedge((0, 0), 0.90, 0, 360, width=0.17, facecolor="#E5DFD3", edgecolor="none"))
        # Foreground progress arc starting at 90° clockwise
        ax.add_patch(Wedge((0, 0), 0.90, 90 - 360 * frac, 90, width=0.17, facecolor=col, edgecolor="none"))
        ax.text(0, 0.02, big, ha="center", va="center", fontsize=14.5 if len(big) <= 6 else 12.2,
                fontweight="bold", color=col, family="Consolas")
        ax.text(1.18, 0.24, title, ha="left", va="center", fontsize=12.6, fontweight="bold", color=P["navy"])
        ax.text(1.18, -0.18, sub, ha="left", va="center", fontsize=9.8, color=P["slate"])
    save_trans(fig, "rings_s8_kpis.png", pad=0.04)


# 10. Slide 8 Bottom-Left: Sealed Test Progression & DZD P&L (transparent)
def build_chart5_trans():
    v1 = pd.read_csv(ROOT / "report" / "results" / "final_test_results.csv")
    v2 = pd.read_csv(ROOT / "report" / "results" / "v2_final_test_results.csv")
    v3 = pd.read_csv(ROOT / "report" / "results" / "v3_final_test_results.csv")

    t1 = float(v1[v1["split"] == "test"]["top100_hits"].iloc[0]) * 100
    t2 = float(v2[v2["split"] == "test"]["top100_hits"].iloc[0]) * 100
    t3 = float(v3[v3["split"] == "test"]["top100_hits"].iloc[0]) * 100
    p1 = float(v1[v1["split"] == "test"]["pr_auc"].iloc[0])
    p2 = float(v2[v2["split"] == "test"]["pr_auc"].iloc[0])
    p3 = float(v3[v3["split"] == "test"]["pr_auc"].iloc[0])

    stages = ["Random", "v1 SSL\n13D", "v2 SSL\n45D", "v3 Live\n63D"]
    hits = [9.01, t1, t2, t3]
    prs = ["0.090", f"{p1:.3f}", f"{p2:.3f}", f"{p3:.3f}"]
    pnl = [(h * 9630 - 250000) / 1000.0 for h in hits]
    rois = ["-65.3%", "+84.9%", "+115.7%", "+165.8%"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.8, 3.85))
    fig.patch.set_alpha(0.0)
    fig.subplots_adjust(wspace=0.30)
    x = np.arange(4)

    ax1.bar(x, hits, width=0.64, color=[P["slate_l"], "#64748B", P["navy_mid"], P["teal"]])
    ax1.axhline(26.0, color=P["amber"], ls="--", lw=1.4)
    ax1.text(0.0, 28.2, "Breakeven\n26%", ha="center", va="bottom", fontsize=7.9, color=P["amber"], fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.14", fc="#FFFBEB", ec=P["amber"], lw=0.7))
    for xi, h, pr in zip(x, hits, prs):
        ax1.text(xi, h + 1.8, f"{h:.0f}%", ha="center", va="bottom", fontsize=11, fontweight="bold", color=P["navy"])
        if h >= 35:
            ax1.text(xi, h * 0.56, f"PR\n{pr}", ha="center", va="center", fontsize=8.2, color="#FFFFFF", fontweight="bold")
    ax1.set_xticks(x); ax1.set_xticklabels(stages, fontsize=9.2, fontweight="bold", color=P["navy"])
    ax1.set_ylim(0, 86); ax1.set_xlim(-0.55, 3.55)
    style_light(ax1, title="Test Top-100 Precision (%)", ylabel="Thieves / 100 visits")

    ax2.bar(x, pnl, width=0.64, color=[P["crimson"], P["navy_mid"], P["navy"], P["teal"]])
    ax2.axhline(0, color=P["navy"], lw=1.0)
    for xi, val, rl in zip(x, pnl, rois):
        if val >= 0:
            ax2.text(xi, val + 18, f"+{val:.0f}k\n({rl})", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=P["teal"] if xi == 3 else P["navy"])
        else:
            ax2.text(xi, val - 18, f"{val:.0f}k\n({rl})", ha="center", va="top", fontsize=8.8, fontweight="bold", color=P["crimson"])
    ax2.set_xticks(x); ax2.set_xticklabels(stages, fontsize=9.2, fontweight="bold", color=P["navy"])
    ax2.set_ylim(-275, 535)
    style_light(ax2, title="100-Visit Net P&L (k DZD)", ylabel="Net profit / loss (k DZD)")
    save_trans(fig, "chart5_trans.png")


# 11. Slide 8 Bottom-Right: Early Detection (transparent)
def build_chart6_trans():
    df = pd.read_csv(ROOT / "report" / "results" / "v3_early_detection_horizons.csv")
    horizons = sorted(df["horizon_days"].unique())
    x = np.arange(len(horizons))
    fig, ax = plt.subplots(figsize=(4.4, 3.85))
    fig.patch.set_alpha(0.0)
    for name, col, mk, lw in [
        ("SSL CatBoost (63D)", P["teal"], "o", 2.5),
        ("SSL LightGBM (63D)", P["navy"], "s", 2.3),
        ("Unsup. Isolation Forest (0-label)", P["slate_l"], "^", 1.9),
    ]:
        ys = df[df["model"] == name].sort_values("horizon_days")["val_top100_hits"].to_numpy(dtype=float) * 100
        ax.plot(x, ys, color=col, marker=mk, markersize=6.8, lw=lw, label=name.replace(" (63D)", "").replace(" (0-label)", ""))
        if "CatBoost" in name:
            ax.annotate("44% @ 6 mo", xy=(0, ys[0]), xytext=(0.1, ys[0] - 11.5), fontsize=8.5, fontweight="bold", color=P["teal"],
                        arrowprops=dict(arrowstyle="->", color=P["teal"], lw=1.1))
            ax.text(3.02, ys[-1] + 2.2, f"{ys[-1]:.0f}%", fontsize=9.4, fontweight="bold", color=col, ha="center")
        elif "LightGBM" in name:
            ax.text(2.0, ys[2] + 2.8, f"{ys[2]:.0f}%", fontsize=8.8, fontweight="bold", color=col, ha="center")
    ax.axhline(26.0, color=P["amber"], ls="--", lw=1.4)
    ax.text(3.38, 27.5, "26% breakeven", ha="right", fontsize=8.2, fontweight="bold", color=P["amber"])
    ax.set_xticks(x); ax.set_xticklabels(["6m", "12m", "24m", "34m"], fontsize=9.4, fontweight="bold", color=P["navy"])
    ax.set_ylim(5, 72); ax.set_xlim(-0.25, 3.45)
    ax.legend(loc="upper left", frameon=False, fontsize=8.4)
    style_light(ax, title="Early Detection (Val T100 %)", ylabel="Top-100 hit rate (%)")
    save_trans(fig, "chart6_trans.png")


def main():
    raw_sub, mapping = load_target_meters(["DFE7C9E480", "1AB6DF6673", "0387DD8A", "C096AE4A"])
    build_cover_visual()
    build_chart1_trans(raw_sub, mapping)
    build_ring_gap_signal()
    build_chart2_trans(raw_sub, mapping)
    build_chart3_trans()
    build_diag_v3_flow()
    build_chart4_dark_trans()
    build_ring_mondrian()
    build_rings_s8_kpis()
    build_chart5_trans()
    build_chart6_trans()
    print("All 11 transparent PPTX visuals generated.")


if __name__ == "__main__":
    main()
