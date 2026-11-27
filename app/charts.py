from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from app.utils import measured_days, runs_of

COLORS = {
    "surface": "#FFFFFF",
    "text": "#1B2330",
    "text secondary": "#5F6B7A",
    "grid": "#EEF1F5",
    "consumption": "#257DE0",
    "trend": "#0E3D7E",
    "filled": "#84B9F3",
    "not measured": "#EEF1F5",
    "attention": "#F47230",
    "track": "#E4E8EE",
}
YEAR_RAMP = ["#84B9F3", "#519CED", "#257DE0", "#1B64BE", "#0F4A96"]
AVAILABILITY_SCALE = [[0.0, "#EEF1F5"], [0.001, "#CCE3FD"], [0.5, "#6AABF1"], [1.0, "#1757AC"]]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _ordinal(value: float) -> str:
    n = int(round(value))
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _year_colors(years: list[int]) -> dict[int, str]:
    if len(years) == 1:
        return {years[0]: COLORS["consumption"]}
    steps = [round(i * (len(YEAR_RAMP) - 1) / (len(years) - 1)) for i in range(len(years))]
    return {year: YEAR_RAMP[step] for year, step in zip(years, steps)}


# Owner: Student A · used by: the meter inspector page.
def monthly_chart(monthly: pd.DataFrame, min_measured: float) -> go.Figure:
    """Mean daily kWh per month, one line per year, light (oldest) to dark (newest).

    Comparing a month with the same month of another year removes the summer
    peak. Hollow markers: months with less than `min_measured` real readings,
    so their value is mostly filled by clean().
    """
    figure = go.Figure()
    colors = _year_colors(sorted(monthly["year"].unique()))
    for year, rows in monthly.groupby("year"):
        reliable = rows["measured"].ge(min_measured)
        figure.add_trace(go.Scatter(
            x=[MONTHS[m - 1] for m in rows["month"]], y=rows["kwh"], mode="lines+markers", name=str(year),
            legendgroup=str(year), showlegend=False,
            line={"color": colors[year], "width": 2},
            marker={"size": 8, "color": [colors[year] if r else COLORS["surface"] for r in reliable],
                    "line": {"color": colors[year], "width": 2}},
            customdata=rows["measured"], hovertemplate="%{y:,.1f} kWh/day · %{customdata:.0%} measured",
        ))
        figure.add_trace(go.Scatter(
            x=[None], y=[None], mode="lines+markers", name=str(year), legendgroup=str(year),
            line={"color": colors[year], "width": 2}, marker={"size": 8, "color": colors[year]},
        ))
    apply_style(figure, height=360)
    figure.update_xaxes(categoryorder="array", categoryarray=MONTHS)
    figure.update_yaxes(title_text="Mean kWh per day")
    return figure


# Owner: Student A · used by: the meter inspector page.
def availability_chart(monthly: pd.DataFrame) -> go.Figure:
    """Share of each month's days with a real reading, years × months. Blank: outside the meter's calendar."""
    grid = monthly.pivot(index="year", columns="month", values="measured").reindex(columns=range(1, 13))
    figure = go.Figure(go.Heatmap(
        z=grid.to_numpy(), x=MONTHS, y=[str(year) for year in grid.index],
        colorscale=AVAILABILITY_SCALE, zmin=0, zmax=1, xgap=3, ygap=3,
        colorbar={"title": {"text": "Measured", "side": "right"}, "tickformat": ".0%", "tickvals": [0, 0.5, 1],
                  "thickness": 10, "outlinewidth": 0},
        hovertemplate="%{x} %{y}: %{z:.0%} of days measured<extra></extra>",
    ))
    apply_style(figure, height=360)
    figure.update_layout(hovermode="closest")
    figure.update_yaxes(autorange="reversed", gridcolor=COLORS["surface"], type="category", rangemode="normal")
    figure.update_xaxes(tickangle=0, tickfont={"size": 10})
    return figure


# Owner: Student A · used by: the meter inspector page.
def profile_chart(percentiles: pd.DataFrame) -> go.Figure:
    """One row per feature: a 0-100 track, the median of all meters (grey tick) and this meter (dot).

    Dots at or beyond the 5th / 95th percentile turn orange and carry their
    percentile as a label. Descriptive only, not a theft score.
    """
    rows = percentiles.iloc[::-1]
    unusual = rows["percentile"].ge(95) | rows["percentile"].le(5)
    figure = go.Figure()
    for label in rows["label"]:
        figure.add_trace(go.Scatter(x=[0, 100], y=[label, label], mode="lines", line={"color": COLORS["track"], "width": 6},
                                    hoverinfo="skip", showlegend=False))
    figure.add_trace(go.Scatter(
        x=[50] * len(rows), y=rows["label"], mode="markers", name="Median of all meters",
        marker={"symbol": "line-ns", "size": 14, "line": {"color": COLORS["text secondary"], "width": 2}}, hoverinfo="skip",
    ))
    figure.add_trace(go.Scatter(
        x=rows["percentile"], y=rows["label"], mode="markers+text", name="This meter",
        marker={"size": 12, "color": [COLORS["attention"] if u else COLORS["consumption"] for u in unusual],
                "line": {"color": COLORS["surface"], "width": 2}},
        text=[_ordinal(p) if u else "" for p, u in zip(rows["percentile"], unusual)],
        textposition=["middle left" if p >= 50 else "middle right" for p in rows["percentile"]], textfont={"color": COLORS["text"]},
        customdata=rows["value"], hovertemplate="%{y}<br>value %{customdata:,.2f} · percentile %{x:.0f}<extra></extra>",
    ))
    apply_style(figure, height=40 * len(rows) + 90)
    figure.update_layout(hovermode="closest", margin={"l": 8, "r": 16, "t": 48, "b": 16})
    figure.update_xaxes(range=[-4, 104], tickvals=[0, 25, 50, 75, 100], title_text="Percentile among active meters",
                        showgrid=False)
    figure.update_yaxes(showgrid=False, rangemode="normal")
    return figure


