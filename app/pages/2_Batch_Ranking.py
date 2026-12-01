import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))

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

DATA_PATH = ROOT / "data" / "raw" / "data.csv"
FEATURES_PATH = ROOT / "data" / "processed" / "features.csv"
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
CARD_STYLE = "<style>[class*='st-key-card'] { background-color: #FFFFFF; }</style>"

LEVELS = {
    "Low": (":material/check_circle:", "green"),
    "Watchlist": (":material/warning:", "yellow"),
    "High": (":material/error:", "red"),
}


def card(name: str, height: str = "content"):
    return st.container(border=True, key=f"card-{name}", height=height)


def safe_page_link(page: str, label: str, icon: str) -> None:
    try:
        st.page_link(page, label=label, icon=icon)
    except Exception:
        pass


@st.cache_resource(show_spinner="Loading the 42,372 meters of data.csv...")
def load_dataset() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH).set_index("CONS_NO")


@st.cache_resource(show_spinner="Loading split.csv...")
def load_split() -> pd.DataFrame | None:
    if not SPLIT_PATH.exists():
        return None
    return pd.read_csv(SPLIT_PATH, index_col="CONS_NO")


@st.cache_resource(show_spinner="Loading features.csv...")
def load_features() -> pd.DataFrame | None:
    if not FEATURES_PATH.exists():
        return None
    return pd.read_csv(FEATURES_PATH, index_col="CONS_NO")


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
        st.caption("Batch ranking")
        source = st.segmented_control("Batch source", ["Dataset", "Upload"], default="Dataset", required=True)

        batch_df: pd.DataFrame | None = None
        batch_label = ""

        if source == "Dataset":
            if not DATA_PATH.exists():
                st.error(f"`{DATA_PATH.relative_to(ROOT)}` not found. Download the data first (README, Dataset).")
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
                    st.info("`split.csv` missing — run `notebooks/03_feature_table.ipynb` to enable the validation set scope.")
                scope = st.selectbox("Dataset scope", scopes, index=0)
                if scope.startswith("All meters"):
                    st.caption("Scoring all 42,372 meters may take 30–60s on the first run.")
                dataset = load_dataset()
                batch_df, batch_label = _select_dataset_batch(scope, dataset, split_df)
        else:
            uploaded = st.file_uploader(
                "CSV in the data.csv format",
                type="csv",
                help="`CONS_NO`, optional `FLAG`, then one column per day named like 2014/1/1.",
            )
            if uploaded is not None:
                raw_up = pd.read_csv(uploaded)
                err = validate_upload_df(raw_up)
                if err is not None:
                    st.error(err)
                else:
                    batch_df = raw_up
                    batch_label = f"Uploaded CSV ({uploaded.name})"

        top_k = st.slider("Inspection budget (top K meters)", min_value=10, max_value=500, value=100, step=10)
        st.divider()
        st.caption("Navigate")
        safe_page_link("app.py", label="Home", icon=":material/home:")
        safe_page_link("pages/1_Meter_Inspector.py", label="Meter Inspector", icon=":material/search:")
        st.divider()
        st.caption("**About the data** · SGCC smart meters · one kWh reading per day, 2014-01-01 to 2016-10-31 · 42,372 meters")

    return batch_df, batch_label, top_k


def render_header(batch_label: str, total_rows: int, result: dict[str, object]) -> None:
    with card("batch-header"):
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption("BATCH")
        left.markdown(f"### {batch_label}")
        left.caption(
            f"{total_rows:,} meters · {result['active_count']:,} consuming (scorable) · "
            f"{result['inactive_count']:,} all-zero (excluded)"
        )
        if result["has_labels"]:
            right.badge(
                "Labels present (check only)",
                icon=":material/label:",
                color="gray",
                help="Stored `FLAG` labels are used only to compute audit hit rates after scoring; the model never sees them.",
            )


