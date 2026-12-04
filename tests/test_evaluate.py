from collections.abc import Sequence

import pytest

from modalsense.ehost import Sense
from modalsense.evaluate import LABELS, document_folds, evaluate, evaluate_model
from modalsense.features import Instance
from modalsense.models import MajorityPerVerbClassifier, ModelSpec, default_models

SENSES = list(Sense)


def _instances(n_docs: int = 10, per_doc: int = 8) -> list[Instance]:
    """A toy corpus where the sense is fully determined by the verb."""
    verbs = {
        "must": Sense.DEONTIC,
        "might": Sense.EPISTEMIC,
        "can": Sense.DYNAMIC,
        "could": Sense.EPISTEMIC_DYNAMIC,
    }
    instances = []
    for d in range(n_docs):
        for k in range(per_doc):
            verb = list(verbs)[(d + k) % len(verbs)]
            instances.append(
                Instance(f"doc{d}", k, verb, verbs[verb], {"verb": verb, "left_1": f"w{k}"}, "")
            )
    return instances


def test_folds_never_split_a_document() -> None:
    instances = _instances()

    for train, test in document_folds(instances, n_splits=5, seed=0):
        train_docs = {instances[i].doc_id for i in train}
        test_docs = {instances[i].doc_id for i in test}
        assert train_docs.isdisjoint(test_docs)


def test_folds_cover_every_instance_once() -> None:
    instances = _instances()

    tested = sorted(i for _, test in document_folds(instances, n_splits=5, seed=0) for i in test)

    assert tested == list(range(len(instances)))


def test_folds_are_reproducible_with_a_seed() -> None:
    instances = _instances()

    assert document_folds(instances, 5, seed=3) == document_folds(instances, 5, seed=3)


def test_majority_per_verb_learns_each_verb() -> None:
    model = MajorityPerVerbClassifier().fit(
        [{"verb": "must"}, {"verb": "must"}, {"verb": "must"}, {"verb": "can"}],
        ["Deontic", "Deontic", "Epistemic", "Dynamic"],
    )

    assert model.predict([{"verb": "must"}, {"verb": "can"}, {"verb": "shall"}]) == [
        "Deontic",
        "Dynamic",
        "Deontic",  # unseen verb: overall majority
    ]


def test_majority_per_verb_breaks_ties_by_label_not_by_order() -> None:
    a = MajorityPerVerbClassifier().fit([{"verb": "may"}] * 2, ["Epistemic", "Deontic"])
    b = MajorityPerVerbClassifier().fit([{"verb": "may"}] * 2, ["Deontic", "Epistemic"])

    assert a.predict([{"verb": "may"}]) == b.predict([{"verb": "may"}]) == ["Deontic"]


def _by_name(results: Sequence[object]) -> dict[str, object]:
    return {r.name: r for r in results}  # type: ignore[attr-defined]


def test_scores_on_a_perfectly_predictable_corpus() -> None:
    results = _by_name(evaluate(_instances(), default_models(), n_splits=5, seed=0))

    assert results["majority-per-verb"].macro_f1 == pytest.approx(1.0)  # type: ignore[attr-defined]
    assert results["majority"].macro_f1 < 0.5  # type: ignore[attr-defined]


def test_result_shapes() -> None:
    instances = _instances()
    spec = ModelSpec("per-verb", ("verb",), MajorityPerVerbClassifier)
    folds = document_folds(instances, 5, 0)

    result = evaluate_model(spec, instances, folds)

    assert len(result.fold_macro_f1) == len(folds)
    assert len(result.predictions) == len(instances)
    assert len(result.confusion) == len(LABELS)
    assert sum(map(sum, result.confusion)) == len(instances)
    assert set(result.per_class) == set(LABELS)
    assert result.per_verb["must"]["n"] == 20
