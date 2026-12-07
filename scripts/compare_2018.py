"""Compare the 2018 thesis features (Stanford CoreNLP) with the features modalsense computes.

The 2018 table is the output of the thesis notebooks: one row per modal, for the VCM documents
and for MASC. It contains corpus text, so it is not in the repository (ADR 0001); pass its path.
Only the VCM rows are used.

The script prints two Markdown tables:

1. **Agreement** per feature between 2018 and now, matched on document and character offset.
2. **Scores** of the same logistic regression on the same document-grouped folds, once with the
   2018 features and once with the current ones, so the parser is the only difference.

Usage::

    uv run python scripts/compare_2018.py data/all_features_experiment_data.tsv
    uv run python scripts/compare_2018.py data/all_features_experiment_data.tsv --examples 10

``--examples`` also lists the most frequent disagreements per feature. These are words from the
corpus: for local analysis only, do not publish them.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

from modalsense.corpus import doc_id, load_corpus
from modalsense.evaluate import evaluate
from modalsense.features import NONE, ROOT, Instance, extract_instances, load_parser
from modalsense.models import default_models

Key = tuple[str, int]

# Features that exist in both pipelines, in report order. 2018 had no passive or perfect.
COMPARED = (
    "verb",
    "gov_lemma",
    "gov_tag",
    "grand_gov_lemma",
    "subj_lemma",
    "subj_tag",
    "negation",
    "left_1",
    "left_2",
    "right_1",
    "right_2",
)

NOTES = {
    "grand_gov_lemma": "2018 stored the word form, not the lemma",
    "left_2": "2018 context crosses sentence boundaries; now padded with <S>",
    "right_2": "2018 context crosses sentence boundaries; now padded with </S>",
}

MODEL = "logreg: verb+syntax"


def _or(value: str, placeholder: str) -> str:
    return value.lower() if value else placeholder


def features_2018(row: Mapping[str, str]) -> dict[str, str]:
    """Map one row of the 2018 table to modalsense feature names and placeholders.

    Values are lower-cased: 2018 kept the case of context words, modalsense does not.

    The verb comes from ``lemma``, not ``originalText``: CoreNLP splits *can't* into ``ca`` +
    ``n't``, and only the lemma maps ``ca`` back to ``can``.
    """
    grand = row["grandGovernorGloss"]
    return {
        "verb": row["lemma"].lower(),
        "gov_lemma": _or(row["gov_lemma"], ROOT),
        "gov_tag": row["gov_pos"] or ROOT,
        # CoreNLP writes "ROOT" when the governor is the root, and nothing when there is no
        # governor at all. modalsense uses <ROOT> for both.
        "grand_gov_lemma": ROOT if grand in ("", "ROOT") else grand.lower(),
        "subj_lemma": _or(row["subj_lemma"], NONE),
        "subj_tag": row["subj_pos"] or NONE,
        "negation": _or(row["lemma_neg"], NONE),
        "left_1": row["context_left"].lower(),
        "left_2": row["context_two_left"].lower(),
        "right_1": row["context_right"].lower(),
        "right_2": row["context_two_right"].lower(),
    }


def read_2018(path: Path) -> dict[Key, tuple[str, dict[str, str]]]:
    """Read the 2018 table: (doc id, start offset) -> (gold sense, features)."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return {
        (doc_id(row["textSource"]), int(row["char_begin_x"])): (row["sense"], features_2018(row))
        for row in rows
    }


def match(
    instances: Sequence[Instance], old: Mapping[Key, tuple[str, dict[str, str]]]
) -> list[dict[str, str]]:
    """The 2018 features for each instance, in the same order. Fails loudly on any mismatch."""
    problems = []
    matched = []
    for instance in instances:
        key = (instance.doc_id, instance.start)
        if key not in old:
            problems.append(f"{key}: not in the 2018 table")
            continue
        sense, features = old[key]
        if sense != instance.sense.value:
            problems.append(f"{key}: sense {sense!r} in 2018, {instance.sense.value!r} now")
        matched.append(features)
    if problems:
        sys.exit("The 2018 table does not match the corpus:\n  " + "\n  ".join(problems))
    return matched


def agreement_table(instances: Sequence[Instance], old: Sequence[Mapping[str, str]]) -> str:
    """Markdown table: share of modals for which each feature has the same value."""
    lines = ["| Feature | Agreement | Note |", "|---|---|---|"]
    for name in COMPARED:
        same = sum(o[name] == i.features[name] for i, o in zip(instances, old, strict=True))
        lines.append(f"| {name} | {same / len(instances):.1%} | {NOTES.get(name, '')} |")
    return "\n".join(lines)


def disagreements(instances: Sequence[Instance], old: Sequence[Mapping[str, str]], top: int) -> str:
    """The most frequent (2018, now) value pairs where the two disagree, per feature."""
    sections = []
    for name in COMPARED:
        pairs = Counter(
            (o[name], i.features[name])
            for i, o in zip(instances, old, strict=True)
            if o[name] != i.features[name]
        )
        if pairs:
            rows = "\n".join(f"  {n:4}  {a!r} -> {b!r}" for (a, b), n in pairs.most_common(top))
            sections.append(f"{name} (2018 -> now):\n{rows}")
    return "\n\n".join(sections)


def scores_table(
    instances: Sequence[Instance], old: Sequence[Mapping[str, str]], n_splits: int, seed: int
) -> str:
    """Markdown table: the same model on the same folds, with 2018 and with current features.

    The folds depend only on the order, documents and senses of the instances, which are
    identical in both runs, so both feature sets are scored on exactly the same splits.
    """
    [spec] = [m for m in default_models(seed) if m.name == MODEL]
    old_instances = [replace(i, features=o) for i, o in zip(instances, old, strict=True)]
    lines = [
        f"| Features ({MODEL}) | Macro-F1 | Accuracy |",
        "|---|---|---|",
    ]
    for label, data in (("2018 CoreNLP", old_instances), ("now: spaCy", instances)):
        [result] = evaluate(data, [spec], n_splits=n_splits, seed=seed)
        lines.append(
            f"| {label} | {result.macro_f1:.3f} ± {result.macro_f1_sd:.3f} | "
            f"{result.accuracy:.3f} |"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> None:
    """Run the comparison and print the tables."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("table", type=Path, help="the 2018 feature table (TSV)")
    parser.add_argument("--xml-dir", type=Path, default=os.environ.get("MODALSENSE_XML_DIR"))
    parser.add_argument("--text-dir", type=Path, default=os.environ.get("MODALSENSE_TEXT_DIR"))
    parser.add_argument("--spacy-model", default="en_core_web_sm")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--examples", type=int, default=0, help="also list the N most frequent disagreements"
    )
    args = parser.parse_args(argv)
    if args.xml_dir is None or args.text_dir is None:
        parser.error("set --xml-dir/--text-dir or MODALSENSE_XML_DIR/MODALSENSE_TEXT_DIR")

    documents = load_corpus(args.xml_dir, args.text_dir)
    instances = extract_instances(documents, load_parser(args.spacy_model))
    old = match(instances, read_2018(args.table))

    print(f"{len(instances)} modals in {len(documents)} documents, matched with the 2018 table.\n")
    print("## Feature agreement\n")
    print(agreement_table(instances, old))
    print(f"\n## Scores ({args.folds}-fold, grouped by document, seed {args.seed})\n")
    print(scores_table(instances, old, args.folds, args.seed))
    if args.examples:
        print("\n## Most frequent disagreements (corpus words: do not publish)\n")
        print(disagreements(instances, old, args.examples))


if __name__ == "__main__":
    main()
