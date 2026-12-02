from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from app.utils import measured_days, runs_of

LIGHT_COLORS = {
    "surface": "#FFFFFF",
    "plot": "rgba(0,0,0,0)",
    "text": "#0F172A",
    "text secondary": "#475569",
    "grid": "#E2E8F0",
    "consumption": "#1D63C8",
    "trend": "#0E3D7E",
    "filled": "#60A5FA",
    "not measured": "rgba(148, 163, 184, 0.16)",
    "attention": "#D97706",
    "track": "#CBD5E1",
    "low": "#15803D",
    "watchlist": "#D97706",
    "high": "#D92D20",
}

DARK_COLORS = {
    "surface": "#0B1120",
    "plot": "rgba(0,0,0,0)",
    "text": "#F1F5F9",
    "text secondary": "#94A3B8",
    "grid": "#1E293B",
    "consumption": "#60A5FA",
    "trend": "#93C5FD",
    "filled": "#38BDF8",
    "not measured": "rgba(148, 163, 184, 0.14)",
    "attention": "#FB923C",
    "track": "#334155",
    "low": "#4ADE80",
    "watchlist": "#FACC15",
    "high": "#F87171",
}

# Backwards-compatible alias used by external callers/tests.
COLORS = LIGHT_COLORS

YEAR_RAMP_LIGHT = ["#93C5FD", "#60A5FA", "#3B82F6", "#1D63C8", "#0E3D7E"]
YEAR_RAMP_DARK = ["#1E3A8A", "#2563EB", "#3B82F6", "#60A5FA", "#BAE6FD"]
AVAILABILITY_SCALE_LIGHT = [[0.0, "#EEF2F6"], [0.001, "#DBEAFE"], [0.5, "#60A5FA"], [1.0, "#1D4ED8"]]
AVAILABILITY_SCALE_DARK = [[0.0, "#1E293B"], [0.001, "#172554"], [0.5, "#2563EB"], [1.0, "#60A5FA"]]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def is_dark_theme() -> bool:
    """Return True when the active Streamlit theme is dark, False otherwise."""
    try:
        import streamlit as st

        return getattr(st.context.theme, "type", "light") == "dark"
    except Exception:
        return False


def get_palette() -> dict[str, str]:
    """Return theme-appropriate colors for Plotly figures."""
    return DARK_COLORS if is_dark_theme() else LIGHT_COLORS


def _ordinal(value: float) -> str:
    n = int(round(value))
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _year_colors(years: list[int], dark: bool) -> dict[int, str]:
    ramp = YEAR_RAMP_DARK if dark else YEAR_RAMP_LIGHT
    if len(years) == 1:
        return {years[0]: ramp[-1]}
    steps = [round(i * (len(ramp) - 1) / (len(years) - 1)) for i in range(len(years))]
    return {year: ramp[step] for year, step in zip(years, steps)}


# Owner: Student A · used by: the meter inspector page.
def monthly_chart(monthly: pd.DataFrame, min_measured: float) -> go.Figure:
    """Mean daily kWh per month, one line per year, light (oldest) to dark/bright (newest).

    Comparing a month with the same month of another year removes the summer
    peak. Hollow markers: months with less than `min_measured` real readings,
    so their value is mostly filled by clean().
    """
    dark = is_dark_theme()
    palette = get_palette()
    figure = go.Figure()
    colors = _year_colors(sorted(monthly["year"].unique()), dark=dark)
    for year, rows in monthly.groupby("year"):
        reliable = rows["measured"].ge(min_measured)
        figure.add_trace(go.Scatter(
            x=[MONTHS[m - 1] for m in rows["month"]],
            y=rows["kwh"],
            mode="lines+markers",
            name=str(year),
            legendgroup=str(year),
            showlegend=False,
            line={"color": colors[year], "width": 2.2},
            marker={
                "size": 8,
                "color": [colors[year] if r else palette["surface"] for r in reliable],
                "line": {"color": colors[year], "width": 2},
            },
            customdata=rows["measured"],
            hovertemplate="%{y:,.1f} kWh/day · %{customdata:.0%} measured",
        ))
        figure.add_trace(go.Scatter(
            x=[None],
            y=[None],
            mode="lines+markers",
            name=str(year),
            legendgroup=str(year),
            line={"color": colors[year], "width": 2.2},
            marker={"size": 8, "color": colors[year]},
        ))
    apply_style(figure, height=340)
    figure.update_xaxes(categoryorder="array", categoryarray=MONTHS)
    figure.update_yaxes(title_text="Mean kWh per day")
    return figure


