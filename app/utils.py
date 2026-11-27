from __future__ import annotations

import numpy as np
import pandas as pd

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


def runs_of(mask: pd.Series) -> list[tuple[pd.Timestamp, pd.Timestamp, int]]:
    """Consecutive runs of True in a daily boolean Series: (first day, last day, length)."""
    edges = np.diff(np.concatenate(([0], mask.to_numpy().astype(int), [0])))
    starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    return [(mask.index[s], mask.index[e - 1], int(e - s)) for s, e in zip(starts, ends)]


def measured_days(raw: pd.Series) -> pd.Series:
    """True on days with a real reading. Missing and negative readings are not measured: clean() fills both."""
    return raw.notna() & raw.ge(0)


# Owner: Student A · used by: the meter inspector page.
def meter_quality(raw: pd.Series, cleaned: pd.Series) -> dict[str, object]:
    """Data-quality summary of one meter.

    Input:
        One meter's row from raw_readings() and the same row from clean().

    Output:
        A dict with the calendar length, measured days and coverage, missing
        and negative readings, capped spikes, zero days, the first and last
        real reading, how late the first reading is, and the longest run of
        days without a real reading.
    """
    measured = measured_days(raw)
    gaps = runs_of(~measured)
    longest = max(gaps, key=lambda run: run[2]) if gaps else None
    first = measured.idxmax() if measured.any() else None
    return {
        "days": len(raw),
        "measured": int(measured.sum()),
        "coverage": float(measured.mean()),
        "missing": int(raw.isna().sum()),
        "negative": int(raw.lt(0).sum()),
        "capped": int((measured & cleaned.lt(raw)).sum()),
        "zero days": int(cleaned.eq(0).sum()),
        "first reading": first,
        "last reading": measured[::-1].idxmax() if measured.any() else None,
        "late days": int((first - raw.index[0]).days) if first is not None else None,
        "longest gap": longest,
    }


# Owner: Student A · used by: the meter inspector page.
def cleaning_steps(raw: pd.Series, cleaned: pd.Series) -> pd.DataFrame:
    """What clean() changed on one meter, one row per rule, in the order clean() applies them.

    The rules are read from the result of clean(), never recomputed: the cap is
    the value of the capped days, the median the value of the edge-filled days.
    Negative readings also appear in the two gap rows, since clean() turns them
    into gaps before filling.
    """
    measured = measured_days(raw)
    not_measured = ~measured
    capped = measured & cleaned.lt(raw)
    if measured.any():
        inside = (raw.index > measured.idxmax()) & (raw.index < measured[::-1].idxmax())
        interpolated, edge = not_measured & inside, not_measured & ~inside
        no_reading = pd.Series(False, index=raw.index)
    else:
        interpolated = edge = pd.Series(False, index=raw.index)
        no_reading = not_measured

    cap = f"{cleaned[capped].max():,.1f} kWh" if capped.any() else "its robust mean + 3 std"
    median = f"Filled with the meter's median, {cleaned[edge].iloc[0]:,.1f} kWh" if edge.any() else "Filled with the meter's median"
    steps = pd.DataFrame([
        ("Negative readings", "Removed, then filled like a gap", raw.lt(0).sum()),
        ("Spikes", f"Capped to {cap}", capped.sum()),
        ("Gaps between two readings", "Linear interpolation", interpolated.sum()),
        ("Gaps at the start or the end", median, edge.sum()),
        ("No reading at all", "0 on every day", no_reading.sum()),
    ], columns=["Step", "What clean() did", "Days"])
    steps["Days"] = steps["Days"].astype(int)
    steps["Share of days"] = steps["Days"] / len(raw)
    return steps[(steps["Days"] > 0) | ~steps["Step"].eq("No reading at all")].reset_index(drop=True)


# Owner: Student A · display only: same rules as drop_longest_low_run and drop_recovery_index
# in src/features_consumption_drop.py. Update both together.
def longest_low_run(cleaned: pd.Series) -> dict[str, object] | None:
    """Longest run of low-use days (below 25% of the 75th-percentile baseline) on a cleaned meter.

    Output:
        None for a meter with a baseline under 1 kWh or no low day. Otherwise a
        dict with the baseline, the first and last day, the length in days, and
        the recovery index (mean of the 60 days after the run / the 60 days
        before: about 1.0 looks like a vacation, below 0.35 like a lasting
        drop), or None when the run is too short or too close to the start.
    """
    values = cleaned.to_numpy(dtype=float)
    baseline = float(np.percentile(values, 75))
    if baseline < 1.0:
        return None
    runs = runs_of(cleaned.lt(0.25 * baseline))
    if not runs:
        return None
    start, end, length = max(runs, key=lambda run: run[2])
    s, e, n = cleaned.index.get_loc(start), cleaned.index.get_loc(end) + 1, len(values)

    recovery = None
    if length >= 7 and s >= 15:
        before = values[max(0, s - 60):s].mean()
        after = values[e:min(n, e + 60)].mean() if e < n - 15 else values[max(s, n - 60):].mean()
        if before > 0.5:
            recovery = float(np.clip(after / (before + 1e-4), 0.0, 5.0))
    return {"baseline": baseline, "start": start, "end": end, "days": length, "recovery": recovery}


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
