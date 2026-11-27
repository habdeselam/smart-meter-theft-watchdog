import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

import pandas as pd
import streamlit as st

from app.utils import consumption_chart, meter_quality, raw_readings, risk_level
from src.predict import predict
from src.preprocessing import clean, is_active

DATA_PATH = ROOT / "data" / "raw" / "data.csv"


@st.cache_resource(show_spinner="Loading the 42,372 meters of data.csv...")
def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH).set_index("CONS_NO")


def meter_from_dataset() -> pd.DataFrame | None:
    if not DATA_PATH.exists():
        st.error(f"`{DATA_PATH.relative_to(ROOT)}` not found. Download the data first (README, Dataset).")
        return None
    meter_id = st.text_input("Meter ID (`CONS_NO`)", placeholder="e.g. 0387DD8A07E07FDA6271170F86AD9151").strip()
    if not meter_id:
        return None
    dataset = load_dataset()
    if meter_id not in dataset.index:
        st.error(f"No meter with ID `{meter_id}` in data.csv.")
        return None
    return dataset.loc[[meter_id]].copy().reset_index()


def meter_from_upload() -> pd.DataFrame | None:
    uploaded = st.file_uploader("CSV in the data.csv format (`CONS_NO`, optional `FLAG`, one column per day)", type="csv")
    if uploaded is None:
        return None
    meters = pd.read_csv(uploaded)
    if "CONS_NO" not in meters.columns:
        st.error("The file has no `CONS_NO` column.")
        return None
    date_columns = meters.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    if pd.to_datetime(date_columns, format="%Y/%m/%d", errors="coerce").isna().any():
        st.error('Every column other than `CONS_NO` and `FLAG` must be a date like "2014/1/1".')
        return None
    meter_id = st.selectbox("Meter", meters["CONS_NO"]) if len(meters) > 1 else meters["CONS_NO"].iloc[0]
    return meters[meters["CONS_NO"].eq(meter_id)]


def show_risk(meter: pd.DataFrame) -> None:
    try:
        probability = float(predict(meter).iloc[0])
    except NotImplementedError:
        st.info("Risk level not available yet: `predict()` is written on Day 8 by the owner of the winning model.")
        return
    level = risk_level(probability)
    st.metric("Theft probability", f"{probability:.2f}")
    if level is None:
        st.caption("Low / Watchlist / High cut-offs are set on Day 8 from the winning model's validation probabilities.")
    else:
        st.metric("Risk level", level)


st.set_page_config(page_title="Meter inspector", layout="wide")
st.title("Meter inspector")
st.caption("Search one meter or upload its readings: see its theft risk and its daily consumption, raw and after cleaning.")

source = st.radio("Meter source", ["Search data.csv", "Upload a CSV"], horizontal=True)
meter = meter_from_dataset() if source == "Search data.csv" else meter_from_upload()

if meter is not None:
    meter_id = meter["CONS_NO"].iloc[0]
    raw = raw_readings(meter).iloc[0]
    cleaned_days = clean(meter)
    cleaned = cleaned_days.iloc[0]
    quality = meter_quality(raw, cleaned)

    st.subheader(f"Meter `{meter_id}`")
    if "FLAG" in meter.columns and pd.notna(meter["FLAG"].iloc[0]):
        st.caption(f"Label in the file: {'theft' if meter['FLAG'].iloc[0] == 1 else 'honest'} (shown for checking only, never used by the model)")

    if not is_active(cleaned_days).iloc[0]:
        st.warning("No consumption recorded: every reading is 0 or missing after cleaning. This meter can't be scored, so it should be checked on site.")
    else:
        show_risk(meter)

    first = quality["first reading"]
    columns = st.columns(5)
    columns[0].metric("Missing readings", f"{quality['missing']} / {quality['days']}")
    columns[1].metric("Negative readings", quality["negative"])
    columns[2].metric("Capped spikes", quality["capped"])
    columns[3].metric("Zero days", quality["zero days"])
    columns[4].metric("First reading", first.strftime("%Y-%m-%d") if first is not None else "none")

    st.plotly_chart(consumption_chart(raw, cleaned), width="stretch")
    st.caption("Grey: raw readings, gaps left empty. Blue: after clean() (gaps filled, negatives removed, spikes capped). Red x: capped spikes, hover for the raw value.")
