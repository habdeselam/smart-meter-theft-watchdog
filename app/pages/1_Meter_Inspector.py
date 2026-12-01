import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

import pandas as pd
import streamlit as st

from app.charts import availability_chart, consumption_chart, monthly_chart, profile_chart
from app.ticket import build_inspection_ticket_pdf
from app.utils import (MIN_MEASURED_SHARE, cleaning_steps, feature_percentiles, longest_low_run, measured_days,
                       meter_quality, monthly_profile, observations, raw_readings, risk_level)
from src.features import build_features
from src.predict import predict
from src.preprocessing import clean, is_active

DATA_PATH = ROOT / "data" / "raw" / "data.csv"
FEATURES_PATH = ROOT / "data" / "processed" / "features.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
EXAMPLES = {
    "Capped spikes": "0387DD8A07E07FDA6271170F86AD9151",
    "Long low-use run": "369006719ADC2204345D5A156D19821D",
    "Steady meter": "D45916596D0D56B472CA147689FBE005",
    "No consumption": "01D6177B5D4FFE0CABA9EF17DAFC2B84",
}
LEVELS = {
    "Low": (":material/check_circle:", "green"),
    "Watchlist": (":material/warning:", "yellow"),
    "High": (":material/error:", "red"),
}
MIN_LOW_RUN_DAYS = 7
CARD_STYLE = "<style>[class*='st-key-card'] { background-color: #FFFFFF; }</style>"


@st.cache_resource(show_spinner="Loading the 42,372 meters of data.csv...")
def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH).set_index("CONS_NO")


@st.cache_resource(show_spinner="Loading the feature table of all meters...")
def load_reference() -> pd.DataFrame | None:
    if not (FEATURES_PATH.exists() and SPLIT_PATH.exists()):
        return None
    features = pd.read_csv(FEATURES_PATH, index_col="CONS_NO")
    active = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")["active"]
    return features[active.reindex(features.index, fill_value=False)]


@st.cache_data(show_spinner="Analysing the meter...")
def analyse(meter: pd.DataFrame) -> dict[str, object]:
    raw = raw_readings(meter).iloc[0]
    cleaned_days = clean(meter)
    cleaned = cleaned_days.iloc[0]
    low_run = longest_low_run(cleaned)
    return {
        "raw": raw,
        "cleaned": cleaned,
        "active": bool(is_active(cleaned_days).iloc[0]),
        "quality": meter_quality(raw, cleaned),
        "steps": cleaning_steps(raw, cleaned),
        "low run": low_run if low_run is not None and low_run["days"] >= MIN_LOW_RUN_DAYS else None,
        "monthly": monthly_profile(raw, cleaned),
        "features": build_features(cleaned_days).iloc[0],
    }


def card(name: str, height: str = "content"):
    return st.container(border=True, key=f"card-{name}", height=height)


def pick_example() -> None:
    if st.session_state["example"]:
        st.session_state["meter_id"] = EXAMPLES[st.session_state["example"]]


def meter_from_dataset() -> pd.DataFrame | None:
    if not DATA_PATH.exists():
        st.error(f"`{DATA_PATH.relative_to(ROOT)}` not found. Download the data first (README, Dataset).")
        return None
    meter_id = st.text_input("Meter ID", key="meter_id", placeholder="32-character CONS_NO").strip()
    st.pills("Examples", list(EXAMPLES), key="example", on_change=pick_example)
    if not meter_id:
        return None
    dataset = load_dataset()
    if meter_id not in dataset.index:
        st.error(f"No meter with ID `{meter_id}` in data.csv.")
        return None
    return dataset.loc[[meter_id]].copy().reset_index()


def meter_from_upload() -> pd.DataFrame | None:
    uploaded = st.file_uploader("CSV in the data.csv format", type="csv",
                                help="`CONS_NO`, optional `FLAG`, then one column per day named like 2014/1/1.")
    if uploaded is None:
        return None
    meters = pd.read_csv(uploaded)
    if "CONS_NO" not in meters.columns:
        st.error("The file has no `CONS_NO` column.")
        return None
    date_columns = meters.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    if date_columns.empty or pd.to_datetime(date_columns, format="%Y/%m/%d", errors="coerce").isna().any():
        st.error('Every column other than `CONS_NO` and `FLAG` must be a date like "2014/1/1".')
        return None
    meter_id = st.selectbox("Meter", meters["CONS_NO"]) if len(meters) > 1 else meters["CONS_NO"].iloc[0]
    return meters[meters["CONS_NO"].eq(meter_id)].reset_index(drop=True)


