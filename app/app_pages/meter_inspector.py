from pathlib import Path

import pandas as pd
import streamlit as st

from app.charts import availability_chart, consumption_chart, monthly_chart, profile_chart, risk_gauge_chart
from app.ticket import build_inspection_ticket_pdf
from app.utils import (
    MIN_MEASURED_SHARE,
    RISK_CUTOFFS,
    SIMULATION_PRESETS,
    build_sample_upload_csv,
    build_synthetic_meter_df,
    cleaning_steps,
    feature_percentiles,
    longest_low_run,
    measured_days,
    meter_quality,
    monthly_profile,
    observations,
    raw_readings,
    risk_level,
)
from src.features import build_features
from src.predict import predict
from src.preprocessing import clean, is_active

ROOT = Path(__file__).resolve().parents[2]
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
    "Watchlist": (":material/warning:", "orange"),
    "High": (":material/error:", "red"),
}
MIN_LOW_RUN_DAYS = 7


@st.cache_resource(show_spinner="Loading smart meter dataset...")
def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH).set_index("CONS_NO")


@st.cache_resource(show_spinner="Loading reference feature table...")
def load_reference() -> pd.DataFrame | None:
    if not (FEATURES_PATH.exists() and SPLIT_PATH.exists()):
        return None
    features = pd.read_csv(FEATURES_PATH, index_col="CONS_NO")
    active = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")["active"]
    return features[active.reindex(features.index, fill_value=False)]


@st.cache_data(show_spinner=False)
def sample_single_csv_bytes(has_data: bool) -> bytes:
    dataset = load_dataset() if has_data else None
    return build_sample_upload_csv(dataset, None, n=3)


@st.cache_data(show_spinner="Analyzing meter...")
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


def pick_example() -> None:
    if st.session_state.get("example"):
        st.session_state["meter_id"] = EXAMPLES[st.session_state["example"]]


def _apply_sim_preset() -> None:
    preset_name = st.session_state.get("sim_preset")
    if preset_name in SIMULATION_PRESETS:
        cfg = SIMULATION_PRESETS[preset_name]
        st.session_state["sim_baseline"] = float(cfg["baseline_kwh"])
        st.session_state["sim_summer"] = float(cfg["summer_boost"])
        st.session_state["sim_drop_days"] = int(cfg["drop_days"])
        st.session_state["sim_recovery"] = int(round(float(cfg["recovery_ratio"]) * 100))
        st.session_state["sim_noise"] = int(round(float(cfg["noise_pct"]) * 100))


def _ensure_sim_defaults() -> None:
    if "sim_baseline" not in st.session_state:
        _apply_sim_preset()


def meter_from_dataset() -> tuple[pd.DataFrame | None, str]:
    if not DATA_PATH.exists():
        st.error(f"`{DATA_PATH.relative_to(ROOT)}` not found. Download the dataset first.", title="Dataset missing")
        return None, "dataset"
    meter_id = st.text_input("Meter ID", key="meter_id", placeholder="32-character CONS_NO").strip()
    st.pills("Examples", list(EXAMPLES), key="example", on_change=pick_example)
    if not meter_id:
        return None, "dataset"
    dataset = load_dataset()
    if meter_id not in dataset.index:
        st.error(f"No meter with ID `{meter_id}` in `data.csv`.", title="Meter not found")
        return None, "dataset"
    return dataset.loc[[meter_id]].copy().reset_index(), "dataset"


def meter_from_upload() -> tuple[pd.DataFrame | None, str]:
    st.download_button(
        "Download sample CSV (3 unseen meters)",
        data=sample_single_csv_bytes(DATA_PATH.exists()),
        file_name="sample_meter_upload.csv",
        mime="text/csv",
        icon=":material/download:",
        width="stretch",
        help="Wide-format CSV without FLAG labels, ready to upload.",
    )
    uploaded = st.file_uploader(
        "Upload meter CSV",
        type="csv",
        help="`CONS_NO`, optional `FLAG`, then one column per day named like `2014/1/1`.",
    )
    if uploaded is None:
        return None, "upload"
    meters = pd.read_csv(uploaded)
    if "CONS_NO" not in meters.columns:
        st.error("The uploaded file has no `CONS_NO` column.", title="Invalid CSV schema")
        return None, "upload"
    date_columns = meters.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    if date_columns.empty or pd.to_datetime(date_columns, format="%Y/%m/%d", errors="coerce").isna().any():
        st.error('Every column other than `CONS_NO` and `FLAG` must be a date like "2014/1/1".', title="Invalid date columns")
        return None, "upload"
    meter_id = st.selectbox("Select meter", meters["CONS_NO"]) if len(meters) > 1 else meters["CONS_NO"].iloc[0]
    return meters[meters["CONS_NO"].eq(meter_id)].reset_index(drop=True), "upload"


