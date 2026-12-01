"""Generate a single-page PDF field inspection ticket for one meter."""
from __future__ import annotations

from datetime import datetime
import io
import textwrap
from typing import Any

import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt
import pandas as pd

_RISK_COLORS = {
    "High": "#D92D20",
    "Watchlist": "#F47230",
    "Low": "#0AAC23",
}


def build_inspection_ticket_pdf(
    meter_id: str,
    probability: float | None,
    risk_tier: str | None,
    analysis: dict[str, Any],
    notes: list[str],
) -> bytes:
    """Render a clean one-page PDF field inspection ticket and return PDF bytes."""
    buf = io.BytesIO()
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")  # A4 portrait

    # Top header banner
    ax_hdr = fig.add_axes([0.06, 0.87, 0.88, 0.085])
    ax_hdr.axis("off")
    ax_hdr.add_patch(plt.Rectangle((0, 0), 1, 1, facecolor="#0E3D7E", edgecolor="none", transform=ax_hdr.transAxes))
    ax_hdr.text(0.03, 0.64, "SMART METER WATCHDOG — FIELD INSPECTION TICKET", color="white", fontsize=12.5, fontweight="bold", va="center")
    ax_hdr.text(
        0.03,
        0.25,
        f"Meter ID: {meter_id}    |    Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        color="#D7E6FA",
        fontsize=9.2,
        va="center",
        family="monospace",
    )

    badge_label = f"{risk_tier or 'Not scorable'}"
    if probability is not None and risk_tier is not None:
        badge_label = f"{risk_tier.upper()} ({probability * 100:.1f}%)"
    badge_color = _RISK_COLORS.get(risk_tier or "", "#5F6B7A")
    ax_hdr.text(
        0.97,
        0.5,
        badge_label,
        color="white",
        fontsize=10,
        fontweight="bold",
        ha="right",
        va="center",
        bbox=dict(boxstyle="round,pad=0.45", facecolor=badge_color, edgecolor="none"),
    )

    # Metrics summary box
    quality = analysis.get("quality", {})
    feats = analysis.get("features")
    if isinstance(feats, pd.DataFrame) and len(feats) > 0:
        feat_row = feats.iloc[0]
    elif isinstance(feats, pd.Series):
        feat_row = feats
    else:
        feat_row = pd.Series(dtype=float)

    n_days = quality.get("days", 0) or 0
    measured = quality.get("measured", 0) or 0
    missing = quality.get("missing", 0) or 0
    zeros = quality.get("zero days", 0) or 0
    missing_pct = 100.0 * missing / n_days if n_days else 0.0
    zero_pct = 100.0 * zeros / n_days if n_days else 0.0

    ax_meta = fig.add_axes([0.06, 0.72, 0.88, 0.125])
    ax_meta.axis("off")
    ax_meta.text(0.0, 0.90, "1. Meter Risk & Feature Summary", fontsize=11, fontweight="bold", color="#0E3D7E")

    left_lines = [
        f"Active status:       {'Active (>0 kWh after cleaning)' if analysis.get('active', False) else 'Inactive (all-zero after cleaning)'}",
        f"Theft probability:   {f'{probability:.4f} ({probability*100:.1f}%)' if probability is not None else 'Not scorable (inactive)'}",
        f"Measured / Calendar: {measured:,} / {n_days:,} days ({quality.get('coverage', 0.0)*100:.1f}%)",
        f"Missing / Zero days: {missing:,} ({missing_pct:.1f}%)  |  {zeros:,} ({zero_pct:.1f}%)",
    ]
    right_lines = [
        f"Daily mean / IQR:    {feat_row.get('lvl_mean', float('nan')):.2f} / {feat_row.get('lvl_iqr', float('nan')):.2f} kWh",
        f"Longest low run:     {feat_row.get('drop_longest_low_run', float('nan')):.0f} days",
        f"Recovery index:      {feat_row.get('drop_recovery_index', float('nan')):.2f}",
        f"Regime shift:        {feat_row.get('drop_regime_shift', float('nan')):.2f}",
    ]
    ax_meta.text(0.01, 0.70, "\n".join(left_lines), fontsize=9.0, va="top", family="monospace", linespacing=1.55, color="#1F2937")
    ax_meta.text(0.51, 0.70, "\n".join(right_lines), fontsize=9.0, va="top", family="monospace", linespacing=1.55, color="#1F2937")

    # Daily consumption chart
    ax_ts = fig.add_axes([0.09, 0.44, 0.83, 0.23])
    cleaned = analysis.get("cleaned")
    if isinstance(cleaned, pd.DataFrame) and len(cleaned) > 0:
        series = pd.to_numeric(cleaned.iloc[0], errors="coerce")
    elif isinstance(cleaned, pd.Series):
        series = pd.to_numeric(cleaned, errors="coerce")
    else:
        series = pd.Series(dtype=float)

    if len(series) > 0:
        dates = pd.to_datetime(series.index, errors="coerce")
        valid = dates.notna() & series.notna()
        s_plot = pd.Series(series[valid].to_numpy(dtype=float), index=dates[valid]).sort_index()
        if len(s_plot) > 0:
            ax_ts.plot(s_plot.index, s_plot.values, color="#84B9F3", linewidth=0.75, label="Daily kWh (cleaned)")
            roll = s_plot.rolling(30, min_periods=7).mean()
            ax_ts.plot(roll.index, roll.values, color="#0E3D7E", linewidth=1.6, label="30-day rolling mean")
            low_run = analysis.get("low run")
            if isinstance(low_run, dict) and low_run.get("start") is not None and low_run.get("end") is not None:
                ax_ts.axvspan(pd.to_datetime(low_run["start"]), pd.to_datetime(low_run["end"]), color="#F47230", alpha=0.18, label="Longest low run")
    ax_ts.set_title("2. Cleaned Daily Consumption Profile", loc="left", fontsize=11, fontweight="bold", color="#0E3D7E", pad=8)
    ax_ts.set_ylabel("kWh / day", fontsize=9)
    ax_ts.grid(alpha=0.25)
    ax_ts.legend(loc="upper right", fontsize=8, frameon=True)
    ax_ts.tick_params(labelsize=8.5)

    # Observations & field checklist
    ax_obs = fig.add_axes([0.06, 0.06, 0.88, 0.32])
    ax_obs.axis("off")
    ax_obs.text(0.0, 0.94, "3. Automated Signal Notes", fontsize=11, fontweight="bold", color="#0E3D7E")

    wrapped_notes = []
    for n in (notes or ["No anomaly notes recorded."])[:6]:
        clean_n = str(n).replace("**", "")
        wrapped = textwrap.fill(f"• {clean_n}", width=95, subsequent_indent="  ")
        wrapped_notes.append(wrapped)
    ax_obs.text(0.01, 0.85, "\n".join(wrapped_notes), fontsize=9.2, va="top", linespacing=1.4, color="#1F2937")

    ax_obs.text(0.0, 0.36, "4. On-Site Inspector Checklist", fontsize=11, fontweight="bold", color="#0E3D7E")
    checklist = (
        "[  ] Inspect meter seal, casing integrity, and terminal block for tampering\n"
        "[  ] Measure live load current vs meter register pulse rate\n"
        "[  ] Check neutral/phase bypass or illegal service drop before meter\n"
        "[  ] Confirm whether prolonged low period aligns with customer absence / seasonal occupancy\n\n"
        "Inspector Name: ________________________    Date: ______________    Outcome: [  ] Confirmed  [  ] Honest"
    )
    ax_obs.text(0.01, 0.27, checklist, fontsize=9.2, va="top", linespacing=1.55, color="#374151")

    with PdfPages(buf) as pdf:
        pdf.savefig(fig, bbox_inches=None)
    plt.close(fig)
    return buf.getvalue()
