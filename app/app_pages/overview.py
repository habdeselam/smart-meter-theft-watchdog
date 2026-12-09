from pathlib import Path

import pandas as pd
import streamlit as st

from app.batch_utils import is_model_connected, leaderboard_chart, load_validation_leaderboard
from app.utils import RISK_CUTOFFS
from src.predict import get_model_metadata

ROOT = Path(__file__).resolve().parents[2]
SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
RESULTS_DIR = ROOT / "report" / "results"
TEST_RESULTS_PATH = RESULTS_DIR / "final_test_results.csv"


@st.cache_data
def dataset_counts() -> tuple[int, int, int]:
    if not SPLIT_PATH.exists():
        return 42372, 39613, 2759
    split_df = pd.read_csv(SPLIT_PATH, index_col="CONS_NO")
    total = int(len(split_df))
    active = int(split_df["active"].sum())
    return total, active, total - active


@st.cache_data
def cached_leaderboard() -> tuple[pd.DataFrame, float]:
    df = load_validation_leaderboard(RESULTS_DIR)
    return df, float(df.attrs.get("ref_pr_auc", 0.2527))


@st.cache_data
def load_test_summary() -> dict[str, float] | None:
    if not TEST_RESULTS_PATH.exists():
        return None
    df = pd.read_csv(TEST_RESULTS_PATH)
    test_rows = df[df["split"].eq("test")]
    if test_rows.empty:
        return None
    row = test_rows.iloc[0]
    base = float(row["base_rate"])
    top100 = float(row["top100_hits"])
    return {
        "n_meters": int(row["n_meters"]),
        "n_thieves": int(row["n_thieves"]),
        "base_rate": base,
        "pr_auc": float(row["pr_auc"]),
        "top100_hits": top100,
        "lift": top100 / base if base > 0 else 0.0,
    }


connected = is_model_connected()
model_meta = get_model_metadata()
total_meters, active_meters, inactive_meters = dataset_counts()
candidates, ref_pr_auc = cached_leaderboard()
test_summary = load_test_summary()

with st.sidebar:
    st.markdown("### :material/bolt: Theft Watchdog")
    st.caption("Grid integrity & audit optimization")
    if connected:
        st.badge("Model connected", icon=":material/check_circle:", color="green")
        st.caption(
            f"`{model_meta.get('model_name', 'model')}` (v{model_meta.get('version', '1.0')}) "
            "is live via `src/predict.py`."
        )
    else:
        st.badge("Model disconnected", icon=":material/hourglass_empty:", color="gray")
        st.caption("Connect `src/predict.py` to activate scoring.")
    st.caption("SGCC dataset · 42,372 smart meters · daily kWh readings (2014-01-01 to 2016-10-31).")

st.title("Smart meter electricity theft watchdog", icon=":material/bolt:")
st.caption("Semi-supervised and unsupervised grid-audit intelligence · ESI-SBA")

_watch_pct = f"{RISK_CUTOFFS['Watchlist']:.1%}" if RISK_CUTOFFS else "14.5%"
_high_pct = f"{RISK_CUTOFFS['High']:.1%}" if RISK_CUTOFFS else "17.2%"
_feat_count = int(model_meta.get("n_model_features", 13))
with st.container(border=True):
    st.subheader("Catch bypass theft without flagging vacationing households")
    st.markdown(
        "Random door-to-door field checks uncover fewer than **9% thieves**. This console pairs "
        f"**{_feat_count} per-customer features** (consumption level, volatility, temporal/raw signals, and a drop-and-recovery vacation filter) "
        f"with calibrated risk tiers (`Watchlist >= {_watch_pct}`, `High >= {_high_pct}`) so inspection crews target high-yield meters first."
    )
    nav_left, nav_right = st.columns(2)
    with nav_left, st.container(border=True, height="stretch"):
        st.markdown("**:material/format_list_numbered: Batch ranking**")
        st.caption(
            "Score the validation pool or upload a wide-format CSV, tune inspection budget K, "
            "and jump directly from any ranked meter into forensic inspection."
        )
        st.space("stretch")
        st.page_link("app_pages/batch_ranking.py", label="Open batch ranking", icon=":material/arrow_forward:", width="stretch")
    with nav_right, st.container(border=True, height="stretch"):
        st.markdown("**:material/troubleshoot: Meter inspector**")
        st.caption(
            "Audit one meter end to end, upload or simulate an unseen customer profile live, "
            "and export a one-page A4 field inspection ticket (PDF)."
        )
        st.space("stretch")
        st.page_link("app_pages/meter_inspector.py", label="Open meter inspector", icon=":material/arrow_forward:", width="stretch")

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric(
        "Meters in dataset",
        f"{total_meters:,}",
        delta=f"{active_meters:,} active",
        delta_color="off",
        help=f"{inactive_meters:,} all-zero inactive meters excluded cleanly via is_active().",
        border=True,
        height="stretch",
    )
with k2:
    st.metric(
        "Base theft rate",
        "8.53%",
        delta="9.04% active val",
        delta_color="off",
        help="Random door-to-door audits catch roughly 9 thieves per 100 inspections.",
        border=True,
        height="stretch",
    )