def meter_from_simulator() -> tuple[pd.DataFrame, str]:
    _ensure_sim_defaults()
    preset = st.pills(
        "Scenario preset",
        list(SIMULATION_PRESETS),
        key="sim_preset",
        on_change=_apply_sim_preset,
    )
    if preset in SIMULATION_PRESETS:
        st.caption(str(SIMULATION_PRESETS[preset]["description"]))
    baseline = st.slider("Baseline daily usage (kWh)", 0.0, 30.0, step=0.5, key="sim_baseline")
    summer = st.slider("Summer / winter factor", 0.8, 2.2, step=0.05, key="sim_summer")
    drop_days = st.slider("Low-use drop length (days)", 0, 360, step=5, key="sim_drop_days")
    recovery_pct = st.slider("Post-drop recovery (%)", 0, 200, step=5, key="sim_recovery")
    noise_pct = st.slider("Day-to-day volatility (%)", 5, 65, step=5, key="sim_noise")
    slug = (preset or "CUSTOM").upper().replace(" ", "_")
    df = build_synthetic_meter_df(
        baseline_kwh=baseline,
        summer_boost=summer,
        drop_days=drop_days,
        recovery_ratio=recovery_pct / 100.0,
        noise_pct=noise_pct / 100.0,
        cons_no=f"SIM_{slug}",
        seed=42,
    )
    return df, "simulate"


def sidebar() -> tuple[pd.DataFrame | None, str]:
    with st.sidebar:
        st.markdown("### :material/bolt: Theft Watchdog")
        st.caption("Single-meter forensic audit")
        if st.session_state.get("nav_back_to_batch"):
            if st.button("Back to batch ranking", icon=":material/arrow_back:", width="stretch"):
                st.session_state["nav_back_to_batch"] = False
                st.switch_page("app_pages/batch_ranking.py")
        source = st.segmented_control(
            "Meter source",
            ["Search", "Upload", "Simulate"],
            key="meter_source",
            required=True,
        )
        if source == "Search":
            meter, mode = meter_from_dataset()
        elif source == "Upload":
            meter, mode = meter_from_upload()
        else:
            meter, mode = meter_from_simulator()
        st.caption("SGCC smart meters · 42,372 meters · daily kWh (2014–2016)")
    return meter, mode


def empty_state() -> None:
    with st.container(border=True):
        st.subheader("Inspect or simulate a smart meter")
        st.markdown(
            "Search a `CONS_NO` in the sidebar, upload a wide-format CSV, or switch to **Simulate** to test a brand-new unseen consumption profile live."
        )
        c1, c2, _ = st.columns([1, 1, 1.5])
        if c1.button("Try an example meter", icon=":material/bolt:", type="primary", width="stretch"):
            st.session_state["meter_source"] = "Search"
            st.session_state["example"] = "Long low-use run"
            st.session_state["meter_id"] = EXAMPLES["Long low-use run"]
            st.rerun()
        if c2.button("Simulate a new meter", icon=":material/tune:", width="stretch"):
            st.session_state["meter_source"] = "Simulate"
            st.rerun()


def meter_period(meter: pd.DataFrame) -> str:
    dates = pd.to_datetime(meter.columns.drop(["CONS_NO", "FLAG"], errors="ignore"), format="%Y/%m/%d")
    return f"{dates.min():%Y-%m-%d} → {dates.max():%Y-%m-%d}"


