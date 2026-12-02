from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import app.utils as app_utils
from app.batch_utils import (
    audit_lift_chart,
    compute_audit_budget_curve,
    probability_distribution_chart,
    risk_tier_chart,
    score_batch,
    top_k_hits,
    validate_upload_df,
)
from app.utils import build_sample_upload_csv

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "raw" / "data.csv"
FEATURES_PATH = ROOT / "data" / "processed" / "features.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"


@st.cache_resource(show_spinner="Loading smart meter dataset...")
def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH).set_index("CONS_NO")


@st.cache_resource(show_spinner="Loading split metadata...")
def load_split() -> pd.DataFrame | None:
    if not SPLIT_PATH.exists():
        return None
    return pd.read_csv(SPLIT_PATH, index_col="CONS_NO")


@st.cache_resource(show_spinner="Loading reference feature table...")
def load_features() -> pd.DataFrame | None:
    if not FEATURES_PATH.exists():
        return None
    return pd.read_csv(FEATURES_PATH, index_col="CONS_NO")


@st.cache_data(show_spinner=False)
def sample_upload_bytes(has_data: bool) -> bytes:
    dataset = load_dataset() if has_data else None
    split_df = load_split() if has_data else None
    return build_sample_upload_csv(dataset, split_df, n=5)


def _select_dataset_batch(
    scope: str,
    dataset: pd.DataFrame,
    split_df: pd.DataFrame | None,
) -> tuple[pd.DataFrame, str]:
    if scope.startswith("Validation set") and split_df is not None:
        val_ids = split_df.index[split_df["split"].eq("val")]
        batch = dataset.loc[dataset.index.intersection(val_ids)].copy().reset_index()
        return batch, "Validation set (`val`)"
    if scope.startswith("Quick sample (500"):
        pool = dataset.loc[split_df.index[split_df["split"].ne("test")]] if split_df is not None else dataset
        batch = pool.sample(n=min(500, len(pool)), random_state=42).copy().reset_index()
        return batch, "Quick sample (500 meters)"
    if scope.startswith("Quick sample (2,000"):
        pool = dataset.loc[split_df.index[split_df["split"].ne("test")]] if split_df is not None else dataset
        batch = pool.sample(n=min(2000, len(pool)), random_state=42).copy().reset_index()
        return batch, "Quick sample (2,000 meters)"
    batch = dataset.copy().reset_index()
    return batch, "All meters (42,372 meters)"


def sidebar(split_df: pd.DataFrame | None) -> tuple[pd.DataFrame | None, str, int]:
    with st.sidebar:
        st.markdown("### :material/bolt: Theft Watchdog")
        st.caption("Batch ranking controls")
        source = st.segmented_control("Batch source", ["Dataset", "Upload"], default="Dataset", required=True)

        batch_df: pd.DataFrame | None = None
        batch_label = ""

        if source == "Dataset":
            if not DATA_PATH.exists():
                st.error(f"`{DATA_PATH.relative_to(ROOT)}` not found. Download the dataset first.", title="Dataset missing")
            else:
                if split_df is not None:
                    val_total = int(split_df["split"].eq("val").sum())
                    scopes = [
                        f"Validation set (val · {val_total:,} meters)",
                        "Quick sample (500 meters)",
                        "Quick sample (2,000 meters)",
                        "All meters (42,372 meters)",
                    ]
                else:
                    scopes = [
                        "Quick sample (500 meters)",
                        "Quick sample (2,000 meters)",
                        "All meters (42,372 meters)",
                    ]
                    st.info("Run `03_feature_table.ipynb` to enable the validation set scope.", title="Split file missing")
                scope = st.selectbox("Dataset scope", scopes, index=0)
                if scope.startswith("All meters"):
                    st.caption("Scoring all 42,372 meters takes ~30–60s on first run.")
                dataset = load_dataset()
                batch_df, batch_label = _select_dataset_batch(scope, dataset, split_df)
        else:
            st.download_button(
                "Download sample CSV (5 unseen meters)",
                data=sample_upload_bytes(DATA_PATH.exists()),
                file_name="sample_meters_upload.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                help="Wide-format CSV without FLAG labels, ready to upload here or in Meter inspector.",
            )
            uploaded = st.file_uploader(
                "Upload batch CSV",
                type="csv",
                help="Required columns: `CONS_NO`, optional `FLAG`, and daily readings named like `2014/1/1`.",
            )
            if uploaded is not None:
                raw_up = pd.read_csv(uploaded)
                err = validate_upload_df(raw_up)
                if err is not None:
                    st.error(err, title="Invalid CSV schema")
                else:
                    batch_df = raw_up
                    batch_label = f"Uploaded CSV ({uploaded.name})"

        top_k = st.slider("Inspection budget (top K meters)", min_value=10, max_value=500, value=100, step=10)
        st.caption("SGCC smart meters · 42,372 meters · daily kWh (2014–2016)")

    return batch_df, batch_label, top_k


