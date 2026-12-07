from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

_MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
_V3_META_PATH = _MODELS_DIR / "model_v3_meta.json"
_V2_META_PATH = _MODELS_DIR / "model_v2_meta.json"


def _load_risk_cutoffs() -> dict[str, float]:
    default_v1 = {
        "High": 0.1724,       # Validation Top-100 cutoff (v1 fallback)
        "Watchlist": 0.1448,  # Validation optimal F1 threshold (v1 fallback)
    }
    for meta_path in (_V3_META_PATH, _V2_META_PATH):
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                cutoffs = meta.get("risk_cutoffs")
                if isinstance(cutoffs, dict) and "High" in cutoffs and "Watchlist" in cutoffs:
                    return {
                        "High": float(cutoffs["High"]),
                        "Watchlist": float(cutoffs["Watchlist"]),
                    }
            except Exception:
                pass
    return default_v1


RISK_CUTOFFS: dict[str, float] | None = _load_risk_cutoffs()
MIN_MEASURED_SHARE = 0.5
FEATURE_LABELS = {
    "lvl_mean": "Mean daily kWh",
    "lvl_median": "Median daily kWh",
    "lvl_std": "Spread of daily readings",
    "lvl_iqr": "Spread of the middle 50% of days",
    "lvl_cv": "Spread relative to the mean",
    "lvl_vol_7d": "Short-term jitter (7 days)",
    "lvl_vol_30d": "Long-term swings (30 days)",
    "drop_longest_low_run": "Longest low-use run",
    "drop_recovery_index": "Recovery after the longest low-use run",
    "drop_low_day_ratio": "Share of low-use days",
    "drop_zero_ratio": "Share of near-zero days",
    "drop_summer_winter_ratio": "Summer / winter ratio",
    "drop_regime_shift": "Change between the two halves",
}

SIMULATION_PRESETS: dict[str, dict[str, float | int | str]] = {
    "Sustained bypass": {
        "description": "High residential/commercial load with a prolonged mid-series bypass drop that does not recover.",
        "baseline_kwh": 24.0,
        "summer_boost": 1.40,
        "drop_days": 220,
        "recovery_ratio": 0.15,
        "noise_pct": 0.50,
    },
    "Vacationing household": {
        "description": "Typical household that drops sharply for a two-week holiday, then returns to normal usage.",
        "baseline_kwh": 7.0,
        "summer_boost": 1.15,
        "drop_days": 14,
        "recovery_ratio": 1.00,
        "noise_pct": 0.18,
    },
    "Erratic high-load tamperer": {
        "description": "Heavy consumer with high day-to-day swings, a prolonged drop, and a sharp post-drop rebound.",
        "baseline_kwh": 22.0,
        "summer_boost": 1.70,
        "drop_days": 90,
        "recovery_ratio": 1.70,
        "noise_pct": 0.55,
    },
    "Steady honest household": {
        "description": "Consistent year-round residential profile with mild summer AC lift and no prolonged low-use streaks.",
        "baseline_kwh": 6.0,
        "summer_boost": 1.15,
        "drop_days": 0,
        "recovery_ratio": 1.00,
        "noise_pct": 0.15,
    },
}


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


# Owner: Student A · used by: the month-by-month charts of the meter inspector.
def monthly_profile(raw: pd.Series, cleaned: pd.Series) -> pd.DataFrame:
    """One row per calendar month of one meter.

    Output columns: `year`, `month`, `kwh` (mean daily kWh after clean()),
    `measured` (share of the month's days with a real reading) and `days`.
    """
    frame = pd.DataFrame({"kwh": cleaned, "measured": measured_days(raw)})
    profile = frame.groupby([frame.index.year, frame.index.month]).agg(
        kwh=("kwh", "mean"), measured=("measured", "mean"), days=("kwh", "size"))
    profile.index.names = ["year", "month"]
    return profile.reset_index()


# Owner: Student A · used by: the "compared with all meters" section of the meter inspector.
def feature_percentiles(meter_features: pd.Series, reference: pd.DataFrame) -> pd.DataFrame:
    """Where one meter's 13 features sit among the reference meters, from 0 to 100.

    Input:
        One row of build_features(), and the build_features() table of the
        meters to compare with (the active meters of features.csv).

    Output:
        One row per feature: `feature`, `label`, `family` ("lvl" or "drop"),
        `value` and `percentile`. Ties count half, so a value shared by many
        meters (a zero ratio of 0, for example) sits in the middle of its tie.
        Descriptive only: a high percentile is not a theft score.
    """
    rows = []
    for feature, value in meter_features.items():
        column = reference[feature]
        percentile = 100 * (column.lt(value).mean() + 0.5 * column.eq(value).mean())
        rows.append({
            "feature": feature,
            "label": FEATURE_LABELS.get(feature, feature),
            "family": feature.split("_")[0],
            "value": float(value),
            "percentile": float(percentile),
        })
    return pd.DataFrame(rows)


def _year_over_year(monthly: pd.DataFrame) -> list[str]:
    reliable = monthly[monthly["measured"].ge(MIN_MEASURED_SHARE)].pivot(index="month", columns="year", values="kwh")
    notes = []
    for before, after in zip(reliable.columns[:-1], reliable.columns[1:]):
        both = reliable[[before, after]].dropna()
        if len(both) < 3 or both[before].mean() <= 0:
            continue
        change = both[after].mean() / both[before].mean() - 1
        if abs(change) >= 0.2:
            size = f"**{change + 1:.1f} times** as high" if change >= 1 else f"**{abs(change):.0%} {'lower' if change < 0 else 'higher'}**"
            notes.append(f"Over the {len(both)} months well measured in both {before} and {after}, consumption is {size} in {after}.")
    return notes