def header(meter: pd.DataFrame, quality: dict, mode: str, pdf_bytes: bytes, meter_id_str: str) -> None:
    with st.container(border=True):
        left, mid, right = st.columns([2.3, 1.2, 1.3], vertical_alignment="center")
        left.caption("METER")
        left.markdown(f"### `{meter_id_str}`")
        left.caption(f"{meter_period(meter)} · {quality['days']:,} calendar days")
        with mid:
            if mode == "simulate":
                st.badge(
                    "Simulated meter",
                    icon=":material/science:",
                    color="blue",
                    help="Synthetic profile scored live through clean() -> build_features() -> predict().",
                )
            elif "FLAG" in meter.columns and pd.notna(meter["FLAG"].iloc[0]):
                is_thief = int(meter["FLAG"].iloc[0]) == 1
                st.badge(
                    f"Label: {'theft' if is_thief else 'honest'}",
                    icon=":material/label:",
                    color="red" if is_thief else "gray",
                    help="Verified field label stored in the file for reference only; predict() never sees it.",
                )
            else:
                st.badge("Unlabelled upload", icon=":material/upload_file:", color="gray")
        with right:
            st.download_button(
                "Ticket (PDF)",
                data=pdf_bytes,
                file_name=f"inspection_ticket_{meter_id_str[:16]}.pdf",
                mime="application/pdf",
                icon=":material/picture_as_pdf:",
                type="primary",
                width="stretch",
                help="Download one-page A4 field inspection ticket (PDF).",
                key="download-inspection-ticket-top",
            )


def compute_risk(meter: pd.DataFrame, active: bool) -> tuple[float | None, str]:
    if not active:
        return None, "inactive"
    try:
        return float(predict(meter).iloc[0]), "scored"
    except NotImplementedError:
        return None, "disconnected"


def render_status_row(probability: float | None, risk_state: str, active: bool, quality: dict) -> None:
    c1, c2, c3 = st.columns([1.8, 1, 1])
    with c1, st.container(border=True, height="stretch"):
        st.markdown("**Theft risk**")
        if risk_state == "inactive":
            st.badge("Not scorable", icon=":material/block:", color="gray")
            st.caption("Every reading is 0 or missing after cleaning. Inspect meter hardware on site.")
        elif risk_state == "disconnected" or probability is None:
            st.badge("Model disconnected", icon=":material/hourglass_empty:", color="gray")
            st.caption("Implement `src/predict.py` to activate scoring.")
        else:
            top_l, top_r = st.columns([1.1, 1], vertical_alignment="center")
            top_l.metric("Theft probability", f"{probability:.1%}", delta=f"p = {probability:.4f}", delta_color="off")
            level = risk_level(probability)
            if level is not None:
                icon, color = LEVELS[level]
                with top_r:
                    st.badge(level, icon=icon, color=color)
                    if RISK_CUTOFFS is not None:
                        st.caption(f"Watch >= {RISK_CUTOFFS['Watchlist']:.1%} · High >= {RISK_CUTOFFS['High']:.1%}")
            if RISK_CUTOFFS is not None:
                st.plotly_chart(
                    risk_gauge_chart(probability, RISK_CUTOFFS),
                    width="stretch",
                    theme=None,
                    alt=(
                        f"Risk gauge showing score {probability:.1%} against "
                        f"Watchlist ({RISK_CUTOFFS['Watchlist']:.1%}) and High ({RISK_CUTOFFS['High']:.1%}) cutoffs."
                    ),
                )

    with c2, st.container(border=True, height="stretch"):
        st.markdown("**Activity**")
        if active:
            st.badge("Consuming", icon=":material/bolt:", color="blue")
            st.metric("Active days", f"{quality['days'] - quality['zero days']:,}", delta=f"{quality['zero days']:,} zero d", delta_color="off")
        else:
            st.badge("No consumption", icon=":material/power_off:", color="gray")
            st.caption("No reading above 0 kWh on any day after cleaning.")

    with c3, st.container(border=True, height="stretch"):
        st.markdown("**Measured coverage**")
        st.metric("Real readings", f"{quality['coverage']:.1%}", delta=f"{quality['measured']:,}/{quality['days']:,} d", delta_color="off")
        st.progress(quality["coverage"])


def share(part: int, whole: int) -> str:
    return "<1%" if 0 < part / whole < 0.01 else f"{part / whole:.0%}"


