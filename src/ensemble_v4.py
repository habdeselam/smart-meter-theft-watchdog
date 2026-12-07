"""Picklable blended ensemble and thread-control helpers for classical ML v4 models."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin


def set_single_thread_recursive(estimator: object) -> None:
    """Force single-threaded predict paths on bundled tree models to keep latency low."""
    for attr in ("n_jobs", "thread_count"):
        if hasattr(estimator, attr):
            try:
                setattr(estimator, attr, 1)
            except Exception:
                pass
    if hasattr(estimator, "base_estimator") and estimator.base_estimator is not None:
        set_single_thread_recursive(estimator.base_estimator)
    if hasattr(estimator, "estimator") and estimator.estimator is not None:
        set_single_thread_recursive(estimator.estimator)
    if hasattr(estimator, "calibrated_classifiers_"):
        for c in estimator.calibrated_classifiers_:
            set_single_thread_recursive(c)
    if hasattr(estimator, "estimators_"):
        for e in estimator.estimators_:
            set_single_thread_recursive(e)
    if hasattr(estimator, "named_steps"):
        for step in estimator.named_steps.values():
            set_single_thread_recursive(step)
    if hasattr(estimator, "tab_learners"):
        for learners in estimator.tab_learners:
            if isinstance(learners, (list, tuple)):
                for m in learners:
                    set_single_thread_recursive(m)
            else:
                set_single_thread_recursive(learners)
    if hasattr(estimator, "rocket_learner") and estimator.rocket_learner is not None:
        set_single_thread_recursive(estimator.rocket_learner)
    if hasattr(estimator, "meta_learner") and estimator.meta_learner is not None:
        set_single_thread_recursive(estimator.meta_learner)


class SeedBaggedClassifier(BaseEstimator, ClassifierMixin):
    """Average predicted probabilities over multiple identically trained random seeds."""

    def __init__(self, models: list[object]) -> None:
        self.models = list(models)
        self.classes_ = np.array([0, 1], dtype=int)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        probs = np.mean([m.predict_proba(X)[:, 1] for m in self.models], axis=0)
        probs = np.clip(np.asarray(probs, dtype=np.float64), 0.0, 1.0)
        return np.column_stack([1.0 - probs, probs])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class BlendedStackEnsemble(BaseEstimator, ClassifierMixin):
    """Picklable multi-branch classical stack combining tabular features + MiniROCKET PPV."""

    def __init__(
        self,
        n_tab_features: int,
        tab_learners: list[object],
        meta_learner: object,
        rocket_learner: object | None = None,
    ) -> None:
        self.n_tab_features = int(n_tab_features)
        self.tab_learners = list(tab_learners)
        self.rocket_learner = rocket_learner
        self.meta_learner = meta_learner
        self.classes_ = np.array([0, 1], dtype=int)

    def predict_proba_split(self, X_tab: np.ndarray, X_rocket: np.ndarray | None = None) -> np.ndarray:
        tab_arr = np.asarray(X_tab, dtype=np.float64)[:, : self.n_tab_features]
        meta_cols = [m.predict_proba(tab_arr)[:, 1] for m in self.tab_learners]
        if self.rocket_learner is not None:
            if X_rocket is None:
                raise ValueError("X_rocket must be supplied when rocket_learner is enabled.")
            meta_cols.append(self.rocket_learner.predict_proba(np.asarray(X_rocket, dtype=np.float32))[:, 1])
        meta_X = np.column_stack(meta_cols)
        probs = np.clip(self.meta_learner.predict_proba(meta_X)[:, 1], 0.0, 1.0)
        return np.column_stack([1.0 - probs, probs])

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Accept either concatenated `[X_tab, X_rocket]` or split when rocket is None."""
        X_arr = np.asarray(X)
        if self.rocket_learner is None:
            return self.predict_proba_split(X_arr, None)
        if X_arr.shape[1] <= self.n_tab_features:
            raise ValueError(
                f"Expected combined matrix >= {self.n_tab_features + 1} columns, got {X_arr.shape[1]}."
            )
        return self.predict_proba_split(X_arr[:, : self.n_tab_features], X_arr[:, self.n_tab_features :])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)
