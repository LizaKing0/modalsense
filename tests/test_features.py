from collections.abc import Callable
from pathlib import Path

import pytest
from spacy.language import Language

from modalsense.corpus import Document, load_corpus
from modalsense.ehost import ModalAnnotation, Sense
from modalsense.features import (
    FEATURE_GROUPS,
    NONE,
    ROOT,
    AlignmentError,
    Instance,
    extract_instances,
    select,
)


def _features(parser: Language, text: str, modal: str, nth: int = 0) -> dict[str, str]:
    """Features of the nth occurrence of ``modal`` in a one-document corpus."""
    start = -1
    for _ in range(nth + 1):
        start = text.index(modal, start + 1)
    annotation = ModalAnnotation(start, start + len(modal), modal, Sense.DYNAMIC)
    [instance] = extract_instances([Document("d", text, (annotation,))], parser)
    return dict(instance.features)


@pytest.fixture
def features(parser: Language) -> Callable[..., dict[str, str]]:
    return lambda text, modal, nth=0: _features(parser, text, modal, nth)


def test_governor_and_subject(features: Callable[..., dict[str, str]]) -> None:
    f = features("Parents should vaccinate their children.", "should")

    assert f["verb"] == "should"
    assert (f["gov_lemma"], f["gov_tag"]) == ("vaccinate", "VB")
    assert (f["subj_lemma"], f["subj_tag"]) == ("parent", "NNS")
    assert f["negation"] == NONE


@pytest.mark.parametrize(
    ("text", "gov_lemma", "gov_tag"),
    [
        ("Vaccines can be dangerous.", "dangerous", "JJ"),
        ("He might be a doctor.", "doctor", "NN"),
        ("They should be there.", "be", "VB"),  # no complement: be stays
        ("Children should be vaccinated.", "vaccinate", "VBN"),  # passive, not copular
    ],
)
def test_copular_governor_is_the_predicate(
    features: Callable[..., dict[str, str]], text: str, gov_lemma: str, gov_tag: str
) -> None:
    """spaCy heads copular clauses on "be"; the predicate is the informative governor (ADR 0002)."""
    f = features(text, text.split()[1])

    assert (f["gov_lemma"], f["gov_tag"]) == (gov_lemma, gov_tag)


def test_copular_clause_keeps_subject_and_negation(
    features: Callable[..., dict[str, str]],
) -> None:
    f = features("Vaccines can not be dangerous.", "can")

    assert f["gov_lemma"] == "dangerous"
    assert f["subj_lemma"] == "vaccine"
    assert f["negation"] == "not"


@pytest.mark.parametrize(
    ("text", "modal", "negation"),
    [
        ("Vaccines can't cause autism.", "can", "not"),
        ("Vaccines can’t cause autism.", "can", "not"),
        ("You cannot be serious.", "can", "not"),
        ("Parents should not wait.", "should", "not"),
        ("Vaccines may never cause autism.", "may", "never"),
    ],
)
def test_negation_spellings(
    features: Callable[..., dict[str, str]], text: str, modal: str, negation: str
) -> None:
    """Contractions split differently in spaCy ("ca" + "n't"); the modal must still be found."""
    assert features(text, modal)["negation"] == negation


def test_modal_without_governor_is_handled_by_rule(features: Callable[..., dict[str, str]]) -> None:
    """In 2018 these four cases were patched by hand; now they get an explicit value."""
    f = features("Yes, we can.", "can")

    assert f["gov_lemma"] == ROOT
    assert f["grand_gov_lemma"] == ROOT
    assert f["subj_lemma"] == "we"


def test_perfect_aspect_and_passive(features: Callable[..., dict[str, str]]) -> None:
    perfect = features("The virus must have spread.", "must")
    passive = features("Children should be vaccinated.", "should")

    assert (perfect["perfect"], perfect["passive"]) == ("True", "False")
    assert (passive["perfect"], passive["passive"]) == ("False", "True")


def test_context_is_padded_at_sentence_edges(features: Callable[..., dict[str, str]]) -> None:
    f = features("Should children wait? Yes.", "Should")

    assert (f["left_2"], f["left_1"]) == ("<S>", "<S>")
    assert (f["right_1"], f["right_2"]) == ("children", "wait")


def test_span_inside_a_token_is_an_alignment_error(parser: Language) -> None:
    annotation = ModalAnnotation(1, 3, "an", Sense.DYNAMIC)  # inside "can"

    with pytest.raises(AlignmentError, match="d: modal 'an' at 1"):
        extract_instances([Document("d", "can", (annotation,))], parser)


def test_fixture_corpus_end_to_end(xml_dir: Path, text_dir: Path, parser: Language) -> None:
    instances = extract_instances(load_corpus(xml_dir, text_dir), parser)

    assert len(instances) == 9
    assert all(isinstance(i, Instance) for i in instances)
    assert {name for i in instances for name in i.features} == {
        name for group in FEATURE_GROUPS.values() for name in group
    }


def test_select_keeps_only_requested_groups() -> None:
    features = {"verb": "can", "gov_lemma": "go", "left_1": "we"}

    assert select(features, ["verb"]) == {"verb": "can"}
    assert select(features, ["verb", "context"]) == {"verb": "can", "left_1": "we"}
