"""Picklable Semi-Supervised and Unsupervised classical ML classifiers for Smart Meter Watchdog."""
from __future__ import annotations

from typing import Literal

import numpy as np
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PowerTransformer, StandardScaler
from sklearn.semi_supervised import LabelSpreading, SelfTrainingClassifier
from xgboost import XGBClassifier

from src.conformal import MondrianConformalClassifier
from src.ensemble_v4 import SeedBaggedClassifier


def make_lgbm(seed: int = 42, n_jobs: int = -1, **overrides) -> LGBMClassifier:
    params: dict[str, object] = dict(
        n_estimators=250,
        learning_rate=0.03,
        num_leaves=15,
        max_depth=4,
        min_child_samples=35,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        random_state=seed,
        verbose=-1,
        n_jobs=n_jobs,
    )
    params.update(overrides)
    return LGBMClassifier(**params)


def make_catboost(seed: int = 42, thread_count: int = -1, iterations: int = 400) -> CatBoostClassifier:
    return CatBoostClassifier(
        iterations=iterations,
        learning_rate=0.03,
        depth=4,
        l2_leaf_reg=6.0,
        subsample=0.8,
        random_seed=seed,
        allow_writing_files=False,
        verbose=0,
        thread_count=thread_count,
    )


def make_xgb(seed: int = 42, n_jobs: int = -1) -> XGBClassifier:
    return XGBClassifier(
        n_estimators=250,
        learning_rate=0.03,
        max_depth=3,
        min_child_weight=12,
        subsample=0.8,
        colsample_bytree=0.7,
        reg_alpha=1.0,
        reg_lambda=5.0,
        eval_metric="logloss",
        random_state=seed,
        n_jobs=n_jobs,
    )


def make_hgb(seed: int = 42) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.04,
        max_leaf_nodes=15,
        min_samples_leaf=35,
        l2_regularization=5.0,
        random_state=seed,
    )


def make_logreg(c_val: float = 0.15, seed: int = 42):
    return make_pipeline(
        PowerTransformer(),
        LogisticRegression(C=c_val, max_iter=1000, random_state=seed),
    )


def fit_with_weight(est, X: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None):
    """Fit an estimator or sklearn Pipeline passing sample_weight to the final step."""
    if sample_weight is None:
        est.fit(X, y)
        return est
    if hasattr(est, "named_steps"):
        last_name = list(est.named_steps.keys())[-1]
        est.fit(X, y, **{f"{last_name}__sample_weight": sample_weight})
    else:
        est.fit(X, y, sample_weight=sample_weight)
    return est


def set_single_thread(obj: object, visited: set[int] | None = None) -> None:
    """Recursively set n_jobs=1 and thread_count=1 across nested fitted models."""
    if obj is None:
        return
    if visited is None:
        visited = set()
    oid = id(obj)
    if oid in visited:
        return
    visited.add(oid)

    for attr in ("n_jobs", "thread_count"):
        if hasattr(obj, attr):
            try:
                setattr(obj, attr, 1)
            except Exception:
                pass

    for attr in (
        "estimator",
        "estimator_",
        "base_estimator",
        "final_estimator_",
        "meta_learner_",
        "meta_learner",
        "model_",
        "calibrator_",
        "scaler_",
        "clf_",
        "named_estimators_",
        "named_steps",
    ):
        if hasattr(obj, attr):
            val = getattr(obj, attr)
            if isinstance(val, dict):
                for sub in val.values():
                    set_single_thread(sub, visited)
            else:
                set_single_thread(val, visited)

    for list_attr in (
        "estimators",
        "estimators_",
        "calibrated_classifiers_",
        "steps",
        "models",
        "base_learners_",
        "tab_learners",
    ):
        if hasattr(obj, list_attr):
            items = getattr(obj, list_attr)
            if isinstance(items, (list, tuple)):
                for item in items:
                    if isinstance(item, tuple) and len(item) == 2:
                        set_single_thread(item[1], visited)
                    else:
                        set_single_thread(item, visited)


