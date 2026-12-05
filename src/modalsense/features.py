"""Turn annotated modals into feature dictionaries for classification.

Each modal is located in a spaCy parse of its document. Features describe the modal and its
syntactic neighbourhood. They are grouped so that experiments can switch groups on and off:

``verb``
    The modal itself (``can``, ``should``, ...).
``syntax``
    The verb the modal attaches to (its *governor*) and that verb's governor, the subject,
    negation, passive voice and perfect aspect.
``context``
    The two words on either side of the modal, within the sentence.

All feature values are strings, so they can be one-hot encoded with
:class:`sklearn.feature_extraction.DictVectorizer`. Missing values get explicit placeholders
(``<ROOT>``, ``<NONE>``, ``<S>``), so "absent" is a value the model can learn from rather than a
gap that is easy to mishandle.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from spacy.language import Language
from spacy.tokens import Doc, Token

from modalsense.corpus import Document
from modalsense.ehost import ModalAnnotation, Sense

FEATURE_GROUPS: Mapping[str, tuple[str, ...]] = {
    "verb": ("verb",),
    "syntax": (
        "gov_lemma",
        "gov_tag",
        "grand_gov_lemma",
        "subj_lemma",
        "subj_tag",
        "negation",
        "passive",
        "perfect",
    ),
    "context": ("left_1", "left_2", "right_1", "right_2"),
}

ROOT = "<ROOT>"
NONE = "<NONE>"
SENTENCE_START = "<S>"
SENTENCE_END = "</S>"

SUBJECT_DEPS = frozenset({"nsubj", "nsubjpass", "csubj", "csubjpass", "expl"})
PASSIVE_DEPS = frozenset({"nsubjpass", "csubjpass", "auxpass"})


class AlignmentError(ValueError):
    """An annotated span does not start on a token boundary in the parse."""


@dataclass(frozen=True)
class Instance:
    """One modal ready for classification.

    ``sentence`` is the corpus text around the modal. It is kept for error analysis but is never
    written to committed outputs, because the corpus may not be redistributed.
    """

    doc_id: str
    start: int
    verb: str
    sense: Sense
    features: Mapping[str, str]
    sentence: str


def load_parser(model: str = "en_core_web_sm") -> Language:
    """Load a spaCy pipeline with only the components the features need."""
    import spacy

    return spacy.load(model, exclude=["ner"])


def modal_token(doc: Doc, annotation: ModalAnnotation) -> Token:
    """Find the token for an annotated modal.

    spaCy splits contractions differently from the annotators: ``can't`` becomes ``ca`` +
    ``n't``, so the span ``can`` ends inside a token. Expanding to token boundaries and taking the
    first token handles this. A span that does not *start* on a token boundary means the offsets
    and the parse disagree, and that is an error.
    """
    span = doc.char_span(annotation.start, annotation.end, alignment_mode="expand")
    if span is None or span[0].idx != annotation.start:
        raise AlignmentError(
            f"modal {annotation.surface!r} at {annotation.start} does not start a token"
        )
    return span[0]


def _governor(modal: Token) -> Token | None:
    """The verb the modal belongs to, or ``None`` when the modal is the root ("Yes, we can")."""
    return None if modal.dep_ == "ROOT" else modal.head


COPULA_COMPLEMENT_DEPS = frozenset({"acomp", "attr"})


def _predicate(head: Token) -> Token:
    """The word that carries the meaning of the clause, for the governor features.

    In copular clauses ("vaccines *can* be **dangerous**") spaCy makes *be* the head, so the
    governor would almost always be *be*. Universal Dependencies, which the 2018 CoreNLP features
    used, makes the adjective or noun the head instead (ADR 0002). Here the complement replaces
    *be*. Only the governor moves: the subject, negation and auxiliaries stay attached to *be* in
    spaCy, and are still read from there.
    """
    if head.lemma_ != "be":
        return head
    return next((t for t in head.children if t.dep_ in COPULA_COMPLEMENT_DEPS), head)


NOT_SPELLINGS = frozenset({"not", "n't", "n’t"})


def _negation(token: Token | None) -> str:
    """Normalise the negator: ``n't``, ``n’t`` and ``not`` are one value; ``never`` stays."""
    if token is None:
        return NONE
    return "not" if token.lower_ in NOT_SPELLINGS else token.lower_


def _context(modal: Token, offset: int) -> str:
    i = modal.i + offset
    sentence = modal.sent
    if i < sentence.start:
        return SENTENCE_START
    if i >= sentence.end:
        return SENTENCE_END
    return modal.doc[i].lower_


def modal_features(modal: Token, verb: str) -> dict[str, str]:
    """Compute every feature for one modal token. See the module docstring for the groups."""
    governor = _governor(modal)
    # Without a governor the modal itself heads the clause, so look at its own dependents.
    head = governor if governor is not None else modal
    dependents = list(head.children)

    subject = next((t for t in dependents if t.dep_ in SUBJECT_DEPS), None)
    negation = next((t for t in dependents if t.dep_ == "neg"), None)
    grand_governor = None if governor is None or governor.dep_ == "ROOT" else governor.head
    predicate = _predicate(governor) if governor is not None else None

    return {
        "verb": verb,
        "gov_lemma": predicate.lemma_.lower() if predicate is not None else ROOT,
        "gov_tag": predicate.tag_ if predicate is not None else ROOT,
        "grand_gov_lemma": grand_governor.lemma_.lower() if grand_governor is not None else ROOT,
        "subj_lemma": subject.lemma_.lower() if subject is not None else NONE,
        "subj_tag": subject.tag_ if subject is not None else NONE,
        "negation": _negation(negation),
        "passive": str(any(t.dep_ in PASSIVE_DEPS for t in dependents)),
        "perfect": str(
            any(t.dep_ == "aux" and t.lemma_ == "have" and t.i > modal.i for t in dependents)
        ),
        "left_1": _context(modal, -1),
        "left_2": _context(modal, -2),
        "right_1": _context(modal, 1),
        "right_2": _context(modal, 2),
    }


def extract_instances(documents: Iterable[Document], parser: Language) -> list[Instance]:
    """Parse each document once and build an :class:`Instance` for every annotated modal.

    Raises:
        AlignmentError: If an annotation cannot be matched to a token. The message names the
            document and offset.
    """
    documents = list(documents)
    instances = []
    parsed = parser.pipe(d.text for d in documents)
    for document, doc in zip(documents, parsed, strict=True):
        for annotation in document.annotations:
            try:
                modal = modal_token(doc, annotation)
            except AlignmentError as error:
                raise AlignmentError(f"{document.doc_id}: {error}") from None
            instances.append(
                Instance(
                    doc_id=document.doc_id,
                    start=annotation.start,
                    verb=annotation.verb,
                    sense=annotation.sense,
                    features=modal_features(modal, annotation.verb),
                    sentence=modal.sent.text,
                )
            )
    return instances


def select(features: Mapping[str, str], groups: Iterable[str]) -> dict[str, str]:
    """Keep only the features in the named groups, e.g. ``select(f, ["verb", "syntax"])``."""
    keep = {name for group in groups for name in FEATURE_GROUPS[group]}
    return {name: value for name, value in features.items() if name in keep}