# Owner: Student A · used by: the meter inspector page.
def availability_chart(monthly: pd.DataFrame) -> go.Figure:
    """Share of each month's days with a real reading, years × months. Blank: outside the meter's calendar."""
    dark = is_dark_theme()
    palette = get_palette()
    scale = AVAILABILITY_SCALE_DARK if dark else AVAILABILITY_SCALE_LIGHT
    grid = monthly.pivot(index="year", columns="month", values="measured").reindex(columns=range(1, 13))
    figure = go.Figure(go.Heatmap(
        z=grid.to_numpy(),
        x=MONTHS,
        y=[str(year) for year in grid.index],
        colorscale=scale,
        zmin=0,
        zmax=1,
        xgap=3,
        ygap=3,
        colorbar={
            "title": {"text": "Measured", "side": "right"},
            "tickformat": ".0%",
            "tickvals": [0, 0.5, 1],
            "thickness": 10,
            "outlinewidth": 0,
        },
        hovertemplate="%{x} %{y}: %{z:.0%} of days measured<extra></extra>",
    ))
    apply_style(figure, height=340)
    figure.update_layout(hovermode="closest")
    figure.update_yaxes(autorange="reversed", gridcolor=palette["plot"], type="category", rangemode="normal")
    figure.update_xaxes(tickangle=0, tickfont={"size": 10})
    return figure


# Owner: Student A · used by: the meter inspector page.
def profile_chart(percentiles: pd.DataFrame) -> go.Figure:
    """One row per feature: a 0-100 track, the median of all meters (tick) and this meter (dot).

    Dots at or beyond the 5th / 95th percentile turn attention-colored and carry
    their percentile as a label. Descriptive only, not a theft score.
    """
    palette = get_palette()
    rows = percentiles.iloc[::-1]
    unusual = rows["percentile"].ge(95) | rows["percentile"].le(5)
    figure = go.Figure()
    for label in rows["label"]:
        figure.add_trace(go.Scatter(
            x=[0, 100],
            y=[label, label],
            mode="lines",
            line={"color": palette["track"], "width": 6},
            hoverinfo="skip",
            showlegend=False,
        ))
    figure.add_trace(go.Scatter(
        x=[50] * len(rows),
        y=rows["label"],
        mode="markers",
        name="Median of all meters",
        marker={"symbol": "line-ns", "size": 14, "line": {"color": palette["text secondary"], "width": 2}},
        hoverinfo="skip",
    ))
    figure.add_trace(go.Scatter(
        x=rows["percentile"],
        y=rows["label"],
        mode="markers+text",
        name="This meter",
        marker={
            "size": 12,
            "color": [palette["attention"] if u else palette["consumption"] for u in unusual],
            "line": {"color": palette["surface"], "width": 2},
        },
        text=[_ordinal(p) if u else "" for p, u in zip(rows["percentile"], unusual)],
        textposition=["middle left" if p >= 50 else "middle right" for p in rows["percentile"]],
        textfont={"color": palette["text"]},
        customdata=rows["value"],
        hovertemplate="%{y}<br>value %{customdata:,.2f} · percentile %{x:.0f}<extra></extra>",
    ))
    apply_style(figure, height=40 * len(rows) + 84)
    figure.update_layout(hovermode="closest", margin={"l": 8, "r": 16, "t": 44, "b": 16})
    figure.update_xaxes(
        range=[-4, 104],
        tickvals=[0, 25, 50, 75, 100],
        title_text="Percentile among active meters",
        showgrid=False,
    )
    figure.update_yaxes(showgrid=False, rangemode="normal")
    return figure