def render_header(batch_label: str, total_rows: int, result: dict[str, object]) -> None:
    with st.container(border=True):
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption("Active batch")
        left.subheader(batch_label)
        left.caption(
            f"{total_rows:,} meters · {result['active_count']:,} consuming (scorable) · "
            f"{result['inactive_count']:,} all-zero (excluded)"
        )
        if result["has_labels"]:
            right.badge(
                "Labels present (check only)",
                icon=":material/label:",
                color="gray",
                help="Stored FLAG labels evaluate hit rates after scoring; the model never sees them.",
            )


def render_not_connected(result: dict[str, object]) -> None:
    table: pd.DataFrame = result["table"]  # type: ignore[assignment]
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Scoring status", "Disconnected", border=True, height="stretch")
    with c2:
        st.metric("Scorable meters", f"{result['active_count']:,}", delta=f"{result['inactive_count']:,} all-zero", delta_color="off", border=True, height="stretch")
    with c3:
        if result["has_labels"] and "FLAG" in table.columns:
            active_rows = table[table["activity"].eq("Consuming")]
            rate = float(active_rows["FLAG"].mean()) if not active_rows.empty else 0.0
            st.metric("Historical theft rate", f"{rate:.2%}", border=True, height="stretch")
        else:
            st.metric("Feature pipeline", "Ready", border=True, height="stretch")

    st.info("Implement `src/predict.py` to activate risk ranking.", title="Model not connected", icon=":material/hourglass_empty:")
    st.dataframe(table.head(200), hide_index=True, width="stretch", alt="Unranked active meters preview.")


