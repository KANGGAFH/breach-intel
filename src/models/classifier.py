"""
src/models/classifier.py — NLP breach classification model.
Uses TF-IDF + Logistic Regression (fast, interpretable, production-safe).
Can be swapped for a transformer with minimal changes.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from src.utils.logger import get_logger

logger = get_logger(__name__)

LABELS = ["real_breach", "suspicious", "irrelevant"]
LABEL_RISK_MAP = {
    "real_breach": "CRITICAL",
    "suspicious": "MEDIUM",
    "irrelevant": "LOW",
}


class BreachClassifier:
    """
    Thin wrapper around a sklearn Pipeline (TF-IDF + LogReg).
    Exposes train(), predict(), save(), load() for clean lifecycle management.
    """

    def __init__(self, model_path: Optional[str] = None) -> None:
        self.model_path = model_path or os.getenv("MODEL_PATH", "data/breach_classifier.joblib")
        self._pipeline: Optional[Pipeline] = None
        self._trained = False

    # ── Training ───────────────────────────────────────────────────────────

    def train(self, training_data_path: str = "data/training_data.json") -> dict:
        """
        Load labeled data, train, evaluate, and save the model.
        Returns a dict of evaluation metrics.
        """
        logger.info(f"[Model] Loading training data from {training_data_path}")
        X, y = self._load_dataset(training_data_path)

        if len(X) < 10:
            raise ValueError("Need at least 10 labeled samples to train.")

        logger.info(f"[Model] Dataset: {len(X)} samples | Labels: {dict(zip(*np.unique(y, return_counts=True)))}")

        # Build pipeline
        self._pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 3),     # unigrams, bigrams, trigrams
                        max_features=10_000,
                        sublinear_tf=True,       # dampen high-frequency terms
                        min_df=1,
                        analyzer="word",
                        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9_\-]{1,}\b",
                    ),
                ),
                (
                    "clf",
                    LogisticRegression(
                        C=5.0,
                        solver="lbfgs",
                        max_iter=500,
                        class_weight="balanced",  # handle class imbalance
                        random_state=42,
                    ),
                ),
            ]
        )

        # ── Cross-validation ───────────────────────────────────────────────
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        cv_scores = cross_val_score(self._pipeline, X, y, cv=cv, scoring="f1_weighted")
        logger.info(f"[Model] CV F1 (weighted): {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

        # ── Final split evaluation ─────────────────────────────────────────
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        self._pipeline.fit(X_train, y_train)
        y_pred = self._pipeline.predict(X_test)

        report = classification_report(y_test, y_pred, output_dict=True)
        logger.info(
            f"[Model] Test accuracy: {report['accuracy']:.4f}\n"
            + classification_report(y_test, y_pred)
        )

        # Retrain on full dataset for production
        self._pipeline.fit(X, y)
        self._trained = True

        self.save()

        return {
            "cv_f1_mean": float(cv_scores.mean()),
            "cv_f1_std": float(cv_scores.std()),
            "test_accuracy": float(report["accuracy"]),
            "samples": len(X),
        }

    # ── Inference ──────────────────────────────────────────────────────────

    def predict(self, text: str) -> dict:
        """
        Predict label and confidence for a single text.
        Returns: {"label": str, "confidence": float, "risk_level": str, "probabilities": dict}
        """
        if not self._trained or self._pipeline is None:
            self.load()

        proba = self._pipeline.predict_proba([text])[0]
        classes = self._pipeline.classes_
        label_idx = int(np.argmax(proba))
        label = classes[label_idx]
        confidence = float(proba[label_idx])

        return {
            "label": label,
            "confidence": confidence,
            "risk_level": LABEL_RISK_MAP.get(label, "LOW"),
            "probabilities": {cls: float(p) for cls, p in zip(classes, proba)},
        }

    def predict_batch(self, texts: list[str]) -> list[dict]:
        """Batch prediction — more efficient than calling predict() in a loop."""
        if not self._trained or self._pipeline is None:
            self.load()

        probas = self._pipeline.predict_proba(texts)
        classes = self._pipeline.classes_
        results = []

        for proba in probas:
            label_idx = int(np.argmax(proba))
            label = classes[label_idx]
            results.append(
                {
                    "label": label,
                    "confidence": float(proba[label_idx]),
                    "risk_level": LABEL_RISK_MAP.get(label, "LOW"),
                    "probabilities": {cls: float(p) for cls, p in zip(classes, proba)},
                }
            )

        return results

    # ── Persistence ────────────────────────────────────────────────────────

    def save(self) -> None:
        Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self._pipeline, self.model_path)
        logger.info(f"[Model] Saved to {self.model_path}")

    def load(self) -> None:
        if not Path(self.model_path).exists():
            raise FileNotFoundError(
                f"Model not found at {self.model_path}. "
                "Run `python scripts/train_model.py` first."
            )
        self._pipeline = joblib.load(self.model_path)
        self._trained = True
        logger.info(f"[Model] Loaded from {self.model_path}")

    # ── Helpers ────────────────────────────────────────────────────────────

    @staticmethod
    def _load_dataset(path: str) -> tuple[list[str], list[str]]:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        X = [item["text"] for item in data]
        y = [item["label"] for item in data]
        return X, y

    @property
    def is_ready(self) -> bool:
        return self._trained and self._pipeline is not None


# Module-level singleton — import and use directly
_classifier_instance: Optional[BreachClassifier] = None


def get_classifier() -> BreachClassifier:
    """Returns the module-level classifier singleton, loading if needed."""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = BreachClassifier()
        model_path = os.getenv("MODEL_PATH", "data/breach_classifier.joblib")
        if Path(model_path).exists():
            _classifier_instance.load()
        else:
            logger.warning(
                "[Model] No trained model found. "
                "Using default predictions until model is trained."
            )
    return _classifier_instance