def sidebar() -> pd.DataFrame | None:
    with st.sidebar:
        st.markdown("### :material/bolt: Theft Watchdog")
        st.caption("Meter inspector")
        source = st.segmented_control("Meter source", ["Search", "Upload"], default="Search", required=True)
        meter = meter_from_dataset() if source == "Search" else meter_from_upload()
        st.divider()
        st.caption("**About the data** · SGCC smart meters · one kWh reading per day, 2014-01-01 to 2016-10-31 · 42,372 meters")
    return meter


def empty_state() -> None:
    with card("welcome"):
        st.markdown("#### Inspect one meter")
        st.markdown(
            "Search a meter ID or upload its readings in the sidebar, or start from an example. The page shows:\n"
            "- :material/verified: **its status**: theft risk once the model is connected, and whether it consumes at all\n"
            "- :material/show_chart: **its consumption over time**, with every value `clean()` filled clearly marked\n"
            "- :material/rule: **its data quality**: gaps, negative readings, capped spikes, and what `clean()` changed"
        )


def meter_period(meter: pd.DataFrame) -> str:
    dates = pd.to_datetime(meter.columns.drop(["CONS_NO", "FLAG"], errors="ignore"), format="%Y/%m/%d")
    return f"{dates.min():%Y-%m-%d} → {dates.max():%Y-%m-%d}"


def header(meter: pd.DataFrame, quality: dict) -> None:
    with card("header"):
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption("METER")
        left.markdown(f"### `{meter['CONS_NO'].iloc[0]}`")
        left.caption(f"{meter_period(meter)} · {quality['days']:,} calendar days")
        if "FLAG" in meter.columns and pd.notna(meter["FLAG"].iloc[0]):
            label = "theft" if meter["FLAG"].iloc[0] == 1 else "honest"
            right.badge(f"Dataset label: {label}", icon=":material/label:", color="gray",
                        help="The verified label stored in the file. Shown for checking only: the model never sees it.")


def risk_card(meter: pd.DataFrame, active: bool) -> float | None:
    with card("risk", height="stretch"):
        st.markdown("**Theft risk**")
        if not active:
            st.badge("Not scorable", icon=":material/block:", color="gray")
            st.caption("Every reading is 0 or missing after cleaning, so no model can tell this meter apart from other empty meters. Check it on site.")
            return None
        try:
            probability = float(predict(meter).iloc[0])
        except NotImplementedError:
            st.badge("Not connected", icon=":material/hourglass_empty:", color="gray")
            st.caption("Risk scoring connects on Day 8, when the winning model's `predict()` is written. No score is shown until then.")
            return None
        st.metric("Theft probability", f"{probability:.2f}")
        level = risk_level(probability)
        if level is None:
            st.caption("The Low / Watchlist / High cut-offs are set on Day 8 from the winning model's validation probabilities.")
        else:
            icon, color = LEVELS[level]
            st.badge(level, icon=icon, color=color)
        return probability


def activity_card(active: bool, quality: dict) -> None:
    with card("activity", height="stretch"):
        st.markdown("**Activity**")
        if active:
            st.badge("Consuming", icon=":material/bolt:", color="blue")
            st.caption(f"{quality['days'] - quality['zero days']:,} days above 0 kWh after cleaning.")
        else:
            st.badge("No consumption", icon=":material/power_off:", color="gray")
            st.caption("No reading above 0 kWh on any day.")


def coverage_card(quality: dict) -> None:
    with card("coverage", height="stretch"):
        st.markdown("**Measured days**")
        st.markdown(f"#### {quality['coverage']:.1%}")
        st.progress(quality["coverage"])
        st.caption(f"{quality['measured']:,} of {quality['days']:,} days have a real reading. The rest was filled by `clean()`.")