# Owner: Student A · used by: every chart of the app, so both pages look alike.
def apply_style(figure: go.Figure, height: int = 420) -> go.Figure:
    """Shared look: white surface, recessive grid, secondary-ink axes, legend on top."""
    figure.update_layout(
        height=height,
        paper_bgcolor=COLORS["surface"],
        plot_bgcolor=COLORS["surface"],
        font={"color": COLORS["text secondary"], "size": 12},
        margin={"l": 64, "r": 16, "t": 48, "b": 16},
        hovermode="x unified",
        hoverlabel={"bgcolor": COLORS["surface"], "font": {"color": COLORS["text"]}},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "font": {"color": COLORS["text"]}},
    )
    figure.update_xaxes(showgrid=False, linecolor=COLORS["grid"], ticks="outside", tickcolor=COLORS["grid"], automargin=True, title_standoff=8)
    figure.update_yaxes(gridcolor=COLORS["grid"], zeroline=False, rangemode="tozero", automargin=True, title_standoff=12)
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
    - Dark blue: 30-day centred mean, the trend, drawn on measured days only.
    - Orange x: spikes capped by clean(), drawn at the cap, raw value in the hover.
    - Orange band: the longest low-use run (same rule as drop_longest_low_run).
    """
    measured = measured_days(raw)
    filled = ~measured
    near_filled = filled | filled.shift(1, fill_value=False) | filled.shift(-1, fill_value=False)
    capped = measured & cleaned.lt(raw)
    top = max(float(cleaned.max()) * 1.1, 1.0)
    trend = cleaned.rolling(30, center=True, min_periods=15).mean().where(measured)

    figure = go.Figure()
    band_x, band_y = _bands(runs_of(filled), top)
    if band_x:
        figure.add_trace(go.Scatter(
            x=band_x, y=band_y, fill="toself", mode="none", name="Not measured",
            fillcolor=COLORS["not measured"], hoverinfo="skip",
        ))
    figure.add_trace(go.Scatter(
        x=cleaned.index, y=cleaned.where(measured), mode="lines", name="Measured",
        line={"color": COLORS["consumption"], "width": 1.2}, hovertemplate="%{y:,.1f} kWh",
    ))
    if filled.any():
        figure.add_trace(go.Scatter(
            x=cleaned.index, y=cleaned.where(near_filled), mode="lines", name="Filled by clean()",
            line={"color": COLORS["filled"], "width": 1.6, "dash": "dot"},
            hovertemplate="%{y:,.1f} kWh (filled)",
        ))
    figure.add_trace(go.Scatter(
        x=trend.index, y=trend, mode="lines", name="30-day mean",
        line={"color": COLORS["trend"], "width": 2}, hovertemplate="%{y:,.1f} kWh",
    ))
    if capped.any():
        figure.add_trace(go.Scatter(
            x=cleaned.index[capped], y=cleaned[capped], mode="markers", name="Capped spike",
            marker={"color": COLORS["attention"], "symbol": "x", "size": 9},
            customdata=raw[capped], hovertemplate="raw %{customdata:,.1f} kWh, capped to %{y:,.1f} kWh",
        ))
    if low_run is not None:
        figure.add_vrect(
            x0=low_run["start"] - pd.Timedelta(hours=12), x1=low_run["end"] + pd.Timedelta(hours=12),
            fillcolor=COLORS["attention"], opacity=0.12, line_width=0, layer="below",
            annotation_text=f"Longest low-use run · {low_run['days']} days", annotation_position="top left",
            annotation_font={"color": COLORS["text"], "size": 11},
        )

    apply_style(figure, height=460)
    figure.update_yaxes(title_text="kWh per day", range=[0, top])
    figure.update_xaxes(
        rangeslider={"visible": True, "thickness": 0.06, "bgcolor": COLORS["grid"]},
        rangeselector={
            "buttons": [
                {"count": 3, "label": "3M", "step": "month", "stepmode": "backward"},
                {"count": 1, "label": "1Y", "step": "year", "stepmode": "backward"},
                {"label": "All", "step": "all"},
            ],
            "x": 1, "xanchor": "right", "y": 1.02, "yanchor": "bottom",
            "bgcolor": COLORS["grid"], "activecolor": COLORS["filled"], "font": {"color": COLORS["text"]},
        },
    )
    return figure
