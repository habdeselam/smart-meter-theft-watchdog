from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from app.charts import COLORS, apply_style, get_palette
from app.utils import risk_level
from src.evaluation import evaluate
from src.predict import predict
from src.preprocessing import clean, is_active

OWNERS = {
    "student_a": "Nefsi Abdelouahab",
    "student_b": "Hathout Abdeslam",
    "student_c": "Kabouchi Imad",
}
EXPERIMENT_FILES = {"student_a_features_comparison_val.csv"}
OWNER_COLORS = {
    "Nefsi Abdelouahab": COLORS["trend"],
    "Hathout Abdeslam": COLORS["consumption"],
    "Kabouchi Imad": COLORS["attention"],
}
TIER_COLORS = {
    "High": "#D92D20",
    "Watchlist": "#D97706",
    "Low": "#15803D",
    "Pending cut-offs": COLORS["consumption"],
    "Not scorable": "#64748B",
}
CONTEXT_COLUMNS = ["lvl_mean", "lvl_std", "drop_longest_low_run", "drop_recovery_index"]


def validate_upload_df(df: pd.DataFrame) -> str | None:
    """Validate an uploaded CSV DataFrame against the raw data.csv schema."""
    if df.empty:
        return "The uploaded CSV has no rows."
    if "CONS_NO" not in df.columns:
        return "The file has no `CONS_NO` column."
    if df["CONS_NO"].isna().any():
        return "The `CONS_NO` column contains missing IDs."
    date_columns = df.columns.drop(["CONS_NO", "FLAG"], errors="ignore")
    if date_columns.empty or pd.to_datetime(date_columns, format="%Y/%m/%d", errors="coerce").isna().any():
        return 'Every column other than `CONS_NO` and `FLAG` must be a date like "2014/1/1".'
    return None


def _row_role(row: pd.Series) -> str:
    if "reference" in str(row["model"]).lower():
        return "reference"
    if "100%" in str(row["model"]) or str(row["file"]) in EXPERIMENT_FILES:
        return "experiment"
    return "candidate"


def load_validation_leaderboard(results_dir: Path) -> pd.DataFrame:
    """Load, deduplicate, and rank validation candidate models from student_*_val.csv."""
    files = sorted(results_dir.glob("student_*_val.csv"))
    if not files:
        empty = pd.DataFrame(
            columns=["owner", "file", "model", "settings", "pr_auc", "pr_auc std", "top100_hits", "f1 at 0.5", "roc_auc"]
        )
        empty.attrs["ref_pr_auc"] = 0.2527
        return empty

    frames = [pd.read_csv(f).assign(file=f.name, owner=OWNERS.get(f.name[:9], "Unknown")) for f in files]
    table = pd.concat(frames, ignore_index=True)
    table["role"] = table.apply(_row_role, axis=1)

    ref_rows = table[table["role"].eq("reference")]
    ref_pr_auc = float(ref_rows["pr_auc"].iloc[0]) if not ref_rows.empty else 0.2527

    candidates = table[table["role"].eq("candidate")].copy()
    if candidates.empty:
        candidates.attrs["ref_pr_auc"] = ref_pr_auc
        return candidates

    metric_cols = ["pr_auc", "pr_auc std", "top100_hits", "f1 at 0.5", "roc_auc"]
    candidates["key"] = candidates[metric_cols].round(6).astype(str).agg("|".join, axis=1)
    candidates = (
        candidates.sort_values("f1 threshold", na_position="last")
        .drop_duplicates("key")
        .drop(columns=["key"])
        .sort_values(["pr_auc", "top100_hits"], ascending=False)
        .reset_index(drop=True)
    )
    candidates.attrs["ref_pr_auc"] = ref_pr_auc
    return candidates