def risk_gauge_chart(probability: float, cutoffs: dict[str, float]) -> go.Figure:
    """Compact horizontal calibrated risk gauge showing Low / Watchlist / High zones."""
    palette = get_palette()
    watch = float(cutoffs["Watchlist"])
    high = float(cutoffs["High"])
    upper = max(0.32, high * 1.75, float(probability) * 1.15)
    upper = min(1.0, upper)

    if probability >= high:
        marker_color = palette["high"]
        tier_label = "High"
    elif probability >= watch:
        marker_color = palette["watchlist"]
        tier_label = "Watchlist"
    else:
        marker_color = palette["low"]
        tier_label = "Low"

    fig = go.Figure()
    # Zone bars
    zones = [
        ("Low", 0.0, watch, "rgba(21, 128, 61, 0.18)"),
        ("Watchlist", watch, high - watch, "rgba(217, 119, 6, 0.24)"),
        ("High", high, upper - high, "rgba(217, 45, 32, 0.20)"),
    ]
    for name, base, width, color in zones:
        fig.add_trace(go.Bar(
            y=["Risk"],
            x=[max(0.0, width)],
            base=[base],
            orientation="h",
            marker={"color": color, "line": {"width": 0}},
            width=0.55,
            name=name,
            hoverinfo="skip",
            showlegend=False,
        ))

    fig.add_vline(x=watch, line_dash="dot", line_color=palette["watchlist"], line_width=1.5)
    fig.add_vline(x=high, line_dash="dot", line_color=palette["high"], line_width=1.5)

    fig.add_trace(go.Scatter(
        x=[probability],
        y=["Risk"],
        mode="markers+text",
        marker={"size": 13, "symbol": "diamond", "color": marker_color, "line": {"color": palette["surface"], "width": 2}},
        text=[f"{probability:.1%}"],
        textposition="top center",
        textfont={"color": palette["text"], "size": 11},
        hovertemplate=f"Score: {probability:.4f} ({probability:.1%}) · {tier_label}<extra></extra>",
        showlegend=False,
    ))

    fig.update_layout(
        height=88,
        barmode="overlay",
        paper_bgcolor=palette["plot"],
        plot_bgcolor=palette["plot"],
        margin={"l": 4, "r": 8, "t": 22, "b": 20},
        font={"color": palette["text secondary"], "size": 11},
        hovermode="closest",
        annotations=[
            {
                "x": watch, "y": -0.35, "xref": "x", "yref": "paper",
                "text": f"{watch:.1%}", "showarrow": False,
                "font": {"size": 10, "color": palette["text secondary"]},
                "xanchor": "right",
            },
            {
                "x": high, "y": -0.35, "xref": "x", "yref": "paper",
                "text": f"{high:.1%}", "showarrow": False,
                "font": {"size": 10, "color": palette["text secondary"]},
                "xanchor": "left",
            },
        ],
    )
    fig.update_xaxes(range=[0, upper], showgrid=False, zeroline=False, showticklabels=False, fixedrange=True)
    fig.update_yaxes(showgrid=False, showticklabels=False, fixedrange=True)
    return fig


# Owner: Student A · used by: every chart of the app, so both pages look alike.
def apply_style(figure: go.Figure, height: int = 420) -> go.Figure:
    """Shared theme-aware look: transparent canvas, subtle grid, secondary-ink axes, legend on top."""
    palette = get_palette()
    figure.update_layout(
        height=height,
        paper_bgcolor=palette["plot"],
        plot_bgcolor=palette["plot"],
        font={"color": palette["text secondary"], "size": 12},
        margin={"l": 64, "r": 16, "t": 48, "b": 16},
        hovermode="x unified",
        hoverlabel={"bgcolor": palette["surface"], "bordercolor": palette["track"], "font": {"color": palette["text"]}},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "font": {"color": palette["text"]}},
    )
    figure.update_xaxes(
        showgrid=False,
        linecolor=palette["grid"],
        ticks="outside",
        tickcolor=palette["grid"],
        automargin=True,
        title_standoff=8,
    )
    figure.update_yaxes(
        gridcolor=palette["grid"],
        zeroline=False,
        rangemode="tozero",
        automargin=True,
        title_standoff=12,
    )
    return figure