def consumption_section(analysis: dict) -> None:
    st.markdown("#### :material/show_chart: Consumption over time")
    with card("consumption"):
        st.plotly_chart(consumption_chart(analysis["raw"], analysis["cleaned"], analysis["low run"]), width="stretch", theme=None)
        notes = ["Grey bands: no real reading, filled by `clean()` (dotted line).", "Hover a capped spike for its raw value."]
        if analysis["low run"] is not None:
            notes.append("Orange band: the longest low-use run, detailed under Observations.")
        st.caption(" ".join(notes))


def monthly_section(analysis: dict) -> None:
    monthly = analysis["monthly"]
    st.markdown("#### :material/calendar_month: Month by month")
    left, right = st.columns(2)
    with left, card("monthly", height="stretch"):
        st.markdown("**Mean daily kWh, one line per year**")
        if monthly["year"].nunique() < 2:
            st.info("The readings cover a single year, so there is no other year to compare with.")
        else:
            st.plotly_chart(monthly_chart(monthly, MIN_MEASURED_SHARE), width="stretch", theme=None)
            st.caption(f"Compare a month with the same month of another year: that removes the summer peak. "
                       f"Hollow markers: months with less than {MIN_MEASURED_SHARE:.0%} real readings, mostly filled by `clean()`.")
    with right, card("availability", height="stretch"):
        st.markdown("**When the meter was reporting**")
        st.plotly_chart(availability_chart(monthly), width="stretch", theme=None)
        st.caption("Share of each month's days with a real reading. Grey: no real reading that month. Blank: outside the meter's calendar.")


def profile_section(analysis: dict, percentiles: pd.DataFrame | None, reference: pd.DataFrame | None) -> None:
    st.markdown("#### :material/compare_arrows: Compared with all meters")
    with card("profile"):
        if not analysis["active"]:
            st.info("Not available: this meter has no consumption, so its features are all 0 and say nothing about it.")
            return
        if percentiles is None:
            st.info("Not available: `data/processed/features.csv` and `split.csv` are missing. "
                    "Run `notebooks/03_feature_table.ipynb` once to build them.")
            return
        left, right = st.columns(2)
        with left:
            st.markdown("**Level & volatility** · `lvl_` features")
            st.plotly_chart(profile_chart(percentiles[percentiles["family"].eq("lvl")]), width="stretch", theme=None)
        with right:
            st.markdown("**Drop & recovery** · `drop_` features")
            st.plotly_chart(profile_chart(percentiles[percentiles["family"].eq("drop")]), width="stretch", theme=None)
        st.caption(f"Percentile of each of the 13 model features among the {len(reference):,} active meters of `features.csv` "
                   "(50 = a typical meter). Orange: at or beyond the 5th or 95th percentile. Descriptive only: an unusual "
                   "value is not a theft score. The risk comes from `predict()` after Day 8.")


def observations_section(notes: list[str]) -> None:
    st.markdown("#### :material/lightbulb: Observations")
    with card("observations"):
        if notes:
            st.markdown("\n".join(f"- {note}" for note in notes))
        else:
            st.markdown("Nothing stands out: no long gap, low-use run, year-over-year change of 20% or more, "
                        "capped spike or extreme feature.")
        st.caption("Facts measured on this meter by fixed rules (dates, counts, ratios, percentiles). "
                   "They describe the data; they don't judge the customer.")


def readings_section(meter_id: str, analysis: dict) -> None:
    raw, cleaned = analysis["raw"], analysis["cleaned"]
    status = pd.Series("measured", index=raw.index)
    status[measured_days(raw) & cleaned.lt(raw)] = "capped"
    status[raw.isna()] = "missing, filled"
    status[raw.lt(0)] = "negative, filled"
    readings = pd.DataFrame({"date": raw.index.date, "raw_kwh": raw.to_numpy(), "cleaned_kwh": cleaned.to_numpy(),
                             "status": status.to_numpy()})
    with st.expander(":material/table_view: Readings, raw and cleaned"):
        st.dataframe(readings, hide_index=True, width="stretch", height=320,
                     column_config={"raw_kwh": st.column_config.NumberColumn("Raw kWh", format="%.2f"),
                                    "cleaned_kwh": st.column_config.NumberColumn("Cleaned kWh", format="%.2f")})
        st.download_button(":material/download: Download as CSV", readings.to_csv(index=False),
                           file_name=f"{meter_id}_readings.csv", mime="text/csv")