def is_model_connected() -> bool:
    """Return True if src.predict.predict() is implemented, False if it raises NotImplementedError."""
    probe = pd.DataFrame({"CONS_NO": ["_PROBE_"], "2014/1/1": [1.0], "2014/1/2": [2.0]})
    try:
        predict(probe)
        return True
    except NotImplementedError:
        return False
    except Exception:
        return True


def top_k_hits(y_true: np.ndarray | pd.Series, y_proba: np.ndarray | pd.Series, k: int) -> tuple[int, float]:
    """Return (thieves_found, hit_rate) among the top-k highest-probability meters."""
    y_t = np.asarray(y_true).astype(int).ravel()
    y_p = np.asarray(y_proba).astype(float).ravel()
    k_eff = min(int(k), len(y_p))
    if k_eff <= 0:
        return 0, 0.0
    top_idx = np.argsort(y_p)[::-1][:k_eff]
    hits = int(y_t[top_idx].sum())
    return hits, float(hits / k_eff)


def _join_context(table: pd.DataFrame, features_ref: pd.DataFrame | None) -> pd.DataFrame:
    if features_ref is None or features_ref.empty:
        return table
    available = [c for c in CONTEXT_COLUMNS if c in features_ref.columns]
    if not available:
        return table
    ctx = features_ref[available].reindex(table["CONS_NO"]).reset_index(drop=True)
    for col in available:
        table[col] = ctx[col].to_numpy()
    return table


def score_batch(
    batch_df: pd.DataFrame,
    active_mask: pd.Series | None = None,
    features_ref: pd.DataFrame | None = None,
) -> dict[str, object]:
    """Score a batch of meters via src.predict.predict(), excluding all-zero meters.

    Never fabricates probabilities when predict() raises NotImplementedError.
    """
    df = batch_df.copy()
    if "CONS_NO" not in df.columns:
        df = df.reset_index()

    ids = df["CONS_NO"].astype(str)
    has_labels = "FLAG" in df.columns and df["FLAG"].notna().all()

    if active_mask is not None:
        is_act = active_mask.reindex(df["CONS_NO"]).fillna(False).to_numpy(dtype=bool)
    else:
        is_act = is_active(clean(df)).to_numpy(dtype=bool)

    active_df = df.loc[is_act].copy()
    inactive_df = df.loc[~is_act].copy()
    active_count = int(is_act.sum())
    inactive_count = int((~is_act).sum())

    if active_count == 0:
        empty_tbl = pd.DataFrame({
            "CONS_NO": ids,
            "activity": "No consumption",
            "risk_level": "Not scorable",
        })
        if has_labels:
            empty_tbl["FLAG"] = df["FLAG"].astype(int).to_numpy()
        empty_tbl = _join_context(empty_tbl, features_ref)
        return {
            "connected": is_model_connected(),
            "table": empty_tbl,
            "active_count": 0,
            "inactive_count": inactive_count,
            "has_labels": has_labels,
            "metrics": None,
        }

    try:
        probs = predict(active_df)
    except NotImplementedError:
        summary = pd.DataFrame({
            "CONS_NO": ids,
            "activity": np.where(is_act, "Consuming", "No consumption"),
        })
        if has_labels:
            summary["FLAG"] = df["FLAG"].astype(int).to_numpy()
        summary = _join_context(summary, features_ref)
        return {
            "connected": False,
            "table": summary,
            "active_count": active_count,
            "inactive_count": inactive_count,
            "has_labels": has_labels,
            "metrics": None,
        }

    probs_aligned = pd.Series(probs).reindex(active_df["CONS_NO"]).astype(float)
    active_tbl = pd.DataFrame({
        "CONS_NO": active_df["CONS_NO"].astype(str).to_numpy(),
        "activity": "Consuming",
        "theft_probability": probs_aligned.to_numpy(),
    })
    active_tbl["risk_level"] = [risk_level(float(p)) or "Pending cut-offs" for p in active_tbl["theft_probability"]]
    if has_labels:
        active_tbl["FLAG"] = active_df["FLAG"].astype(int).to_numpy()

    active_tbl = active_tbl.sort_values("theft_probability", ascending=False).reset_index(drop=True)
    active_tbl.insert(0, "rank", np.arange(1, len(active_tbl) + 1, dtype=int))

    if inactive_count > 0:
        inactive_tbl = pd.DataFrame({
            "rank": pd.Series([pd.NA] * inactive_count, dtype="Int64"),
            "CONS_NO": inactive_df["CONS_NO"].astype(str).to_numpy(),
            "activity": "No consumption",
            "theft_probability": np.nan,
            "risk_level": "Not scorable",
        })
        if has_labels:
            inactive_tbl["FLAG"] = inactive_df["FLAG"].astype(int).to_numpy()
        active_tbl["rank"] = active_tbl["rank"].astype("Int64")
        ranked_tbl = pd.concat([active_tbl, inactive_tbl], ignore_index=True)
    else:
        active_tbl["rank"] = active_tbl["rank"].astype("Int64")
        ranked_tbl = active_tbl

    ranked_tbl = _join_context(ranked_tbl, features_ref)

    metrics = None
    if has_labels and active_tbl["FLAG"].nunique() >= 2:
        y_true = active_tbl["FLAG"].to_numpy()
        y_proba = active_tbl["theft_probability"].to_numpy()
        metrics = evaluate(y_true, y_proba)
        hits_100, rate_100 = top_k_hits(y_true, y_proba, 100)
        metrics["top100_count"] = hits_100
        metrics["top100_k"] = min(100, len(y_true))
        metrics["top100_rate"] = rate_100
        metrics["base_rate"] = float(y_true.mean())
        metrics["total_thieves"] = int(y_true.sum())

    return {
        "connected": True,
        "table": ranked_tbl,
        "active_count": active_count,
        "inactive_count": inactive_count,
        "has_labels": has_labels,
        "metrics": metrics,
    }