@st.fragment
def render_queue_fragment(ranked_tbl: pd.DataFrame, k_eff: int, batch_label: str) -> None:
    st.subheader("Prioritized inspection queue", icon=":material/format_list_numbered:")
    with st.container(border=True):
        f1, f2, f3 = st.columns([2.2, 1, 1.3], vertical_alignment="bottom")
        search = f1.text_input("Search `CONS_NO`", placeholder="Filter meter ID...").strip()
        top_only = f2.toggle(f"Top {k_eff} only", value=True)
        include_inactive = f3.toggle("Include not-scorable meters", value=False)

        filtered = ranked_tbl.copy()
        if not include_inactive:
            filtered = filtered[filtered["activity"].eq("Consuming")]

        c_tiers, c_prob = st.columns([1.4, 1], vertical_alignment="center")
        if app_utils.RISK_CUTOFFS is not None:
            available_tiers = [t for t in ["High", "Watchlist", "Low", "Not scorable"] if t in filtered["risk_level"].unique()]
            if available_tiers:
                picked_tiers = c_tiers.pills("Risk tiers", available_tiers, selection_mode="multi", default=available_tiers)
                if picked_tiers:
                    filtered = filtered[filtered["risk_level"].isin(picked_tiers)]
        prob_range = c_prob.slider("Probability range", 0.0, 1.0, (0.0, 1.0), step=0.01)
        filtered = filtered[
            filtered["theft_probability"].isna()
            | filtered["theft_probability"].between(prob_range[0], prob_range[1])
        ]
        if search:
            filtered = filtered[filtered["CONS_NO"].str.contains(search, case=False, na=False)]
        if top_only:
            filtered = filtered.head(k_eff)

        if filtered.empty:
            st.info("No meters match the active filters. Widen the tier selection or probability range.", title="No matching meters", icon=":material/filter_alt_off:")
            return

        display_df = filtered.copy().reset_index(drop=True)
        display_df.insert(1, "inspect", ":material/troubleshoot: Inspect")
        display_df["risk_badge"] = [[str(lvl)] for lvl in display_df["risk_level"]]

        ordered_cols = ["rank", "inspect", "CONS_NO", "risk_badge", "theft_probability"]
        if "FLAG" in display_df.columns:
            ordered_cols.append("FLAG")
        for extra in ["lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"]:
            if extra in display_df.columns:
                ordered_cols.append(extra)
        display_df = display_df[ordered_cols]

        def _on_inspect_click() -> None:
            click = st.session_state.get("batch_queue_inspect")
            if click is not None:
                row_idx = int(click.row)
                if 0 <= row_idx < len(display_df):
                    st.session_state["_goto_inspector"] = str(display_df.iloc[row_idx]["CONS_NO"])

        st.dataframe(
            display_df,
            hide_index=True,
            width="stretch",
            height=430,
            alt="Prioritized smart meter inspection queue sorted by theft probability.",
            column_config={
                "rank": st.column_config.NumberColumn("Rank", format="%d", width="small", pinned=True),
                "inspect": st.column_config.ButtonColumn(
                    "Action",
                    width="small",
                    pinned=True,
                    type="tertiary",
                    on_click=_on_inspect_click,
                    key="batch_queue_inspect",
                    help="Open this meter directly in Meter inspector.",
                ),
                "CONS_NO": st.column_config.TextColumn("Meter ID", pinned=True),
                "risk_badge": st.column_config.MultiselectColumn(
                    "Risk tier",
                    options=["High", "Watchlist", "Low", "Not scorable"],
                    color=["red", "orange", "green", "gray"],
                    width="small",
                ),
                "theft_probability": st.column_config.ProgressColumn(
                    "Theft probability",
                    min_value=0.0,
                    max_value=1.0,
                    format="%.4f",
                ),
                "FLAG": st.column_config.NumberColumn("Dataset label", format="%d"),
                "lvl_mean": st.column_config.NumberColumn("Mean kWh", format="%.2f"),
                "lvl_std": st.column_config.NumberColumn("Std kWh", format="%.2f"),
                "drop_longest_low_run": st.column_config.NumberColumn("Longest low run (d)", format="%.0f"),
                "drop_recovery_index": st.column_config.NumberColumn("Recovery index", format="%.2f"),
            },
        )
        if st.session_state.get("_goto_inspector"):
            st.rerun(scope="app")

        slug = batch_label.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("`", "")
        act_left, act_right = st.columns([1.2, 2], vertical_alignment="center")
        act_left.download_button(
            "Download prioritized CSV",
            filtered.to_csv(index=False),
            file_name=f"batch_ranking_{slug}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
        )
        act_right.caption(f"Showing **{len(filtered):,}** meters. Click **Inspect** on any row to audit it end to end.")