def conformal_select_pseudo_labels(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_unlab: np.ndarray | None,
    alpha_ssl: float = 0.05,
    max_honest: int = 1200,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Select strict Mondrian conformal singleton pseudo-labels from the unlabelled pool."""
    if X_unlab is None or len(X_unlab) == 0:
        return np.empty(0, dtype=int), np.empty(0, dtype=int), 0, 0

    inner_skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=random_state)
    oof_tr = np.zeros(len(y_tr), dtype=np.float64)
    for itr, iva in inner_skf.split(X_tr, y_tr):
        lgb = make_lgbm(seed=random_state)
        cb = make_catboost(seed=random_state)
        lgb.fit(X_tr[itr], y_tr[itr])
        cb.fit(X_tr[itr], y_tr[itr])
        oof_tr[iva] = 0.5 * lgb.predict_proba(X_tr[iva])[:, 1] + 0.5 * cb.predict_proba(X_tr[iva])[:, 1]

    lgb_full = make_lgbm(seed=random_state).fit(X_tr, y_tr)
    cb_full = make_catboost(seed=random_state).fit(X_tr, y_tr)
    p_unlab = 0.5 * lgb_full.predict_proba(X_unlab)[:, 1] + 0.5 * cb_full.predict_proba(X_unlab)[:, 1]

    conf = MondrianConformalClassifier(default_alpha=alpha_ssl).fit(y_tr, oof_tr)
    p0, p1 = conf._p_values_arr(p_unlab)
    theft_mask = (p0 <= alpha_ssl) & (p1 > alpha_ssl)
    honest_mask = (p0 > alpha_ssl) & (p1 <= alpha_ssl)

    theft_idx = np.flatnonzero(theft_mask)
    honest_idx_all = np.flatnonzero(honest_mask)
    if len(honest_idx_all) > max_honest:
        honest_order = np.argsort(p_unlab[honest_idx_all])[:max_honest]
        honest_idx = honest_idx_all[honest_order]
    else:
        honest_idx = honest_idx_all

    sel_idx = np.concatenate([theft_idx, honest_idx])
    sel_y = np.concatenate([np.ones(len(theft_idx), dtype=int), np.zeros(len(honest_idx), dtype=int)])
    return sel_idx, sel_y, int(len(theft_idx)), int(len(honest_idx))


def _build_augmented_matrix(
    X_lab: np.ndarray,
    y_lab: np.ndarray,
    X_unlab: np.ndarray | None,
    alpha_ssl: float,
    max_honest: int,
    sample_weight_pseudo: float,
    random_state: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int]:
    sel_idx, sel_y, n_t, n_h = conformal_select_pseudo_labels(
        X_lab, y_lab, X_unlab, alpha_ssl=alpha_ssl, max_honest=max_honest, random_state=random_state
    )
    if len(sel_idx) == 0 or X_unlab is None:
        return (
            np.asarray(X_lab, dtype=np.float64),
            np.asarray(y_lab, dtype=int),
            np.ones(len(y_lab), dtype=np.float64),
            0,
            0,
        )
    X_aug = np.vstack([np.asarray(X_lab, dtype=np.float64), np.asarray(X_unlab[sel_idx], dtype=np.float64)])
    y_aug = np.concatenate([np.asarray(y_lab, dtype=int), sel_y])
    w_aug = np.concatenate([
        np.ones(len(y_lab), dtype=np.float64),
        np.full(len(sel_idx), float(sample_weight_pseudo), dtype=np.float64),
    ])
    return X_aug, y_aug, w_aug, n_t, n_h


class ConformalSSLSingleEstimator(BaseEstimator, ClassifierMixin):
    """3-seed bagged LightGBM or CatBoost trained with conformal-filtered pseudo-labels."""

    def __init__(
        self,
        base_kind: Literal["lgbm", "catboost"] = "lgbm",
        alpha_ssl: float = 0.05,
        sample_weight_pseudo: float = 0.35,
        max_honest: int = 1200,
        seeds: tuple[int, ...] = (42, 137, 2025),
        calibrate: bool = True,
    ) -> None:
        self.base_kind = base_kind
        self.alpha_ssl = float(alpha_ssl)
        self.sample_weight_pseudo = float(sample_weight_pseudo)
        self.max_honest = int(max_honest)
        self.seeds = tuple(seeds)
        self.calibrate = bool(calibrate)

    def _make_base(self, seed: int):
        if self.base_kind == "catboost":
            return make_catboost(seed=seed)
        return make_lgbm(seed=seed)

    @staticmethod
    def _logit(p: np.ndarray) -> np.ndarray:
        clipped = np.clip(p, 1e-6, 1.0 - 1e-6)
        return np.log(clipped / (1.0 - clipped)).reshape(-1, 1)

    def fit(self, X_lab: np.ndarray, y_lab: np.ndarray, X_unlab: np.ndarray | None = None) -> "ConformalSSLSingleEstimator":
        X_arr = np.asarray(X_lab, dtype=np.float64)
        y_arr = np.asarray(y_lab, dtype=int)
        X_aug, y_aug, w_aug, n_t, n_h = _build_augmented_matrix(
            X_arr,
            y_arr,
            X_unlab,
            alpha_ssl=self.alpha_ssl,
            max_honest=self.max_honest,
            sample_weight_pseudo=self.sample_weight_pseudo,
            random_state=self.seeds[0],
        )
        self.pseudo_counts_ = (n_t, n_h)
        self.classes_ = np.array([0, 1], dtype=int)

        if self.calibrate:
            inner = StratifiedKFold(n_splits=3, shuffle=True, random_state=self.seeds[0])
            oof_raw = np.zeros(len(y_aug), dtype=np.float64)
            for itr, iva in inner.split(X_aug, y_aug):
                est = fit_with_weight(self._make_base(self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
                oof_raw[iva] = est.predict_proba(X_aug[iva])[:, 1]
            self.calibrator_ = LogisticRegression(C=1.0, max_iter=1000, random_state=self.seeds[0])
            self.calibrator_.fit(self._logit(oof_raw[: len(y_arr)]), y_arr)
        else:
            self.calibrator_ = None

        models = []
        for sd in self.seeds:
            est = fit_with_weight(self._make_base(sd), X_aug, y_aug, w_aug)
            models.append(est)
        self.model_ = SeedBaggedClassifier(models)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        raw_p = self.model_.predict_proba(np.asarray(X, dtype=np.float64))[:, 1]
        if self.calibrator_ is not None:
            p = self.calibrator_.predict_proba(self._logit(raw_p))[:, 1]
        else:
            p = raw_p
        p = np.clip(np.asarray(p, dtype=np.float64), 0.0, 1.0)
        return np.column_stack([1.0 - p, p])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class ConformalSSLStackClassifier(BaseEstimator, ClassifierMixin):
    """5-family OOF stacking ensemble trained on labelled meters + conformal-filtered pseudo-labels."""

    def __init__(
        self,
        alpha_ssl: float = 0.05,
        sample_weight_pseudo: float = 0.35,
        max_honest: int = 1200,
        seeds: tuple[int, ...] = (42, 137, 2025),
    ) -> None:
        self.alpha_ssl = float(alpha_ssl)
        self.sample_weight_pseudo = float(sample_weight_pseudo)
        self.max_honest = int(max_honest)
        self.seeds = tuple(seeds)

    def fit(self, X_lab: np.ndarray, y_lab: np.ndarray, X_unlab: np.ndarray | None = None) -> "ConformalSSLStackClassifier":
        X_arr = np.asarray(X_lab, dtype=np.float64)
        y_arr = np.asarray(y_lab, dtype=int)
        X_aug, y_aug, w_aug, n_t, n_h = _build_augmented_matrix(
            X_arr,
            y_arr,
            X_unlab,
            alpha_ssl=self.alpha_ssl,
            max_honest=self.max_honest,
            sample_weight_pseudo=self.sample_weight_pseudo,
            random_state=self.seeds[0],
        )
        self.pseudo_counts_ = (n_t, n_h)
        self.classes_ = np.array([0, 1], dtype=int)

        inner = StratifiedKFold(n_splits=3, shuffle=True, random_state=self.seeds[0])
        meta_oof = np.zeros((len(y_aug), 5), dtype=np.float64)
        for itr, iva in inner.split(X_aug, y_aug):
            m_lgb = fit_with_weight(make_lgbm(seed=self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
            m_cb = fit_with_weight(make_catboost(seed=self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
            m_xgb = fit_with_weight(make_xgb(seed=self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
            m_hgb = fit_with_weight(make_hgb(seed=self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
            m_lr = fit_with_weight(make_logreg(0.15, seed=self.seeds[0]), X_aug[itr], y_aug[itr], w_aug[itr])
            meta_oof[iva, 0] = m_lgb.predict_proba(X_aug[iva])[:, 1]
            meta_oof[iva, 1] = m_cb.predict_proba(X_aug[iva])[:, 1]
            meta_oof[iva, 2] = m_xgb.predict_proba(X_aug[iva])[:, 1]
            meta_oof[iva, 3] = m_hgb.predict_proba(X_aug[iva])[:, 1]
            meta_oof[iva, 4] = m_lr.predict_proba(X_aug[iva])[:, 1]

        # Fit meta-learner strictly on true labelled rows so calibration matches real grid odds
        self.meta_learner_ = LogisticRegression(C=0.5, max_iter=1000, random_state=self.seeds[0])
        self.meta_learner_.fit(meta_oof[: len(y_arr)], y_arr)

        f_lgb = SeedBaggedClassifier([
            fit_with_weight(make_lgbm(seed=sd), X_aug, y_aug, w_aug) for sd in self.seeds
        ])
        f_cb = SeedBaggedClassifier([
            fit_with_weight(make_catboost(seed=sd), X_aug, y_aug, w_aug) for sd in self.seeds
        ])
        f_xgb = SeedBaggedClassifier([
            fit_with_weight(make_xgb(seed=sd), X_aug, y_aug, w_aug) for sd in self.seeds
        ])
        f_hgb = fit_with_weight(make_hgb(seed=self.seeds[0]), X_aug, y_aug, w_aug)
        f_lr = fit_with_weight(make_logreg(0.15, seed=self.seeds[0]), X_aug, y_aug, w_aug)
        self.base_learners_ = [f_lgb, f_cb, f_xgb, f_hgb, f_lr]
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X, dtype=np.float64)
        meta_X = np.column_stack([m.predict_proba(X_arr)[:, 1] for m in self.base_learners_])
        probs = np.clip(self.meta_learner_.predict_proba(meta_X)[:, 1], 0.0, 1.0)
        return np.column_stack([1.0 - probs, probs])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class GraphLabelSpreadingClassifier(BaseEstimator, ClassifierMixin):
    """Graph-based Label Spreading over PowerTransformer-scaled labelled + unlabelled nodes."""

    def __init__(
        self,
        n_neighbors: int = 50,
        alpha: float = 0.5,
        max_iter: int = 100,
        max_unlabelled: int = 4000,
        random_state: int = 42,
    ) -> None:
        self.n_neighbors = int(n_neighbors)
        self.alpha = float(alpha)
        self.max_iter = int(max_iter)
        self.max_unlabelled = int(max_unlabelled)
        self.random_state = int(random_state)

    @staticmethod
    def _clean_scaled(arr: np.ndarray) -> np.ndarray:
        return np.clip(np.nan_to_num(arr, nan=0.0, posinf=15.0, neginf=-15.0), -15.0, 15.0)

    def fit(self, X_lab: np.ndarray, y_lab: np.ndarray, X_unlab: np.ndarray | None = None) -> "GraphLabelSpreadingClassifier":
        X_arr = np.asarray(X_lab, dtype=np.float64)
        y_arr = np.asarray(y_lab, dtype=int)
        self.prior_ = float(np.mean(y_arr)) if len(y_arr) > 0 else 0.09
        self.classes_ = np.array([0, 1], dtype=int)

        if X_unlab is not None and len(X_unlab) > 0:
            X_u = np.asarray(X_unlab, dtype=np.float64)
            if len(X_u) > self.max_unlabelled:
                rng = np.random.default_rng(self.random_state)
                pick = rng.choice(len(X_u), size=self.max_unlabelled, replace=False)
                X_u = X_u[pick]
            X_graph = np.vstack([X_arr, X_u])
            y_graph = np.concatenate([y_arr, np.full(len(X_u), -1, dtype=int)])
        else:
            X_graph = X_arr
            y_graph = y_arr

        self.scaler_ = PowerTransformer()
        X_scaled = self._clean_scaled(self.scaler_.fit_transform(X_graph))
        k_eff = max(2, min(self.n_neighbors, len(X_scaled) - 1))
        self.clf_ = LabelSpreading(
            kernel="knn",
            n_neighbors=k_eff,
            alpha=self.alpha,
            max_iter=self.max_iter,
            n_jobs=1,
        )
        self.clf_.fit(X_scaled, y_graph)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.nan_to_num(np.asarray(X, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
        X_scaled = self._clean_scaled(self.scaler_.transform(X_arr))
        raw = self.clf_.predict_proba(X_scaled)
        p = np.asarray(raw[:, 1], dtype=np.float64)
        bad = ~np.isfinite(p)
        if bad.any():
            p = np.where(bad, self.prior_, p)
        p = np.clip(p, 0.0, 1.0)
        return np.column_stack([1.0 - p, p])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class SelfTrainingSSLClassifier(BaseEstimator, ClassifierMixin):
    """Wrapper Self-Training SSL around regularized LightGBM on labelled + unlabelled pools."""

    def __init__(
        self,
        threshold: float = 0.85,
        max_iter: int = 5,
        random_state: int = 42,
    ) -> None:
        self.threshold = float(threshold)
        self.max_iter = int(max_iter)
        self.random_state = int(random_state)

    def fit(self, X_lab: np.ndarray, y_lab: np.ndarray, X_unlab: np.ndarray | None = None) -> "SelfTrainingSSLClassifier":
        X_arr = np.asarray(X_lab, dtype=np.float64)
        y_arr = np.asarray(y_lab, dtype=int)
        self.classes_ = np.array([0, 1], dtype=int)

        if X_unlab is not None and len(X_unlab) > 0:
            X_u = np.asarray(X_unlab, dtype=np.float64)
            X_comb = np.vstack([X_arr, X_u])
            y_comb = np.concatenate([y_arr, np.full(len(X_u), -1, dtype=int)])
        else:
            X_comb = X_arr
            y_comb = y_arr

        self.clf_ = SelfTrainingClassifier(
            estimator=make_lgbm(seed=self.random_state),
            threshold=self.threshold,
            max_iter=self.max_iter,
        )
        self.clf_.fit(X_comb, y_comb)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.nan_to_num(np.asarray(X, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
        p = np.clip(np.asarray(self.clf_.predict_proba(X_arr)[:, 1], dtype=np.float64), 0.0, 1.0)
        return np.column_stack([1.0 - p, p])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class UnsupervisedAnomalyClassifier(BaseEstimator, ClassifierMixin):
    """Label-free unsupervised anomaly detector (IsolationForest or LOF) outputting [0, 1] percentiles."""

    def __init__(
        self,
        method: Literal["iforest", "lof"] = "iforest",
        n_estimators: int = 200,
        n_neighbors: int = 100,
        random_state: int = 42,
    ) -> None:
        self.method = method
        self.n_estimators = int(n_estimators)
        self.n_neighbors = int(n_neighbors)
        self.random_state = int(random_state)

    def fit(self, X_lab: np.ndarray, y_lab: np.ndarray | None = None, X_unlab: np.ndarray | None = None) -> "UnsupervisedAnomalyClassifier":
        del y_lab  # strictly zero labels used
        X_fit = np.asarray(X_unlab if X_unlab is not None and len(X_unlab) > 0 else X_lab, dtype=np.float64)
        X_fit = np.nan_to_num(X_fit, nan=0.0, posinf=0.0, neginf=0.0)
        self.classes_ = np.array([0, 1], dtype=int)

        if self.method == "lof":
            self.scaler_ = StandardScaler()
            X_scaled = np.clip(np.nan_to_num(self.scaler_.fit_transform(X_fit), nan=0.0, posinf=15.0, neginf=-15.0), -15.0, 15.0)
            k_eff = max(2, min(self.n_neighbors, len(X_scaled) - 1))
            self.model_ = LocalOutlierFactor(n_neighbors=k_eff, novelty=True, n_jobs=1)
            self.model_.fit(X_scaled)
            raw_scores = -self.model_.decision_function(X_scaled)
        else:
            self.scaler_ = None
            max_samples = min(256, len(X_fit))
            self.model_ = IsolationForest(
                n_estimators=self.n_estimators,
                max_samples=max_samples,
                random_state=self.random_state,
                n_jobs=1,
            )
            self.model_.fit(X_fit)
            raw_scores = -self.model_.decision_function(X_fit)

        self.ref_scores_ = np.sort(np.asarray(raw_scores, dtype=np.float64))
        return self

    def decision_scores(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.nan_to_num(np.asarray(X, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
        if self.scaler_ is not None:
            X_in = np.clip(np.nan_to_num(self.scaler_.transform(X_arr), nan=0.0, posinf=15.0, neginf=-15.0), -15.0, 15.0)
        else:
            X_in = X_arr
        return -np.asarray(self.model_.decision_function(X_in), dtype=np.float64)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        scores = self.decision_scores(X)
        ranks = np.searchsorted(self.ref_scores_, scores, side="right")
        p = np.clip(ranks / max(len(self.ref_scores_), 1), 0.0, 1.0)
        return np.column_stack([1.0 - p, p])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)