def quality_tile(column, label: str, value: str, note: str, attention: bool) -> None:
    icon = ":orange[:material/error:]" if attention else ":green[:material/check_circle:]"
    with column, st.container(border=True, height="stretch"):
        st.metric(f"{icon} {label}", value)
        st.caption(note)


st.title("Meter inspector", icon=":material/troubleshoot:")
st.caption("Forensic audit of one meter: calibrated risk, daily consumption, seasonality, and data quality.")

meter, mode = sidebar()
if meter is None:
    empty_state()
else:
    analysis = analyse(meter)
    meter_id_str = str(meter["CONS_NO"].iloc[0])
    probability, risk_state = compute_risk(meter, analysis["active"])

    reference = load_reference()
    percentiles = (
        feature_percentiles(analysis["features"], reference)
        if reference is not None and analysis["active"]
        else None
    )
    notes = observations(
        analysis["raw"],
        analysis["cleaned"],
        analysis["quality"],
        analysis["low run"],
        analysis["monthly"],
        percentiles,
    )
    tier = risk_level(probability) if probability is not None else None
    pdf_bytes = build_inspection_ticket_pdf(meter_id_str, probability, tier, analysis, notes)

    header(meter, analysis["quality"], mode, pdf_bytes, meter_id_str)
    render_status_row(probability, risk_state, analysis["active"], analysis["quality"])

    tab_overview, tab_season, tab_features, tab_quality = st.tabs([
        ":material/show_chart: Consumption & alerts",
        ":material/calendar_month: Seasonality & reporting",
        ":material/compare_arrows: Feature profile (13)",
        ":material/rule: Data quality & raw data",
    ])

    with tab_overview:
        with st.container(border=True):
            st.markdown("**Daily consumption & audit markers**")
            st.plotly_chart(
                consumption_chart(analysis["raw"], analysis["cleaned"], analysis["low run"]),
                width="stretch",
                theme=None,
                alt="Daily kWh consumption series distinguishing measured days, interpolated gaps, 30-day trend, capped spikes, and low-use streaks.",
            )
            chart_notes = ["Grey bands: missing/negative days filled by `clean()` (dotted line).", "Hover an orange × for the raw spike value."]
            if analysis["low run"] is not None:
                chart_notes.append("Amber band: longest low-use run (`< 25%` of 75th-percentile baseline).")
            st.caption(" ".join(chart_notes))

        with st.container(border=True):
            st.markdown("**Automated signal notes**")
            if notes:
                st.markdown("\n".join(f"- {note}" for note in notes))
            else:
                st.markdown(
                    "Nothing stands out: no long gap, low-use run, year-over-year change of 20% or more, "
                    "capped spike, or extreme feature percentile."
                )
            st.caption("Rule-based descriptive facts only; the theft score comes from `src/predict.py`.")

    with tab_season:
        monthly = analysis["monthly"]
        left, right = st.columns(2)
        with left, st.container(border=True, height="stretch"):
            st.markdown("**Mean daily kWh, one line per year**")
            if monthly["year"].nunique() < 2:
                st.info("Readings cover a single year, so no cross-year comparison is available.", title="Single-year history")
            else:
                st.plotly_chart(
                    monthly_chart(monthly, MIN_MEASURED_SHARE),
                    width="stretch",
                    theme=None,
                    alt="Monthly mean daily kWh lines per year for same-month year-over-year comparison.",
                )
                st.caption(
                    f"Same-month cross-year comparison cancels summer cooling peaks. "
                    f"Hollow markers have under {MIN_MEASURED_SHARE:.0%} real readings."
                )
        with right, st.container(border=True, height="stretch"):
            st.markdown("**Monthly reporting coverage**")
            st.plotly_chart(
                availability_chart(monthly),
                width="stretch",
                theme=None,
                alt="Calendar heatmap showing the share of days with real readings in each month and year.",
            )
            st.caption("Share of days with a real reading per month.")

    with tab_features:
        with st.container(border=True):
            if not analysis["active"]:
                st.info("This meter has zero consumption after cleaning, so its 13 features are all zero.", title="Inactive meter")
            elif percentiles is None:
                st.info("Run `notebooks/03_feature_table.ipynb` to build `features.csv` and `split.csv`.", title="Reference table missing")
            else:
                left, right = st.columns(2)
                with left:
                    st.markdown("**Level & volatility** (`lvl_` features)")
                    st.plotly_chart(
                        profile_chart(percentiles[percentiles["family"].eq("lvl")]),
                        width="stretch",
                        theme=None,
                        alt="Dot plot of level and volatility feature percentiles against active meters.",
                    )
                with right:
                    st.markdown("**Drop & recovery** (`drop_` features)")
                    st.plotly_chart(
                        profile_chart(percentiles[percentiles["family"].eq("drop")]),
                        width="stretch",
                        theme=None,
                        alt="Dot plot of drop, recovery, and seasonality feature percentiles against active meters.",
                    )
                st.caption(
                    f"Percentiles across {len(reference):,} active meters (50 = median). "
                    "Amber dots mark extremes at or beyond the 5th / 95th percentile."
                )

    with tab_quality:
        quality = analysis["quality"]
        days, longest, first = quality["days"], quality["longest gap"], quality["first reading"]
        tiles = list(st.columns(3)) + list(st.columns(3))
        quality_tile(tiles[0], "Missing readings", f"{quality['missing']:,}", f"{share(quality['missing'], days)} of calendar", quality["missing"] > 0)
        quality_tile(
            tiles[1],
            "Longest gap",
            (f"{longest[2]:,} days" if longest[2] > 1 else "1 day") if longest else "None",
            f"{longest[0]:%Y-%m-%d} → {longest[1]:%Y-%m-%d}" if longest else "Every day measured",
            longest is not None,
        )
        quality_tile(
            tiles[2],
            "First reading",
            f"{first:%Y-%m-%d}" if first is not None else "None",
            f"{quality['late days']:,} days after calendar start" if first is not None else "Never reported",
            first is None or quality["late days"] > 0,
        )
        quality_tile(tiles[3], "Negative readings", f"{quality['negative']:,}", "Treated as gaps before capping", quality["negative"] > 0)
        quality_tile(tiles[4], "Capped spikes", f"{quality['capped']:,}", "Readings above robust cap", quality["capped"] > 0)
        quality_tile(tiles[5], "Zero days", f"{quality['zero days']:,}", f"{share(quality['zero days'], days)} after cleaning", quality["zero days"] > 0)

        with st.container(border=True):
            st.markdown("**What `clean()` changed**")
            st.dataframe(
                analysis["steps"],
                hide_index=True,
                width="stretch",
                alt="Per-rule summary of days modified by clean() for this meter.",
                column_config={
                    "Days": st.column_config.NumberColumn(format="%d"),
                    "Share of days": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
                },
            )

        raw, cleaned = analysis["raw"], analysis["cleaned"]
        status = pd.Series("measured", index=raw.index)
        status[measured_days(raw) & cleaned.lt(raw)] = "capped"
        status[raw.isna()] = "missing, filled"
        status[raw.lt(0)] = "negative, filled"
        readings = pd.DataFrame({
            "date": raw.index.date,
            "raw_kwh": raw.to_numpy(),
            "cleaned_kwh": cleaned.to_numpy(),
            "status": status.to_numpy(),
        })
        with st.container(border=True):
            st.markdown("**Raw and cleaned daily readings**")
            st.dataframe(
                readings,
                hide_index=True,
                width="stretch",
                height=320,
                alt="Daily raw and cleaned kWh readings for this meter.",
                column_config={
                    "raw_kwh": st.column_config.NumberColumn("Raw kWh", format="%.2f"),
                    "cleaned_kwh": st.column_config.NumberColumn("Cleaned kWh", format="%.2f"),
                },
            )
            dl1, dl2, _ = st.columns([1, 1, 1.4])
            dl1.download_button(
                "Download readings (CSV)",
                readings.to_csv(index=False),
                file_name=f"{meter_id_str}_readings.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
            )
            dl2.download_button(
                "Download raw upload format",
                meter.drop(columns=["FLAG"], errors="ignore").to_csv(index=False),
                file_name=f"{meter_id_str}_upload_format.csv",
                mime="text/csv",
                icon=":material/upload_file:",
                width="stretch",
                help="Wide-format CSV compatible with Batch ranking and Meter inspector uploads.",
            )