def render_not_connected(result: dict[str, object], features_ref: pd.DataFrame | None) -> None:
    table: pd.DataFrame = result["table"]  # type: ignore[assignment]
    c1, c2, c3 = st.columns(3)
    with c1, card("nc-status", height="stretch"):
        st.markdown("**Scoring status**")
        st.badge("Not connected", icon=":material/hourglass_empty:", color="gray")
        st.caption("Batch scoring connects on Day 8 once the winning model's `predict()` is implemented. No fake probabilities are shown.")
    with c2, card("nc-active", height="stretch"):
        st.markdown("**Scorable meters**")
        st.metric("Active meters", f"{result['active_count']:,}")
        st.caption(f"{result['inactive_count']:,} all-zero meters marked `Not scorable`.")
    with c3, card("nc-prev", height="stretch"):
        if result["has_labels"] and "FLAG" in table.columns:
            active_rows = table[table["activity"].eq("Consuming")]
            thief_count = int(active_rows["FLAG"].sum()) if not active_rows.empty else 0
            rate = float(active_rows["FLAG"].mean()) if not active_rows.empty else 0.0
            st.markdown("**Historical theft rate**")
            st.metric("Thieves in active batch", f"{rate:.2%}")
            st.caption(f"{thief_count:,} verified thieves among {len(active_rows):,} active meters.")
        else:
            st.markdown("**Feature table**")
            status_txt = "Loaded" if features_ref is not None else "Run 03_feature_table.ipynb"
            st.metric("13-feature summary", status_txt)
            st.caption("Descriptive `lvl_` and `drop_` values are shown below.")

    st.markdown("#### :material/table_view: Ready-to-score batch preview")
    with card("nc-preview"):
        st.info("Descriptive features only — sorting by theft risk activates automatically when `predict()` is connected.")
        f1, f2 = st.columns([2, 1])
        search = f1.text_input("Filter by `CONS_NO`", placeholder="Search meter ID...").strip()
        show_inactive = f2.toggle("Include all-zero meters", value=False)
        view = table if show_inactive else table[table["activity"].eq("Consuming")]
        if search:
            view = view[view["CONS_NO"].str.contains(search, case=False, na=False)]
        st.dataframe(
            view.head(200),
            hide_index=True,
            width="stretch",
            height=360,
            column_config={
                "lvl_mean": st.column_config.NumberColumn("Mean kWh", format="%.2f"),
                "lvl_std": st.column_config.NumberColumn("Std kWh", format="%.2f"),
                "drop_longest_low_run": st.column_config.NumberColumn("Longest low run (d)", format="%.0f"),
                "drop_recovery_index": st.column_config.NumberColumn("Recovery index", format="%.2f"),
            },
        )
        if not view.empty:
            selected_id = st.selectbox("Copy `CONS_NO` for Meter Inspector", view["CONS_NO"].head(50))
            st.code(selected_id, language=None)
            safe_page_link("pages/1_Meter_Inspector.py", label="Open Meter Inspector", icon=":material/search:")


