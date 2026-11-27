from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

RISK_CUTOFFS: dict[str, float] | None = None


# Owner: Student A · used by: the meter inspector page.
def raw_readings(df: pd.DataFrame) -> pd.DataFrame:
    """Raw readings on the same calendar as clean(), with nothing filled.

    Input:
        DataFrame in data.csv format (`CONS_NO`, optional `FLAG`, one column
        per day named like "2014/1/1").

    Output:
        Index `CONS_NO`, one column per calendar day, sorted, gaps left as NaN.
    """
    days = df.set_index("CONS_NO").drop(columns="FLAG", errors="ignore")
    days.columns = pd.to_datetime(days.columns, format="%Y/%m/%d")
    days = days.sort_index(axis=1)
    calendar = pd.date_range(days.columns.min(), days.columns.max(), freq="D")
    return days.reindex(columns=calendar).astype("float64")


# Owner: Student A · used by: the meter inspector page.
def meter_quality(raw: pd.Series, cleaned: pd.Series) -> dict[str, object]:
    """What clean() had to fix on one meter.

    Input:
        One meter's row from raw_readings() and the same row from clean().

    Output:
        A dict with the number of days, missing readings, negative readings,
        capped spikes, zero days and the first real reading.
    """
    present = raw.notna()
    valid = present & raw.ge(0)
    return {
        "days": len(raw),
        "missing": int((~present).sum()),
        "negative": int(raw.lt(0).sum()),
        "capped": int((valid & cleaned.lt(raw)).sum()),
        "zero days": int(cleaned.eq(0).sum()),
        "first reading": raw.first_valid_index(),
    }


# Owner: Student A · used by: the meter inspector page.
def consumption_chart(raw: pd.Series, cleaned: pd.Series) -> go.Figure:
    """Daily consumption of one meter, raw vs after clean().

    Capped spikes are drawn at their capped value, with the raw value in the
    hover, so one huge spike does not flatten the rest of the chart.
    """
    capped = raw.notna() & raw.ge(0) & cleaned.lt(raw)
    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=raw.index, y=raw.where(raw.ge(0) & ~capped), mode="lines", name="Raw reading",
        line={"color": "lightgrey", "width": 1}, connectgaps=False,
    ))
    figure.add_trace(go.Scatter(
        x=cleaned.index, y=cleaned, mode="lines", name="After clean()",
        line={"color": "#1f77b4", "width": 1.5},
    ))
    figure.add_trace(go.Scatter(
        x=cleaned.index[capped], y=cleaned[capped], mode="markers", name="Capped spike",
        marker={"color": "#d62728", "symbol": "x", "size": 8},
        customdata=raw[capped], hovertemplate="%{x|%Y-%m-%d}<br>raw %{customdata:,.1f} kWh<br>capped to %{y:,.1f} kWh",
    ))
    figure.update_layout(
        xaxis_title="Date", yaxis_title="kWh per day", hovermode="x unified",
        legend={"orientation": "h", "y": 1.1}, margin={"t": 30, "b": 40},
    )
    return figure


# Owner: Student A · cut-offs set on Day 8 from the winning model's validation probabilities.
def risk_level(probability: float) -> str | None:
    """Low / Watchlist / High for one theft probability, None until the cut-offs are set."""
    if RISK_CUTOFFS is None:
        return None
    if probability >= RISK_CUTOFFS["High"]:
        return "High"
    if probability >= RISK_CUTOFFS["Watchlist"]:
        return "Watchlist"
    return "Low"
