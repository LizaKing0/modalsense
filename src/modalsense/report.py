"""Write evaluation results as machine-readable JSON and a human-readable Markdown report.

Only aggregate numbers are written by default. The corpus may not be redistributed, and
sentences are corpus text, so the per-instance error file is opt-in (``include_text``) and
ignored by git.
"""

from __future__ import annotations

import csv
import json
import platform
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

from modalsense.evaluate import LABELS, ModelResult
from modalsense.features import Instance


@dataclass(frozen=True)
class RunInfo:
    """Everything needed to reproduce a run, recorded next to its results."""

    n_splits: int
    seed: int
    spacy_model: str
    n_documents: int
    n_instances: int


def environment(spacy_model: str) -> dict[str, str]:
    """Versions of the software that produced the numbers."""
    import spacy

    model_meta = spacy.util.get_package_version(spacy_model) or "unknown"
    return {
        "python": platform.python_version(),
        "modalsense": version("modalsense"),
        "spacy": version("spacy"),
        spacy_model: model_meta,
        "scikit-learn": version("scikit-learn"),
    }


def write_metrics(
    path: Path, info: RunInfo, instances: Sequence[Instance], results: Sequence[ModelResult]
) -> None:
    """Write ``metrics.json``: run settings, environment, data summary and all scores."""
    payload: dict[str, Any] = {
        "run": asdict(info),
        "environment": environment(info.spacy_model),
        "data": {
            "senses": dict(sorted(Counter(i.sense.value for i in instances).items())),
            "verbs": dict(sorted(Counter(i.verb for i in instances).items())),
        },
        "labels": list(LABELS),
        "models": [
            {
                **{k: v for k, v in asdict(r).items() if k != "predictions"},
                "macro_f1": r.macro_f1,
                "macro_f1_sd": r.macro_f1_sd,
                "accuracy": r.accuracy,
            }
            for r in results
        ],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def render_report(info: RunInfo, results: Sequence[ModelResult]) -> str:
    """Render the Markdown report: model comparison, then a closer look at the best model."""
    best = max(results, key=lambda r: r.macro_f1)
    baseline = next((r for r in results if r.name == "majority-per-verb"), None)

    sections = [
        "# Modal sense classification results",
        f"{info.n_instances} modals in {info.n_documents} documents. "
        f"{info.n_splits}-fold cross-validation grouped by document and stratified by sense "
        f"(seed {info.seed}). Parser: `{info.spacy_model}`. "
        "Mean ± standard deviation over folds.",
        "## Model comparison",
        _table(
            ["Model", "Features", "Macro-F1", "Accuracy"],
            [
                [
                    r.name,
                    ", ".join(r.feature_groups),
                    f"{r.macro_f1:.3f} ± {r.macro_f1_sd:.3f}",
                    f"{r.accuracy:.3f}",
                ]
                for r in results
            ],
        ),
        f"## Best model: {best.name}",
        "### Per sense (pooled out-of-fold predictions)",
        _table(
            ["Sense", "Precision", "Recall", "F1", "Support"],
            [
                [
                    label,
                    f"{s['precision']:.3f}",
                    f"{s['recall']:.3f}",
                    f"{s['f1']:.3f}",
                    int(s["support"]),
                ]
                for label, s in best.per_class.items()
            ],
        ),
        "### Confusion matrix (rows: gold, columns: predicted)",
        _table(
            ["", *LABELS], [[gold, *row] for gold, row in zip(LABELS, best.confusion, strict=True)]
        ),
    ]
    if baseline is not None:
        sections += [
            "### Accuracy per verb",
            _table(
                ["Verb", "n", baseline.name, best.name],
                [
                    [
                        verb,
                        int(scores["n"]),
                        f"{baseline.per_verb[verb]['accuracy']:.3f}",
                        f"{scores['accuracy']:.3f}",
                    ]
                    for verb, scores in best.per_verb.items()
                ],
            ),
        ]
    return "\n\n".join(sections) + "\n"


def write_errors(path: Path, instances: Sequence[Instance], predictions: Sequence[str]) -> None:
    """Write misclassified instances with their sentence, for local error analysis only."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["doc_id", "start", "verb", "gold", "predicted", "sentence"])
        for instance, predicted in zip(instances, predictions, strict=True):
            if predicted != instance.sense.value:
                writer.writerow(
                    [
                        instance.doc_id,
                        instance.start,
                        instance.verb,
                        instance.sense.value,
                        predicted,
                        " ".join(instance.sentence.split()),
                    ]
                )
