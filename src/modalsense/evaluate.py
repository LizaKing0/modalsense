"""Cross-validated evaluation that does not leak documents between train and test.

Modals in one document share an author, a topic and a writing style. If sentences from the
same article end up in both the training and the test fold, the model can score well by
recognising the article rather than the sense. Here folds are split by document
(:func:`document_folds`) and stratified by sense, so each fold still has every sense in roughly
the corpus proportion. Building the folds explicitly, rather than relying on a library default,
means the split does not depend on the order of the input.

All models are scored on the *same* folds, so differences between them are not caused by one
model getting easier splits. The main metric is macro-F1: the senses are imbalanced, and
accuracy would reward a model that ignores the rare ones.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypedDict

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedGroupKFold

from modalsense.ehost import Sense
from modalsense.features import Instance, select
from modalsense.models import ModelSpec

LABELS: tuple[str, ...] = tuple(sense.value for sense in Sense)

Fold = tuple[list[int], list[int]]


class ClassScores(TypedDict):
    """Scores for one sense on the pooled out-of-fold predictions."""

    precision: float
    recall: float
    f1: float
    support: int


class VerbScores(TypedDict):
    """Accuracy for one modal verb on the pooled out-of-fold predictions."""

    n: int
    accuracy: float


@dataclass(frozen=True)
class ModelResult:
    """Cross-validated scores for one model.

    ``fold_*`` hold one score per fold. Per-class scores, per-verb accuracy and the confusion
    matrix are computed on the pooled out-of-fold predictions, so every instance counts once.
    """

    name: str
    feature_groups: tuple[str, ...]
    fold_macro_f1: tuple[float, ...]
    fold_accuracy: tuple[float, ...]
    per_class: dict[str, ClassScores]
    per_verb: dict[str, VerbScores]
    confusion: tuple[tuple[int, ...], ...]
    predictions: tuple[str, ...]

    @property
    def macro_f1(self) -> float:
        """Mean macro-F1 over folds."""
        return statistics.fmean(self.fold_macro_f1)

    @property
    def macro_f1_sd(self) -> float:
        """Standard deviation of macro-F1 over folds."""
        return statistics.stdev(self.fold_macro_f1) if len(self.fold_macro_f1) > 1 else 0.0

    @property
    def accuracy(self) -> float:
        """Mean accuracy over folds."""
        return statistics.fmean(self.fold_accuracy)


def document_folds(instances: Sequence[Instance], n_splits: int, seed: int) -> list[Fold]:
    """Split instance indices into folds so that no document is in both train and test."""
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    labels = [i.sense.value for i in instances]
    groups = [i.doc_id for i in instances]
    return [
        (train.tolist(), test.tolist())
        for train, test in splitter.split(np.zeros(len(instances)), labels, groups)
    ]


def evaluate_model(
    spec: ModelSpec, instances: Sequence[Instance], folds: Sequence[Fold]
) -> ModelResult:
    """Train and test one model on every fold."""
    X = [select(i.features, spec.feature_groups) for i in instances]
    y = [i.sense.value for i in instances]

    predicted: list[str | None] = [None] * len(instances)
    fold_f1, fold_accuracy = [], []
    for train, test in folds:
        model = spec.build()
        model.fit([X[i] for i in train], [y[i] for i in train])
        fold_predictions = [str(p) for p in model.predict([X[i] for i in test])]
        fold_gold = [y[i] for i in test]
        fold_f1.append(
            float(
                f1_score(
                    fold_gold, fold_predictions, labels=LABELS, average="macro", zero_division=0
                )
            )
        )
        fold_accuracy.append(float(accuracy_score(fold_gold, fold_predictions)))
        for i, prediction in zip(test, fold_predictions, strict=True):
            predicted[i] = prediction

    if any(p is None for p in predicted):
        raise ValueError("the folds do not cover every instance exactly once")
    pooled = [str(p) for p in predicted]

    return ModelResult(
        name=spec.name,
        feature_groups=spec.feature_groups,
        fold_macro_f1=tuple(fold_f1),
        fold_accuracy=tuple(fold_accuracy),
        per_class=_per_class(y, pooled),
        per_verb=_per_verb([i.verb for i in instances], y, pooled),
        confusion=tuple(
            tuple(int(n) for n in row) for row in confusion_matrix(y, pooled, labels=list(LABELS))
        ),
        predictions=tuple(pooled),
    )


def evaluate(
    instances: Sequence[Instance], models: Sequence[ModelSpec], n_splits: int = 5, seed: int = 0
) -> list[ModelResult]:
    """Evaluate every model on the same document-grouped folds."""
    folds = document_folds(instances, n_splits, seed)
    return [evaluate_model(spec, instances, folds) for spec in models]


def _per_class(gold: Sequence[str], predicted: Sequence[str]) -> dict[str, ClassScores]:
    precision, recall, f1, support = precision_recall_fscore_support(
        gold, predicted, labels=list(LABELS), zero_division=0
    )
    return {
        label: ClassScores(precision=float(p), recall=float(r), f1=float(f), support=int(s))
        for label, p, r, f, s in zip(LABELS, precision, recall, f1, support, strict=True)
    }


def _per_verb(
    verbs: Sequence[str], gold: Sequence[str], predicted: Sequence[str]
) -> dict[str, VerbScores]:
    correct: dict[str, list[bool]] = defaultdict(list)
    for verb, g, p in zip(verbs, gold, predicted, strict=True):
        correct[verb].append(g == p)
    return {
        verb: VerbScores(n=len(hits), accuracy=sum(hits) / len(hits))
        for verb, hits in sorted(correct.items())
    }