def compute_audit_budget_curve(
    y_true: np.ndarray | pd.Series,
    y_proba: np.ndarray | pd.Series,
    budgets: list[int] | None = None,
) -> pd.DataFrame:
    """Compute thieves found, hit rate, and lift over random across inspection budgets K."""
    y_t = np.asarray(y_true).astype(int).ravel()
    y_p = np.asarray(y_proba).astype(float).ravel()
    n = len(y_t)
    if n == 0:
        return pd.DataFrame(columns=["budget", "thieves_found", "hit_rate", "random_thieves", "lift"])

    base_rate = float(y_t.mean())
    if budgets is None:
        budgets = [10, 25, 50, 100, 200, 300, 500, 1000]
    valid_budgets = sorted({b for b in budgets if 1 <= b <= n} | {min(100, n), n})

    order = np.argsort(y_p)[::-1]
    y_sorted = y_t[order]

    rows = []
    for k in valid_budgets:
        found = int(y_sorted[:k].sum())
        hit_rate = float(found / k)
        rand_thieves = float(k * base_rate)
        lift = float(hit_rate / base_rate) if base_rate > 0 else 0.0
        rows.append({
            "budget": k,
            "thieves_found": found,
            "hit_rate": hit_rate,
            "random_thieves": rand_thieves,
            "lift": lift,
        })
    return pd.DataFrame(rows)


