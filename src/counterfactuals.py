"""Fast vectorized counterfactual 'What-If' explanation for flagged meters."""
from __future__ import annotations

import numpy as np

ACTIONABLE_FEATURES: tuple[str, ...] = (
    "drop_recovery_index",
    "tmp_post_drop_ratio",
    "tmp_max_drop_cusum",
    "v3_below_half_ratio",
    "drop_longest_low_run",
    "raw_missing_ratio",
    "tmp_yoy_max_drop",
    "lvl_vol_30d",
    "v3_n_drop_episodes",
    "v3_rolling30_min_ratio",
)


def _score_candidates(
    base_candidates: np.ndarray,
    model,
    n_model_features: int,
    n_base_cols: int,
    unsup_featurizer=None,
) -> np.ndarray:
    if n_model_features <= n_base_cols:
        X_in = base_candidates[:, :n_model_features]
    elif unsup_featurizer is not None:
        X_in = unsup_featurizer.transform(base_candidates)[:, :n_model_features]
    else:
        raise ValueError("unsup_featurizer required when n_model_features exceeds base feature count.")
    return np.asarray(model.predict_proba(X_in)[:, 1], dtype=np.float64)


def generate_counterfactual(
    x_base_row: np.ndarray,
    model,
    n_model_features: int,
    base_feature_names: tuple[str, ...] | list[str],
    honest_medians: dict[str, float],
    risk_cutoffs: dict[str, float],
    feature_labels: dict[str, str],
    unsup_featurizer=None,
) -> dict[str, object]:
    """Find minimal 1- or 2-feature behavioral changes lowering risk below Watchlist."""
    x_base = np.nan_to_num(np.asarray(x_base_row, dtype=np.float64).ravel(), nan=0.0, posinf=0.0, neginf=0.0)
    n_base_cols = len(base_feature_names)
    col_to_idx = {name: i for i, name in enumerate(base_feature_names)}
    watch_thr = float(risk_cutoffs.get("Watchlist", 0.18))

    cur_prob = float(
        _score_candidates(
            x_base.reshape(1, -1),
            model,
            n_model_features,
            n_base_cols,
            unsup_featurizer,
        )[0]
    )

    if cur_prob < watch_thr:
        return {
            "already_low": True,
            "flipped_to_low": True,
            "current_probability": round(cur_prob, 5),
            "counterfactual_probability": round(cur_prob, 5),
            "risk_reduction": 0.0,
            "target_threshold": round(watch_thr, 4),
            "changes": [],
            "summary": "Meter is already in the Low risk tier.",
        }

    # Gather actionable indices that actually differ from honest medians
    actionable = []
    for feat in ACTIONABLE_FEATURES:
        if feat in col_to_idx and feat in honest_medians:
            idx = col_to_idx[feat]
            med = float(honest_medians[feat])
            if abs(float(x_base[idx]) - med) > 1e-6:
                actionable.append((feat, idx, float(x_base[idx]), med))

    if not actionable:
        return {
            "already_low": False,
            "flipped_to_low": False,
            "current_probability": round(cur_prob, 5),
            "counterfactual_probability": round(cur_prob, 5),
            "risk_reduction": 0.0,
            "target_threshold": round(watch_thr, 4),
            "changes": [],
            "summary": "No actionable feature difference found relative to typical honest meters.",
        }

    # Stage 1: Single-feature search across 4 interpolation fractions
    fractions = (0.25, 0.50, 0.75, 1.00)
    cand_rows: list[np.ndarray] = []
    cand_meta: list[tuple[list[tuple[str, int, float, float]], float]] = []

    for feat, idx, cur_v, med_v in actionable:
        for frac in fractions:
            row = x_base.copy()
            new_v = cur_v + frac * (med_v - cur_v)
            row[idx] = new_v
            cand_rows.append(row)
            cand_meta.append(([(feat, idx, cur_v, new_v)], frac))

    probs_1 = _score_candidates(np.vstack(cand_rows), model, n_model_features, n_base_cols, unsup_featurizer)

    # Check if any 1-feature edit flips below Watchlist
    flipped_1 = [i for i, p in enumerate(probs_1) if p < watch_thr]
    best_meta = None
    best_prob = cur_prob
    flipped = False

    if flipped_1:
        best_i = min(flipped_1, key=lambda i: (cand_meta[i][1], probs_1[i]))
        best_meta = cand_meta[best_i][0]
        best_prob = float(probs_1[best_i])
        flipped = True
    else:
        # Track best 1-feature fallback
        best_1_i = int(np.argmin(probs_1))
        best_meta = cand_meta[best_1_i][0]
        best_prob = float(probs_1[best_1_i])

        # Stage 2: 2-feature combinations among top 6 most impactful actionable features
        best_per_feat: dict[str, tuple[float, tuple[str, int, float, float]]] = {}
        for i, (changes_list, _) in enumerate(cand_meta):
            f_name = changes_list[0][0]
            p_val = float(probs_1[i])
            if f_name not in best_per_feat or p_val < best_per_feat[f_name][0]:
                best_per_feat[f_name] = (p_val, changes_list[0])
        top_feats = [v[1] for v in sorted(best_per_feat.values(), key=lambda x: x[0])[:6]]

        if len(top_feats) >= 2:
            cand2_rows: list[np.ndarray] = []
            cand2_meta: list[tuple[list[tuple[str, int, float, float]], float]] = []
            for a_i in range(len(top_feats)):
                f1, idx1, cur1, _ = top_feats[a_i]
                med1 = float(honest_medians[f1])
                for b_i in range(a_i + 1, len(top_feats)):
                    f2, idx2, cur2, _ = top_feats[b_i]
                    med2 = float(honest_medians[f2])
                    for fr1 in (0.50, 1.00):
                        for fr2 in (0.50, 1.00):
                            row = x_base.copy()
                            new1 = cur1 + fr1 * (med1 - cur1)
                            new2 = cur2 + fr2 * (med2 - cur2)
                            row[idx1] = new1
                            row[idx2] = new2
                            cand2_rows.append(row)
                            cand2_meta.append(([(f1, idx1, cur1, new1), (f2, idx2, cur2, new2)], fr1 + fr2))

            probs_2 = _score_candidates(np.vstack(cand2_rows), model, n_model_features, n_base_cols, unsup_featurizer)
            flipped_2 = [i for i, p in enumerate(probs_2) if p < watch_thr]
            if flipped_2:
                best_i2 = min(flipped_2, key=lambda i: (cand2_meta[i][1], probs_2[i]))
                best_meta = cand2_meta[best_i2][0]
                best_prob = float(probs_2[best_i2])
                flipped = True
            else:
                best_i2 = int(np.argmin(probs_2))
                if float(probs_2[best_i2]) < best_prob:
                    best_meta = cand2_meta[best_i2][0]
                    best_prob = float(probs_2[best_i2])

    changes_out = []
    clauses = []
    for feat, _, cur_v, sug_v in (best_meta or []):
        lbl = feature_labels.get(feat, feat)
        changes_out.append({
            "feature": feat,
            "label": lbl,
            "current_value": round(float(cur_v), 3),
            "suggested_value": round(float(sug_v), 3),
        })
        clauses.append(f"{lbl} ({cur_v:.2f} → {sug_v:.2f})")

    if clauses:
        tier_msg = "Low" if flipped else "still Watchlist/High"
        summary = (
            f"Adjusting {' and '.join(clauses)} shifts predicted risk from "
            f"{cur_prob:.1%} to {best_prob:.1%} ({tier_msg})."
        )
    else:
        summary = "No significant counterfactual risk reduction available."

    return {
        "already_low": False,
        "flipped_to_low": flipped,
        "current_probability": round(cur_prob, 5),
        "counterfactual_probability": round(best_prob, 5),
        "risk_reduction": round(max(0.0, cur_prob - best_prob), 5),
        "target_threshold": round(watch_thr, 4),
        "changes": changes_out,
        "summary": summary,
    }
