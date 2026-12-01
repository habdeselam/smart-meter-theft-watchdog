import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from app.batch_utils import is_model_connected, leaderboard_chart, load_validation_leaderboard

SPLIT_PATH = ROOT / "data" / "processed" / "split.csv"
RESULTS_DIR = ROOT / "report" / "results"
CARD_STYLE = "<style>[class*='st-key-card'] { background-color: #FFFFFF; }</style>"


def card(name: str, height: str = "content"):
    return st.container(border=True, key=f"card-{name}", height=height)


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


st.set_page_config(page_title="Smart Meter Theft Watchdog", page_icon=":material/bolt:", layout="wide")
st.html(CARD_STYLE)

connected = is_model_connected()
total_meters, active_meters, inactive_meters = dataset_counts()
candidates, ref_pr_auc = cached_leaderboard()

with st.sidebar:
    st.markdown("### :material/bolt: Theft Watchdog")
    st.caption("Home")
    if connected:
        st.badge("Model connected", icon=":material/check_circle:", color="green")
    else:
        st.badge("Not connected", icon=":material/hourglass_empty:", color="gray")
    st.caption(
        "Risk scoring activates across both pages once the Day 8 winning model is wired into `src/predict.py`."
        if not connected
        else "`src/predict.py` is active and ready for single-meter and batch scoring."
    )
    st.divider()
    st.caption("**About the data** · SGCC smart meters · one kWh reading per day, 2014-01-01 to 2016-10-31 · 42,372 meters")

st.title("Smart Meter Electricity Theft Watchdog")
st.caption("Semi-supervised machine learning for grid integrity and field-audit optimization · ESI-SBA")

with card("hero"):
    st.markdown("#### Catch bypass theft without flagging vacationing households")
    st.markdown(
        "Field inspections are expensive: random door-to-door checks find fewer than **9% thieves**. "
        "This system learns from **10% verified audits** alongside **90% uninspected meters**, combining "
        "consumption level/volatility signals with drop-and-recovery features (the **vacation filter**)."
    )
    nav_left, nav_right = st.columns(2)
    with nav_left, card("nav-inspector", height="stretch"):
        st.markdown("**:material/search: Meter Inspector**")
        st.caption("Audit one meter end to end: daily series, what `clean()` changed, month-by-month trends, and feature percentiles.")
        st.page_link("pages/1_Meter_Inspector.py", label="Open Meter Inspector", icon=":material/arrow_forward:")
    with nav_right, card("nav-batch", height="stretch"):
        st.markdown("**:material/format_list_numbered: Batch Ranking**")
        st.caption("Score a whole batch of meters via `predict()`, prioritize the top-K audit queue, and measure Top-100 hit rate.")
        st.page_link("pages/2_Batch_Ranking.py", label="Open Batch Ranking", icon=":material/arrow_forward:")

k1, k2, k3, k4 = st.columns(4)
with k1, card("kpi-meters", height="stretch"):
    st.metric("Meters in dataset", f"{total_meters:,}")
    st.caption(f"{active_meters:,} active · {inactive_meters:,} all-zero excluded")
with k2, card("kpi-prev", height="stretch"):
    st.metric("Theft prevalence", "8.53%")
    st.caption("9.04% on active validation · ~9 thieves per 100 random checks")
with k3, card("kpi-feat", height="stretch"):
    st.metric("Engineered features", "13")
    st.caption("7 level & volatility (`lvl_`) + 6 drop & recovery (`drop_`)")
with k4, card("kpi-model", height="stretch"):
    st.markdown("**Deployment model**")
    if connected:
        st.badge("Connected", icon=":material/check_circle:", color="green")
    else:
        st.badge("Not connected", icon=":material/hourglass_empty:", color="gray")
    if not candidates.empty:
        top = candidates.iloc[0]
        st.caption(f"Val leader: **{top['model']}** (`{top['pr_auc']:.4f}` PR-AUC, {top['owner']})")
    else:
        st.caption("Waiting for Day 8 validation results.")

st.markdown("#### :material/leaderboard: Validation leaderboard (before Day 8 lock-in)")
with card("leaderboard"):
    if candidates.empty:
        st.info("No `report/results/student_*_val.csv` files found yet.")
    else:
        st.plotly_chart(leaderboard_chart(candidates, ref_pr_auc=ref_pr_auc), width="stretch", theme=None)
        st.caption(
            "Validation PR-AUC across active meters (test set stays closed until Day 8 sign-off). "
            "Dark blue: Nefsi Abdelouahab · Blue: Hathout Abdeslam · Orange: Kabouchi Imad."
        )
        with st.expander(":material/table_view: Full validation candidate table"):
            display_cols = ["owner", "model", "settings", "pr_auc", "pr_auc std", "top100_hits", "f1 at 0.5", "roc_auc"]
            st.dataframe(
                candidates[display_cols],
                hide_index=True,
                width="stretch",
                column_config={
                    "pr_auc": st.column_config.NumberColumn("PR-AUC", format="%.4f"),
                    "pr_auc std": st.column_config.NumberColumn("PR-AUC std", format="%.4f"),
                    "top100_hits": st.column_config.NumberColumn("Top-100 hits", format="%.3f"),
                    "f1 at 0.5": st.column_config.NumberColumn("F1 @ 0.5", format="%.4f"),
                    "roc_auc": st.column_config.NumberColumn("ROC-AUC", format="%.4f"),
                },
            )

st.markdown("#### :material/account_tree: Pipeline & team")
with card("team"):
    p1, p2, p3, p4 = st.columns(4)
    p1.markdown("**1. `clean()`**\n\nSort dates, drop negatives, robust cap (`mean + 3·std`), interpolate gaps.")
    p2.markdown("**2. `build_features()`**\n\nCompute 13 leakage-free per-meter features (`lvl_` + `drop_`).")
    p3.markdown("**3. `predict()`**\n\nSingle saved pipeline chosen on Day 8 (shared by both app pages).")
    p4.markdown("**4. Field audit**\n\nRank top-K meters in Batch Ranking, then inspect curves in Meter Inspector.")
    st.divider()
    team_df = pd.DataFrame([
        ("Nefsi Abdelouahab", "Self-Training", "`clean()`, `lvl_` features, Random Forest, Self-Training, Meter Inspector"),
        ("Hathout Abdeslam", "Label Spreading", "Behaviour EDA, `make_split()`, `evaluate()`, `drop_` features, k-NN, Label Spreading, 100%-labels RF, Home & Batch Ranking"),
        ("Kabouchi Imad", "Anomaly detection & audit impact", "Isolation Forest & LOF (no labels), audit budget & vacation false-alarm analysis"),
    ], columns=["Student", "Track", "Core deliverables"])
    st.dataframe(team_df, hide_index=True, width="stretch")
    st.caption("Course: Machine Learning Mini-Project · ESI-SBA · Supervisor: Dr. N. DIF")