def leaderboard_chart(
    candidates: pd.DataFrame,
    ref_pr_auc: float = 0.2527,
    random_pr_auc: float = 0.0904,
) -> go.Figure:
    """Horizontal bar chart of top validation candidates colored by student owner."""
    palette = get_palette()
    top = candidates.head(10).iloc[::-1]
    labels = [f"{r['model']} ({r['settings']})" for _, r in top.iterrows()]
    owner_palette = {
        "Nefsi Abdelouahab": palette["trend"],
        "Hathout Abdeslam": palette["consumption"],
        "Kabouchi Imad": palette["attention"],
    }
    colors = [owner_palette.get(str(r["owner"]), palette["consumption"]) for _, r in top.iterrows()]
    errors = [float(r["pr_auc std"]) if pd.notna(r["pr_auc std"]) else 0.0 for _, r in top.iterrows()]
    max_x = max(float(top["pr_auc"].max()), float(ref_pr_auc), 0.28)

    fig = go.Figure(
        go.Bar(
            x=top["pr_auc"],
            y=labels,
            orientation="h",
            marker={"color": colors},
            error_x={"type": "data", "array": errors, "visible": any(e > 0 for e in errors), "color": palette["text secondary"]},
            customdata=np.stack([top["owner"], top["top100_hits"], top["roc_auc"]], axis=1),
            hovertemplate="%{y}<br>Owner: %{customdata[0]}<br>PR-AUC: %{x:.4f}<br>Top-100 hits: %{customdata[1]:.3f}<br>ROC-AUC: %{customdata[2]:.4f}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_vline(x=ref_pr_auc, line_dash="dash", line_color=palette["text secondary"], line_width=1.5)
    fig.add_vline(x=random_pr_auc, line_dash="dot", line_color=palette["track"], line_width=1.4)

    apply_style(fig, height=max(340, 38 * len(top) + 108))
    fig.update_layout(
        hovermode="closest",
        margin={"l": 12, "r": 24, "t": 62, "b": 16},
        annotations=[
            {
                "x": random_pr_auc, "y": 1.01, "xref": "x", "yref": "paper",
                "text": f"Random ({random_pr_auc:.3f})", "showarrow": False,
                "font": {"color": palette["text secondary"], "size": 11},
                "xanchor": "center", "yanchor": "bottom",
            },
            {
                "x": ref_pr_auc, "y": 1.08, "xref": "x", "yref": "paper",
                "text": f"lvl_std alone ({ref_pr_auc:.3f})", "showarrow": False,
                "font": {"color": palette["text secondary"], "size": 11},
                "xanchor": "center", "yanchor": "bottom",
            },
        ],
    )
    fig.update_xaxes(title_text="Validation PR-AUC", range=[0, max_x * 1.12], showgrid=True, gridcolor=palette["grid"])
    fig.update_yaxes(showgrid=False, rangemode="normal")
    return fig


def probability_distribution_chart(
    active_probs: pd.Series,
    top_k_cutoff: float | None = None,
    risk_cutoffs: dict[str, float] | None = None,
) -> go.Figure:
    """Histogram of predicted theft probabilities across active meters in the batch."""
    palette = get_palette()
    probs = active_probs.dropna()
    max_prob = float(probs.max()) if not probs.empty else 0.35
    x_upper = min(1.0, max(0.32, max_prob * 1.15))

    fig = go.Figure(
        go.Histogram(
            x=probs,
            nbinsx=35,
            marker={"color": palette["consumption"], "line": {"color": palette["surface"], "width": 0.6}},
            name="Active meters",
            hovertemplate="Probability %{x:.3f}: %{y} meters<extra></extra>",
        )
    )

    annotations = []
    if risk_cutoffs is not None:
        watch = float(risk_cutoffs["Watchlist"])
        high = float(risk_cutoffs["High"])
        fig.add_vline(x=watch, line_dash="dot", line_color=palette["watchlist"], line_width=1.6)
        fig.add_vline(x=high, line_dash="dot", line_color=palette["high"], line_width=1.6)
        annotations.append({
            "x": watch, "y": 1.03, "xref": "x", "yref": "paper",
            "text": f"Watchlist ({watch:.3f})", "showarrow": False,
            "font": {"color": palette["text"], "size": 11},
            "xanchor": "right", "yanchor": "bottom",
        })
        high_label = (
            f"High / Top-K ({high:.3f})"
            if top_k_cutoff is not None and abs(float(top_k_cutoff) - high) < 0.004
            else f"High ({high:.3f})"
        )
        annotations.append({
            "x": high, "y": 1.03, "xref": "x", "yref": "paper",
            "text": high_label, "showarrow": False,
            "font": {"color": palette["high"], "size": 11},
            "xanchor": "left", "yanchor": "bottom",
        })

    if top_k_cutoff is not None:
        fig.add_vline(x=float(top_k_cutoff), line_dash="dash", line_color=palette["trend"], line_width=1.8)
        if risk_cutoffs is None or abs(float(top_k_cutoff) - float(risk_cutoffs["High"])) >= 0.004:
            annotations.append({
                "x": float(top_k_cutoff), "y": 0.90, "xref": "x", "yref": "paper",
                "text": f"Top-K ({top_k_cutoff:.3f})", "showarrow": False,
                "font": {"color": palette["trend"], "size": 11},
                "xanchor": "left", "yanchor": "top",
            })

    apply_style(fig, height=340)
    fig.update_layout(
        hovermode="x",
        showlegend=False,
        margin={"l": 64, "r": 20, "t": 52, "b": 16},
        annotations=annotations,
    )
    fig.update_xaxes(title_text="Predicted theft probability", range=[0, x_upper])
    fig.update_yaxes(title_text="Number of meters")
    return fig


def audit_lift_chart(curve_df: pd.DataFrame, base_rate: float) -> go.Figure:
    """Hit rate across field-audit budgets K compared against random door-to-door checks."""
    palette = get_palette()
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=curve_df["budget"],
            y=curve_df["hit_rate"],
            mode="lines+markers",
            name="Model ranking",
            line={"color": palette["consumption"], "width": 2.4},
            marker={"size": 8, "color": palette["consumption"]},
            customdata=np.stack([curve_df["thieves_found"], curve_df["lift"]], axis=1),
            hovertemplate="Budget K=%{x}<br>Hit rate: %{y:.1%}<br>Thieves found: %{customdata[0]:.0f}<br>Lift: %{customdata[1]:.2f}x<extra></extra>",
        )
    )
    fig.add_hline(
        y=base_rate,
        line_dash="dash",
        line_color=palette["text secondary"],
        line_width=1.4,
        annotation_text=f"Random checks ({base_rate:.1%})",
        annotation_position="top right",
        annotation_font={"color": palette["text secondary"], "size": 11},
    )
    apply_style(fig, height=340)
    fig.update_xaxes(title_text="Inspection budget (top K meters)")
    fig.update_yaxes(title_text="Thief hit rate", tickformat=".0%")
    return fig


