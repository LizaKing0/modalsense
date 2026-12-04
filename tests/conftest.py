from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest
from spacy.language import Language

from modalsense.features import load_parser

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def xml_dir() -> Path:
    return FIXTURES / "xml"


@pytest.fixture
def text_dir() -> Path:
    return FIXTURES / "text"


@pytest.fixture(scope="session")
def parser() -> Language:
    """Loading spaCy takes a second or two, so share one pipeline across all tests."""
    return load_parser()


def ehost_xml(
    text_source: str,
    annotations: Sequence[tuple[int, int, str, str | None]],
) -> str:
    """Build a minimal eHOST document. A sense of ``None`` leaves the sense slot out."""
    parts = [f'<annotations textSource="{text_source}">']
    for n, (start, end, surface, sense) in enumerate(annotations):
        mention, slot = f"M{n}", f"S{n}"
        parts.append(
            f'<annotation><mention id="{mention}" /><span start="{start}" end="{end}" />'
            f"<spannedText>{surface}</spannedText></annotation>"
        )
        has_slot = ""
        if sense is not None:
            parts.append(
                f'<stringSlotMention id="{slot}"><mentionSlot id="Sense" />'
                f'<stringSlotMentionValue value="{sense}" /></stringSlotMention>'
            )
            has_slot = f'<hasSlotMention id="{slot}" />'
        parts.append(
            f'<classMention id="{mention}">{has_slot}'
            f'<mentionClass id="MODAL">{surface}</mentionClass></classMention>'
        )
    parts.append("</annotations>")
    return "\n".join(parts)