# Owner: Student A · used by: the observations section of the meter inspector.
def observations(raw: pd.Series, cleaned: pd.Series, quality: dict, low_run: dict | None,
                 monthly: pd.DataFrame, percentiles: pd.DataFrame | None) -> list[str]:
    """Short factual sentences about one meter, from fixed rules.

    Each sentence states a measured fact (a date, a count, a ratio, a
    percentile). None of them is a judgement or a theft score.
    """
    notes = []
    if quality["first reading"] is not None and quality["late days"] > 0:
        notes.append(f"Readings start on {quality['first reading']:%Y-%m-%d}, **{quality['late days']} days** after the calendar starts.")
    longest = quality["longest gap"]
    if longest is not None and longest[2] >= 30:
        notes.append(f"No real reading for **{longest[2]} days** in a row ({longest[0]:%Y-%m-%d} → {longest[1]:%Y-%m-%d}): "
                     "the chart shows `clean()`'s filled values there.")
    if low_run is not None:
        text = (f"Longest low-use run: **{low_run['days']} days** ({low_run['start']:%Y-%m-%d} → {low_run['end']:%Y-%m-%d}), "
                f"below 25% of the meter's baseline of {low_run['baseline']:,.1f} kWh")
        if low_run["recovery"] is not None:
            text += f"; the 60 days after it average **{low_run['recovery']:.0%}** of the 60 days before"
        notes.append(text + ".")
    notes += _year_over_year(monthly)
    if quality["zero days"] / quality["days"] >= 0.1:
        notes.append(f"**{quality['zero days'] / quality['days']:.0%}** of the days are exactly 0 kWh after cleaning.")
    if quality["capped"] > 0:
        highest = raw[measured_days(raw) & cleaned.lt(raw)].max()
        notes.append(f"**{quality['capped']}** readings were above the meter's own cap; the highest raw reading was {highest:,.0f} kWh.")
    if percentiles is not None:
        if low_run is not None:
            percentiles = percentiles[~percentiles["feature"].isin(["drop_longest_low_run", "drop_recovery_index"])]
        for _, row in percentiles[percentiles["percentile"].ge(95)].sort_values("percentile", ascending=False).head(2).iterrows():
            notes.append(f"{row['label']}: higher than **{row['percentile']:.0f}%** of the active meters.")
        for _, row in percentiles[percentiles["percentile"].le(5)].sort_values("percentile").head(2).iterrows():
            notes.append(f"{row['label']}: lower than **{100 - row['percentile']:.0f}%** of the active meters.")
    return notes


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


def build_synthetic_meter_df(
    baseline_kwh: float,
    summer_boost: float = 1.2,
    drop_days: int = 0,
    recovery_ratio: float = 1.0,
    noise_pct: float = 0.2,
    start_date: str = "2014-01-01",
    n_days: int = 1035,
    cons_no: str = "SYNTH_UNSEEN_METER_001",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a synthetic 1-row meter DataFrame in exact data.csv schema for live testing."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start_date, periods=n_days, freq="D")
    day_of_year = dates.dayofyear.to_numpy()
    # Smooth seasonal wave peaking in July/August (day ~205)
    seasonal = 1.0 + (float(summer_boost) - 1.0) * 0.5 * (1.0 + np.cos(2 * np.pi * (day_of_year - 205) / 365.0))
    daily = float(baseline_kwh) * seasonal * (1.0 + rng.normal(0.0, float(noise_pct), size=n_days))

    if int(drop_days) > 0:
        drop_len = min(int(drop_days), max(1, n_days - 200))
        drop_start = min(max(120, n_days // 2 - drop_len // 2), n_days - drop_len - 80)
        drop_end = drop_start + drop_len
        daily[drop_start:drop_end] = float(baseline_kwh) * 0.10 * (1.0 + rng.normal(0.0, 0.15, size=drop_len))
        daily[drop_end:] = daily[drop_end:] * float(recovery_ratio)

    daily = np.clip(np.round(daily, 2), 0.0, None)
    cols = [f"{d.year}/{d.month}/{d.day}" for d in dates]
    row = pd.DataFrame([daily], columns=cols)
    row.insert(0, "CONS_NO", cons_no)
    return row


def build_sample_upload_csv(
    dataset: pd.DataFrame | None,
    split_df: pd.DataFrame | None = None,
    n: int = 5,
) -> bytes:
    """Build a wide-format sample CSV (without FLAG) for testing Batch Ranking and Meter Inspector uploads."""
    if dataset is None or dataset.empty:
        rows = [
            build_synthetic_meter_df(
                baseline_kwh=float(cfg["baseline_kwh"]),
                summer_boost=float(cfg["summer_boost"]),
                drop_days=int(cfg["drop_days"]),
                recovery_ratio=float(cfg["recovery_ratio"]),
                noise_pct=float(cfg["noise_pct"]),
                cons_no=f"SAMPLE_{idx:03d}_{name.upper().replace(' ', '_')}",
                seed=100 + idx,
            )
            for idx, (name, cfg) in enumerate(SIMULATION_PRESETS.items(), 1)
        ]
        return pd.concat(rows, ignore_index=True).to_csv(index=False).encode("utf-8")

    pool = dataset
    if split_df is not None and "split" in split_df.columns:
        val_ids = split_df.index[split_df["split"].eq("val") & split_df.get("active", True)]
        if len(val_ids) >= n:
            pool = dataset.loc[dataset.index.intersection(val_ids)]

    sample = pool.sample(n=min(n, len(pool)), random_state=42).reset_index()
    sample = sample.drop(columns=["FLAG"], errors="ignore")
    return sample.to_csv(index=False).encode("utf-8")
