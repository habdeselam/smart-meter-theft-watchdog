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
}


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
    figure.update_xaxes(showgrid=False, linecolor=COLORS["grid"], ticks="outside", tickcolor=COLORS["grid"])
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
