"""The classifiers that are compared, from trivial baselines to a feature-based model.

Each :class:`ModelSpec` names the feature groups a model may see and builds a fresh,
unfitted scikit-learn estimator. Building a new estimator for every fold guarantees no state
leaks between folds.

The baselines answer the question "is the model learning anything beyond the verb?". If each
verb mostly occurs with one sense, the majority-per-verb baseline is already strong, and it is
the one a model has to beat.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol, Self

from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

Features = Mapping[str, str]


class Classifier(Protocol):
    """What :mod:`modalsense.evaluate` needs from a model: scikit-learn's ``fit``/``predict``.

    scikit-learn has no type annotations, so this states the contract explicitly instead of
    typing models as ``Any``.
    """

    def fit(self, X: Sequence[Features], y: Sequence[str]) -> object:
        """Train on feature dictionaries and sense labels."""
        ...

    def predict(self, X: Sequence[Features]) -> Iterable[object]:
        """Predict one sense label per feature dictionary."""
        ...


class MajorityPerVerbClassifier(ClassifierMixin, BaseEstimator):  # type: ignore[misc]
    """Predict the most frequent training sense of each modal verb.

    Verbs not seen in training get the overall most frequent sense. Ties are broken by the
    label's sort order, so results do not depend on input order.
    """

    def fit(self, X: Sequence[Features], y: Sequence[str]) -> Self:
        """Count senses per verb."""
        counts: dict[str, Counter[str]] = defaultdict(Counter)
        for features, label in zip(X, y, strict=True):
            counts[features["verb"]][label] += 1
        self.by_verb_ = {verb: _most_common(c) for verb, c in counts.items()}
        self.default_ = _most_common(Counter(y))
        self.classes_ = sorted(set(y))
        return self

    def predict(self, X: Sequence[Features]) -> list[str]:
        """Look up each verb's majority sense."""
        return [self.by_verb_.get(features["verb"], self.default_) for features in X]


def _most_common(counts: Counter[str]) -> str:
    return min(counts, key=lambda label: (-counts[label], label))


@dataclass(frozen=True)
class ModelSpec:
    """A named model: which feature groups it sees and how to build it."""

    name: str
    feature_groups: tuple[str, ...]
    build: Callable[[], Classifier]


def _logistic_regression(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("onehot", DictVectorizer()),
            # Balanced weights so the rarer senses are not ignored. Macro-F1 rewards this.
            (
                "classifier",
                LogisticRegression(class_weight="balanced", max_iter=5000, random_state=seed),
            ),
        ]
    )


def default_models(seed: int = 0) -> list[ModelSpec]:
    """The models reported in ``results/``: two baselines and a feature ablation."""
    return [
        ModelSpec(
            "majority",
            ("verb",),
            lambda: DummyClassifier(strategy="most_frequent"),
        ),
        ModelSpec("majority-per-verb", ("verb",), MajorityPerVerbClassifier),
        ModelSpec("logreg: verb+syntax", ("verb", "syntax"), lambda: _logistic_regression(seed)),
        ModelSpec("logreg: verb+context", ("verb", "context"), lambda: _logistic_regression(seed)),
        ModelSpec(
            "logreg: all features",
            ("verb", "syntax", "context"),
            lambda: _logistic_regression(seed),
        ),
    ]