with k3:
    if test_summary is not None:
        st.metric(
            "Untouched test Top-100",
            f"{test_summary['top100_hits']:.1%}",
            delta=f"{test_summary['lift']:.2f}x random lift",
            delta_color="normal",
            help=f"Single held-out test run across {test_summary['n_meters']:,} active meters ({test_summary['pr_auc']:.4f} PR-AUC).",
            border=True,
            height="stretch",
        )
    else:
        st.metric(
            "Engineered features",
            "13",
            delta="7 lvl + 6 drop",
            delta_color="off",
            border=True,
            height="stretch",
        )
with k4:
    top_pr = f"{candidates.iloc[0]['pr_auc']:.4f} PR-AUC" if not candidates.empty else "Pending"
    live_name = str(model_meta.get("model_name", "v3_stacking_63feat"))
    val_m = model_meta.get("val_metrics") or {}
    live_val_ap = f"{float(val_m['ap']):.4f} AP" if "ap" in val_m else top_pr
    st.metric(
        "Winning SSL model",
        live_name if connected else "Offline",
        delta=f"Val {live_val_ap}",
        delta_color="normal" if connected else "off",
        help=str(model_meta.get("settings", "Semi-Supervised v3 model bundle")),
        border=True,
        height="stretch",
    )

st.subheader("Validation leaderboard (v1 SSL & Unsupervised)", icon=":material/leaderboard:")
with st.container(border=True):
    if candidates.empty:
        st.info("No `report/results/student_*_val.csv` files found yet.", title="Results unavailable", icon=":material/info:")
    else:
        st.plotly_chart(
            leaderboard_chart(candidates, ref_pr_auc=ref_pr_auc),
            width="stretch",
            theme=None,
            alt="Horizontal bar chart comparing validation PR-AUC across v1 SSL and Unsupervised candidate models.",
        )
        st.caption(
            "Validation PR-AUC across 3,995 active meters (test split remained locked until final sign-off). "
            "Navy: Nefsi Abdelouahab · Blue: Hathout Abdeslam · Amber: Kebouchi Imad."
        )
        with st.expander("Full 12-model v1 SSL & Unsupervised table", icon=":material/table_view:"):
            display_cols = ["owner", "model", "settings", "pr_auc", "pr_auc std", "top100_hits", "f1 at 0.5", "roc_auc"]
            st.dataframe(
                candidates[display_cols],
                hide_index=True,
                width="stretch",
                alt="Complete validation metrics across v1 SSL & Unsupervised candidate models.",
                column_config={
                    "owner": st.column_config.TextColumn("Owner"),
                    "model": st.column_config.TextColumn("Model"),
                    "settings": st.column_config.TextColumn("Settings"),
                    "pr_auc": st.column_config.NumberColumn("PR-AUC", format="%.4f"),
                    "pr_auc std": st.column_config.NumberColumn("PR-AUC std", format="%.4f"),
                    "top100_hits": st.column_config.NumberColumn("Top-100 hits", format="%.3f"),
                    "f1 at 0.5": st.column_config.NumberColumn("F1 @ 0.5", format="%.4f"),
                    "roc_auc": st.column_config.NumberColumn("ROC-AUC", format="%.4f"),
                },
            )

st.subheader("Pipeline & team", icon=":material/account_tree:")
with st.container(border=True):
    p1, p2, p3, p4 = st.columns(4)
    p1.markdown("**1. `clean()`**\n\nSort dates, drop negatives, apply robust cap (`mean + 3·std`), and fill gaps per meter.")
    p2.markdown("**2. `build_features_v3()`**\n\nExtract 54 behavioral features + 9 unlabelled `unsup_*` coordinates (63D SSL).")
    p3.markdown(f"**3. `predict()`**\n\nRun the winning `{live_name}` SSL pipeline shared by all pages.")
    p4.markdown("**4. Field audit**\n\nPrioritize top-K queues in Batch ranking, inspect curves, and dispatch PDF tickets.")
    team_df = pd.DataFrame([
        ("Nefsi Abdelouahab", "Self-Training SSL", "`clean()`, `lvl_` features, Self-Training & pseudo-label confirmation-bias audit, Meter inspector"),
        ("Hathout Abdeslam", "Label Spreading SSL", "Behaviour EDA, `make_split()`, `evaluate()`, `drop_` features, Label Spreading & prior-dilution audit, Overview & Batch ranking"),
        ("Kebouchi Imad", "Anomaly detection & audit impact", "Isolation Forest & LOF (zero labels), audit ROI & vacation false-alarm analysis, `src/predict.py` deployment & PDF inspection tickets"),
    ], columns=["Student", "Track", "Core deliverables"])
    st.dataframe(
        team_df,
        hide_index=True,
        width="stretch",
        alt="Team member tracks and core project deliverables.",
    )
    st.caption("Course: Machine Learning Mini-Project · ESI-SBA · Supervisor: Dr. N. DIF")