def render_connected(result: dict[str, object], top_k: int, batch_label: str) -> None:
    ranked_tbl: pd.DataFrame = result["table"]  # type: ignore[assignment]
    metrics: dict | None = result["metrics"]  # type: ignore[assignment]
    active_tbl = ranked_tbl[ranked_tbl["activity"].eq("Consuming")].copy()

    k_eff = min(int(top_k), len(active_tbl))
    top_k_cutoff = float(active_tbl["theft_probability"].iloc[k_eff - 1]) if k_eff > 0 else None

    k1, k2, k3, k4 = st.columns(4)
    with k1, card("kpi-top100", height="stretch"):
        if metrics is not None:
            st.metric(f"Top-{metrics['top100_k']} hit rate", f"{metrics['top100_rate']:.1%}")
            lift = metrics["top100_rate"] / metrics["base_rate"] if metrics["base_rate"] > 0 else 0.0
            st.caption(f"{metrics['top100_count']} / {metrics['top100_k']} thieves · **{lift:.1f}×** over random")
        else:
            k100 = min(100, len(active_tbl))
            mean_p = float(active_tbl["theft_probability"].head(k100).mean()) if k100 > 0 else 0.0
            st.metric(f"Top-{k100} mean risk", f"{mean_p:.2%}")
            st.caption(f"Average probability of the {k100} highest-ranked meters.")

    with k2, card("kpi-topk", height="stretch"):
        if metrics is not None and k_eff > 0:
            hits_k, rate_k = top_k_hits(active_tbl["FLAG"].to_numpy(), active_tbl["theft_probability"].to_numpy(), k_eff)
            expected_rand = k_eff * metrics["base_rate"]
            st.metric(f"Budget K={k_eff} hit rate", f"{rate_k:.1%}")
            st.caption(f"**{hits_k}** thieves found (vs ~{expected_rand:.1f} by random checks)")
        else:
            flagged = int(active_tbl["risk_level"].isin(["High", "Watchlist"]).sum())
            st.metric(f"Budget K={k_eff} cutoff", f"{top_k_cutoff:.3f}" if top_k_cutoff is not None else "—")
            st.caption(f"{flagged:,} meters in High/Watchlist tiers." if app_utils.RISK_CUTOFFS else "Risk cut-offs pending Day 8.")

    with k3, card("kpi-eval", height="stretch"):
        if metrics is not None:
            st.metric("Batch PR-AUC", f"{metrics['pr_auc']:.4f}")
            st.caption(f"ROC-AUC: **{metrics['roc_auc']:.4f}** · Random PR-AUC: {metrics['base_rate']:.4f}")
        else:
            high_cnt = int(active_tbl["risk_level"].eq("High").sum())
            watch_cnt = int(active_tbl["risk_level"].eq("Watchlist").sum())
            st.metric("High / Watchlist", f"{high_cnt:,} / {watch_cnt:,}")
            st.caption("Meters above Day 8 cut-offs." if app_utils.RISK_CUTOFFS else "Cut-offs set after Day 8.")

    with k4, card("kpi-scorable", height="stretch"):
        st.metric("Scorable meters", f"{result['active_count']:,}")
        st.caption(f"{result['inactive_count']:,} all-zero meters marked `Not scorable`")

    c_left, c_right = st.columns(2)
    with c_left, card("dist", height="stretch"):
        st.markdown("**Predicted theft probability distribution**")
        st.plotly_chart(
            probability_distribution_chart(
                active_tbl["theft_probability"],
                top_k_cutoff=top_k_cutoff,
                risk_cutoffs=app_utils.RISK_CUTOFFS,
            ),
            width="stretch",
            theme=None,
        )
        st.caption("Active meters only. Dashed line shows the top-K audit cutoff.")

    with c_right, card("lift", height="stretch"):
        if metrics is not None and app_utils.RISK_CUTOFFS is not None:
            tab_lift, tab_tiers = st.tabs(["Audit lift", "Risk tiers"])
            with tab_lift:
                curve = compute_audit_budget_curve(active_tbl["FLAG"].to_numpy(), active_tbl["theft_probability"].to_numpy())
                st.plotly_chart(audit_lift_chart(curve, metrics["base_rate"]), width="stretch", theme=None)
            with tab_tiers:
                st.plotly_chart(risk_tier_chart(ranked_tbl), width="stretch", theme=None)
        elif metrics is not None:
            st.markdown("**Audit efficiency by inspection budget**")
            curve = compute_audit_budget_curve(active_tbl["FLAG"].to_numpy(), active_tbl["theft_probability"].to_numpy())
            st.plotly_chart(audit_lift_chart(curve, metrics["base_rate"]), width="stretch", theme=None)
            st.caption("Thief hit rate across top-K inspections vs random door-to-door checks.")
        else:
            st.markdown("**Risk tier breakdown**")
            st.plotly_chart(risk_tier_chart(ranked_tbl), width="stretch", theme=None)
            st.caption("Counts across High, Watchlist, Low, and Not scorable meters.")

    st.markdown("#### :material/format_list_numbered: Prioritized inspection list")
    with card("ranking-table"):
        f1, f2, f3 = st.columns([2, 1.4, 1.6])
        search = f1.text_input("Search `CONS_NO`", placeholder="Filter meter ID...").strip()
        top_only = f2.toggle(f"Top {k_eff} only", value=True)
        include_inactive = f3.toggle("Include not-scorable (all-zero) meters", value=False)

        filtered = ranked_tbl.copy()
        if not include_inactive:
            filtered = filtered[filtered["activity"].eq("Consuming")]
        if app_utils.RISK_CUTOFFS is not None:
            available_tiers = [t for t in ["High", "Watchlist", "Low", "Not scorable"] if t in filtered["risk_level"].unique()]
            if available_tiers:
                picked_tiers = st.pills("Risk tiers", available_tiers, selection_mode="multi", default=available_tiers)
                if picked_tiers:
                    filtered = filtered[filtered["risk_level"].isin(picked_tiers)]
        prob_range = st.slider("Probability range", 0.0, 1.0, (0.0, 1.0), step=0.01)
        filtered = filtered[
            filtered["theft_probability"].isna()
            | filtered["theft_probability"].between(prob_range[0], prob_range[1])
        ]
        if search:
            filtered = filtered[filtered["CONS_NO"].str.contains(search, case=False, na=False)]
        if top_only:
            filtered = filtered.head(k_eff)

        st.dataframe(
            filtered,
            hide_index=True,
            width="stretch",
            height=420,
            column_config={
                "rank": st.column_config.NumberColumn("Rank", format="%d"),
                "theft_probability": st.column_config.ProgressColumn("Theft probability", min_value=0.0, max_value=1.0, format="%.4f"),
                "lvl_mean": st.column_config.NumberColumn("Mean kWh", format="%.2f"),
                "lvl_std": st.column_config.NumberColumn("Std kWh", format="%.2f"),
                "drop_longest_low_run": st.column_config.NumberColumn("Longest low run (d)", format="%.0f"),
                "drop_recovery_index": st.column_config.NumberColumn("Recovery index", format="%.2f"),
            },
        )
        slug = batch_label.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("`", "")
        st.download_button(
            ":material/download: Download prioritized CSV",
            filtered.to_csv(index=False),
            file_name=f"batch_ranking_{slug}.csv",
            mime="text/csv",
        )

        if not filtered.empty:
            st.divider()
            inspect_id = st.selectbox("Inspect a flagged meter in Meter Inspector", filtered["CONS_NO"].head(50))
            st.code(inspect_id, language=None)
            safe_page_link("pages/1_Meter_Inspector.py", label="Open Meter Inspector", icon=":material/search:")


st.set_page_config(page_title="Batch ranking", page_icon=":material/bolt:", layout="wide")
st.html(CARD_STYLE)
st.title("Batch ranking")
st.caption("Score a batch of meters, sort the audit queue, and track Top-100 hit rate.")

split_df = load_split()
features_ref = load_features()
batch_df, batch_label, top_k = sidebar(split_df)

if batch_df is None:
    with card("batch-empty"):
        st.markdown("#### Select a batch or upload a CSV")
        st.markdown(
            "Choose a dataset scope in the sidebar (default: the active + inactive meters of the **Validation set**, "
            "keeping the `test` split closed) or upload a CSV in `data.csv` format."
        )
else:
    active_mask = split_df["active"] if (split_df is not None and batch_label != "" and not batch_label.startswith("Uploaded")) else None
    result = score_batch(batch_df, active_mask=active_mask, features_ref=features_ref)
    render_header(batch_label, len(batch_df), result)
    if not result["connected"]:
        render_not_connected(result, features_ref)
    else:
        render_connected(result, top_k, batch_label)