def _bands(runs: list[tuple[pd.Timestamp, pd.Timestamp, int]], top: float) -> tuple[list, list]:
    half_day = pd.Timedelta(hours=12)
    x, y = [], []
    for start, end, _ in runs:
        x += [start - half_day, start - half_day, end + half_day, end + half_day, None]
        y += [0, top, top, 0, None]
    return x, y


# Owner: Student A · used by: the meter inspector page.
def consumption_chart(raw: pd.Series, cleaned: pd.Series, low_run: dict | None) -> go.Figure:
    """Daily consumption of one meter, made to be audited.

    - Grey bands: days with no real reading (missing or negative), which clean() filled.
    - Solid blue: measured days. Dashed light blue: the values clean() filled in.
    - Dark/bright blue: 30-day centred mean, the trend, drawn on measured days only.
    - Amber x: spikes capped by clean(), drawn at the cap, raw value in the hover.
    - Amber band: the longest low-use run (same rule as drop_longest_low_run).
    """
    palette = get_palette()
    measured = measured_days(raw)
    filled = ~measured
    near_filled = filled | filled.shift(1, fill_value=False) | filled.shift(-1, fill_value=False)
    capped = measured & cleaned.lt(raw)
    top = max(float(cleaned.max()) * 1.12, 1.0)
    trend = cleaned.rolling(30, center=True, min_periods=15).mean().where(measured)

    figure = go.Figure()
    band_x, band_y = _bands(runs_of(filled), top)
    if band_x:
        figure.add_trace(go.Scatter(
            x=band_x,
            y=band_y,
            fill="toself",
            mode="none",
            name="Not measured",
            fillcolor=palette["not measured"],
            hoverinfo="skip",
        ))
    figure.add_trace(go.Scatter(
        x=cleaned.index,
        y=cleaned.where(measured),
        mode="lines",
        name="Measured",
        line={"color": palette["consumption"], "width": 1.3},
        hovertemplate="%{y:,.1f} kWh",
    ))
    if filled.any():
        figure.add_trace(go.Scatter(
            x=cleaned.index,
            y=cleaned.where(near_filled),
            mode="lines",
            name="Filled by clean()",
            line={"color": palette["filled"], "width": 1.6, "dash": "dot"},
            hovertemplate="%{y:,.1f} kWh (filled)",
        ))
    figure.add_trace(go.Scatter(
        x=trend.index,
        y=trend,
        mode="lines",
        name="30-day mean",
        line={"color": palette["trend"], "width": 2.2},
        hovertemplate="%{y:,.1f} kWh",
    ))
    if capped.any():
        figure.add_trace(go.Scatter(
            x=cleaned.index[capped],
            y=cleaned[capped],
            mode="markers",
            name="Capped spike",
            marker={"color": palette["attention"], "symbol": "x", "size": 9},
            customdata=raw[capped],
            hovertemplate="raw %{customdata:,.1f} kWh, capped to %{y:,.1f} kWh",
        ))
    if low_run is not None:
        figure.add_vrect(
            x0=low_run["start"] - pd.Timedelta(hours=12),
            x1=low_run["end"] + pd.Timedelta(hours=12),
            fillcolor=palette["attention"],
            opacity=0.14,
            line_width=0,
            layer="below",
            annotation_text=f"Longest low-use run · {low_run['days']}d",
            annotation_position="top left",
            annotation_font={"color": palette["text"], "size": 11},
        )

    apply_style(figure, height=440)
    figure.update_yaxes(title_text="kWh per day", range=[0, top])
    figure.update_xaxes(
        rangeslider={"visible": True, "thickness": 0.06, "bgcolor": palette["grid"]},
        rangeselector={
            "buttons": [
                {"count": 3, "label": "3M", "step": "month", "stepmode": "backward"},
                {"count": 1, "label": "1Y", "step": "year", "stepmode": "backward"},
                {"label": "All", "step": "all"},
            ],
            "x": 1,
            "xanchor": "right",
            "y": 1.02,
            "yanchor": "bottom",
            "bgcolor": palette["grid"],
            "activecolor": palette["filled"],
            "font": {"color": palette["text"]},
        },
    )
    return figure