def share(part: int, whole: int) -> str:
    return "<1%" if 0 < part / whole < 0.01 else f"{part / whole:.0%}"


def quality_tile(column, label: str, value: str, note: str, attention: bool) -> None:
    icon = ":orange[:material/error:]" if attention else ":gray[:material/check_circle:]"
    with column, card(f"tile-{label}"):
        st.metric(f"{icon} {label}", value)
        st.caption(note)


def quality_section(analysis: dict) -> None:
    quality = analysis["quality"]
    days, longest, first = quality["days"], quality["longest gap"], quality["first reading"]
    st.markdown("#### :material/rule: Data quality")
    tiles = list(st.columns(3)) + list(st.columns(3))
    quality_tile(tiles[0], "Missing readings", f"{quality['missing']:,}",
                 f"{share(quality['missing'], days)} of the calendar", quality["missing"] > 0)
    quality_tile(tiles[1], "Longest gap", (f"{longest[2]:,} days" if longest[2] > 1 else "1 day") if longest else "none",
                 f"{longest[0]:%Y-%m-%d} → {longest[1]:%Y-%m-%d}" if longest else "Every day has a real reading", longest is not None)
    quality_tile(tiles[2], "First reading", f"{first:%Y-%m-%d}" if first is not None else "none",
                 f"{quality['late days']:,} days after the calendar starts" if first is not None else "The meter never sent a real reading",
                 first is None or quality["late days"] > 0)
    quality_tile(tiles[3], "Negative readings", f"{quality['negative']:,}", "Impossible values, treated as gaps", quality["negative"] > 0)
    quality_tile(tiles[4], "Capped spikes", f"{quality['capped']:,}", "Readings above the meter's own cap", quality["capped"] > 0)
    quality_tile(tiles[5], "Zero days", f"{quality['zero days']:,}",
                 f"{share(quality['zero days'], days)} of the days after cleaning", quality["zero days"] > 0)

    with card("steps"):
        st.markdown("**What `clean()` changed**")
        st.dataframe(
            analysis["steps"], hide_index=True, width="stretch",
            column_config={
                "Days": st.column_config.NumberColumn(format="%d"),
                "Share of days": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
            },
        )
        st.caption("Each rule uses this meter's own readings only. Negative readings are also counted in the gap rows, "
                   "because `clean()` turns them into gaps first.")


st.set_page_config(page_title="Meter inspector", page_icon=":material/bolt:", layout="wide")
st.html(CARD_STYLE)
st.title("Meter inspector")
st.caption("One meter, end to end: its status, its consumption and the quality of its data.")

meter = sidebar()
if meter is None:
    empty_state()
else:
    analysis = analyse(meter)
    header(meter, analysis["quality"])
    status = st.columns([2, 1, 1])
    with status[0]:
        probability = risk_card(meter, analysis["active"])
    with status[1]:
        activity_card(analysis["active"], analysis["quality"])
    with status[2]:
        coverage_card(analysis["quality"])
    reference = load_reference()
    percentiles = feature_percentiles(analysis["features"], reference) if reference is not None and analysis["active"] else None
    consumption_section(analysis)
    monthly_section(analysis)
    quality_section(analysis)
    profile_section(analysis, percentiles, reference)
    notes = observations(analysis["raw"], analysis["cleaned"], analysis["quality"], analysis["low run"],
                         analysis["monthly"], percentiles)
    observations_section(notes)
    meter_id_str = str(meter["CONS_NO"].iloc[0])
    tier = risk_level(probability) if probability is not None else None
    pdf_bytes = build_inspection_ticket_pdf(meter_id_str, probability, tier, analysis, notes)
    st.download_button(
        "Download inspection ticket (PDF)",
        data=pdf_bytes,
        file_name=f"inspection_ticket_{meter_id_str[:12]}.pdf",
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
        key="download-inspection-ticket",
    )
    readings_section(meter_id_str, analysis)
