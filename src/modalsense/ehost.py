"""Read modal-sense annotations from eHOST (Knowtator XML) files.

An eHOST file stores each annotation in three separate elements, linked by ids::

    <annotation>         mention id, character span, spanned text, annotator
    <classMention>       mention id -> class (MODAL) and a pointer to a slot
    <stringSlotMention>  slot id -> the sense value

This module joins them into one flat :class:`ModalAnnotation` per modal. It is strict on purpose:
an annotation without a sense, or with a sense outside the guidelines, raises
:class:`AnnotationError` instead of being dropped, because silently losing annotations would
change the dataset without anyone noticing.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from xml.etree.ElementTree import Element

from defusedxml import ElementTree

SENSE_SLOT = "Sense"
MODAL_CLASS = "MODAL"


class Sense(StrEnum):
    """Modal senses from the VCM annotation guidelines (King & Morante, 2020)."""

    EPISTEMIC = "Epistemic"
    EPISTEMIC_DYNAMIC = "Epistemic-dynamic"
    DEONTIC = "Deontic"
    DYNAMIC = "Dynamic"


class AnnotationError(ValueError):
    """An eHOST file is malformed or contains an annotation that breaks the guidelines."""


@dataclass(frozen=True)
class ModalAnnotation:
    """One adjudicated modal verb with its sense.

    Attributes:
        start: Character offset of the first character in the source text.
        end: Character offset one past the last character (Python slice convention).
        surface: The annotated text exactly as it appears in the source, e.g. ``"Should"``.
        sense: The adjudicated sense.
    """

    start: int
    end: int
    surface: str
    sense: Sense

    @property
    def verb(self) -> str:
        """The modal normalised to lower case, e.g. ``"Should"`` -> ``"should"``."""
        return self.surface.lower()


def _required(parent: Element, tag: str, source: Path) -> Element:
    child = parent.find(tag)
    if child is None:
        raise AnnotationError(f"{source.name}: <{parent.tag}> has no <{tag}>")
    return child


def _required_attr(element: Element, name: str, source: Path) -> str:
    value = element.get(name)
    if value is None:
        raise AnnotationError(f"{source.name}: <{element.tag}> has no '{name}' attribute")
    return value


def read_ehost(path: Path) -> tuple[str, list[ModalAnnotation]]:
    """Parse one eHOST file.

    Args:
        path: Path to a ``*.knowtator.xml`` file.

    Returns:
        The ``textSource`` the annotations refer to, and the annotations sorted by offset.

    Raises:
        AnnotationError: If the file is malformed, an annotation has no sense, or a sense is not
            one of :class:`Sense`.
    """
    root = ElementTree.parse(path).getroot()
    if root is None:
        raise AnnotationError(f"{path.name}: empty XML document")
    text_source = _required_attr(root, "textSource", path)

    senses_by_slot: dict[str, str] = {}
    for slot in root.iter("stringSlotMention"):
        if _required(slot, "mentionSlot", path).get("id") == SENSE_SLOT:
            value = _required(slot, "stringSlotMentionValue", path)
            senses_by_slot[_required_attr(slot, "id", path)] = _required_attr(value, "value", path)

    slots_by_mention: dict[str, list[str]] = {}
    for class_mention in root.iter("classMention"):
        mention_class = _required(class_mention, "mentionClass", path).get("id")
        if mention_class != MODAL_CLASS:
            raise AnnotationError(f"{path.name}: unexpected annotation class {mention_class!r}")
        slots_by_mention[_required_attr(class_mention, "id", path)] = [
            _required_attr(has_slot, "id", path)
            for has_slot in class_mention.iter("hasSlotMention")
        ]

    annotations = []
    for annotation in root.iter("annotation"):
        mention_id = _required_attr(_required(annotation, "mention", path), "id", path)
        span = _required(annotation, "span", path)
        surface = _required(annotation, "spannedText", path).text or ""

        senses = [
            senses_by_slot[slot_id]
            for slot_id in slots_by_mention.get(mention_id, [])
            if slot_id in senses_by_slot
        ]
        if len(senses) != 1:
            raise AnnotationError(
                f"{path.name}: annotation {mention_id} ({surface!r}) has "
                f"{len(senses)} sense values, expected exactly 1"
            )
        try:
            sense = Sense(senses[0])
        except ValueError:
            raise AnnotationError(
                f"{path.name}: annotation {mention_id} has unknown sense {senses[0]!r}"
            ) from None

        annotations.append(
            ModalAnnotation(
                start=int(_required_attr(span, "start", path)),
                end=int(_required_attr(span, "end", path)),
                surface=surface,
                sense=sense,
            )
        )

    return text_source, sorted(annotations, key=lambda a: a.start)