def render_connected(result: dict[str, object], top_k: int, batch_label: str) -> None:
    ranked_tbl: pd.DataFrame = result["table"]  # type: ignore[assignment]
    metrics: dict | None = result["metrics"]  # type: ignore[assignment]
    active_tbl = ranked_tbl[ranked_tbl["activity"].eq("Consuming")].copy()

    k_eff = min(int(top_k), len(active_tbl))
    top_k_cutoff = float(active_tbl["theft_probability"].iloc[k_eff - 1]) if k_eff > 0 else None

    curve_df = None
    if metrics is not None and not active_tbl.empty:
        curve_df = compute_audit_budget_curve(active_tbl["FLAG"].to_numpy(), active_tbl["theft_probability"].to_numpy())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        if metrics is not None:
            lift = metrics["top100_rate"] / metrics["base_rate"] if metrics["base_rate"] > 0 else 0.0
            spark = curve_df["hit_rate"].tolist() if curve_df is not None else None
            st.metric(
                f"Top-{metrics['top100_k']} hit rate",
                f"{metrics['top100_rate']:.1%}",
                delta=f"{lift:.1f}x lift ({metrics['top100_count']}/{metrics['top100_k']})",
                delta_color="normal",
                chart_data=spark,
                chart_type="line",
                border=True,
                height="stretch",
            )
        else:
            k100 = min(100, len(active_tbl))
            mean_p = float(active_tbl["theft_probability"].head(k100).mean()) if k100 > 0 else 0.0
            st.metric(f"Top-{k100} mean risk", f"{mean_p:.2%}", delta="Unlabelled batch", delta_color="off", border=True, height="stretch")

    with k2:
        if metrics is not None and k_eff > 0:
            hits_k, rate_k = top_k_hits(active_tbl["FLAG"].to_numpy(), active_tbl["theft_probability"].to_numpy(), k_eff)
            expected_rand = k_eff * metrics["base_rate"]
            st.metric(
                f"Budget K={k_eff} hit rate",
                f"{rate_k:.1%}",
                delta=f"{hits_k} vs {expected_rand:.0f} rand",
                delta_color="normal",
                border=True,
                height="stretch",
            )
        else:
            flagged = int(active_tbl["risk_level"].isin(["High", "Watchlist"]).sum())
            st.metric(
                f"Budget K={k_eff} cutoff",
                f"{top_k_cutoff:.4f}" if top_k_cutoff is not None else "—",
                delta=f"{flagged:,} flagged",
                delta_color="off",
                border=True,
                height="stretch",
            )

    with k3:
        if metrics is not None:
            st.metric(
                "Batch PR-AUC",
                f"{metrics['pr_auc']:.4f}",
                delta=f"ROC {metrics['roc_auc']:.3f}",
                delta_color="off",
                help=f"Random baseline PR-AUC = {metrics['base_rate']:.4f}",
                border=True,
                height="stretch",
            )
        else:
            high_cnt = int(active_tbl["risk_level"].eq("High").sum())
            watch_cnt = int(active_tbl["risk_level"].eq("Watchlist").sum())
            st.metric("High / Watchlist", f"{high_cnt:,} / {watch_cnt:,}", delta="Val cutoffs", delta_color="off", border=True, height="stretch")

    with k4:
        st.metric(
            "Scorable meters",
            f"{result['active_count']:,}",
            delta=f"{result['inactive_count']:,} all-zero",
            delta_color="off",
            border=True,
            height="stretch",
        )

    c_left, c_right = st.columns(2)
    with c_left, st.container(border=True, height="stretch"):
        st.markdown("**Predicted theft probability distribution**")
        st.plotly_chart(
            probability_distribution_chart(
                active_tbl["theft_probability"],
                top_k_cutoff=top_k_cutoff,
                risk_cutoffs=app_utils.RISK_CUTOFFS,
            ),
            width="stretch",
            theme=None,
            alt="Histogram of predicted theft probabilities with Watchlist, High, and Top-K cutoff markers.",
        )
        st.caption("Active meters only. Vertical markers show Watchlist (0.145), High (0.172), and your Top-K cutoff.")

    with c_right, st.container(border=True, height="stretch"):
        if curve_df is not None and metrics is not None:
            tab_lift, tab_tiers = st.tabs(["Audit lift", "Risk tiers"])
            with tab_lift:
                st.plotly_chart(
                    audit_lift_chart(curve_df, metrics["base_rate"]),
                    width="stretch",
                    theme=None,
                    alt="Line chart showing thief hit rate across inspection budgets K compared to random checks.",
                )
            with tab_tiers:
                st.plotly_chart(
                    risk_tier_chart(ranked_tbl),
                    width="stretch",
                    theme=None,
                    alt="Horizontal bar chart counting meters across High, Watchlist, Low, and Not scorable tiers.",
                )
        else:
            st.markdown("**Risk tier breakdown**")
            st.plotly_chart(
                risk_tier_chart(ranked_tbl),
                width="stretch",
                theme=None,
                alt="Horizontal bar chart counting meters across High, Watchlist, Low, and Not scorable tiers.",
            )
            st.caption("Counts across High, Watchlist, Low, and Not scorable meters.")

    render_queue_fragment(ranked_tbl, k_eff, batch_label)


st.title("Batch ranking", icon=":material/format_list_numbered:")
st.caption("Prioritize field inspections across a dataset batch or an uploaded CSV.")

split_df = load_split()
features_ref = load_features()
batch_df, batch_label, top_k = sidebar(split_df)

if batch_df is None:
    with st.container(border=True):
        st.subheader("Upload a CSV batch or choose a dataset scope")
        st.markdown(
            "Select a scope in the sidebar (defaulting to the `val` split so `test` stays protected) "
            "or download the 5-meter sample CSV and upload it to test unseen batch scoring."
        )
else:
    active_mask = split_df["active"] if (split_df is not None and batch_label != "" and not batch_label.startswith("Uploaded")) else None
    result = score_batch(batch_df, active_mask=active_mask, features_ref=features_ref)
    render_header(batch_label, len(batch_df), result)
    if not result["connected"]:
        render_not_connected(result)
    else:
        render_connected(result, top_k, batch_label)