def risk_tier_chart(ranked_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart summarizing meter counts by risk tier."""
    palette = get_palette()
    tier_palette = {
        "High": palette["high"],
        "Watchlist": palette["watchlist"],
        "Low": palette["low"],
        "Pending cut-offs": palette["consumption"],
        "Not scorable": palette["text secondary"],
    }
    order = ["High", "Watchlist", "Low", "Pending cut-offs", "Not scorable"]
    counts = ranked_df["risk_level"].value_counts()
    tiers = [t for t in order if t in counts.index][::-1]
    vals = [int(counts[t]) for t in tiers]
    colors = [tier_palette.get(t, palette["consumption"]) for t in tiers]
    max_val = max(vals) if vals else 1

    fig = go.Figure(
        go.Bar(
            x=vals,
            y=tiers,
            orientation="h",
            marker={"color": colors},
            text=[f"{v:,}" for v in vals],
            textposition="outside",
            textfont={"color": palette["text"]},
            cliponaxis=False,
            hovertemplate="%{y}: %{x:,} meters<extra></extra>",
            showlegend=False,
        )
    )
    apply_style(fig, height=340)
    fig.update_layout(hovermode="closest", margin={"l": 64, "r": 48, "t": 32, "b": 16})
    fig.update_xaxes(title_text="Meters", range=[0, max_val * 1.24], showgrid=True, gridcolor=palette["grid"])
    fig.update_yaxes(showgrid=False, rangemode="normal")
    return fig
