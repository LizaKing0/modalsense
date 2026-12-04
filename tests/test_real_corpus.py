"""Checks against the real Vaccination Corpus Modals. Skipped unless the data is available.

Run with::

    MODALSENSE_XML_DIR=... MODALSENSE_TEXT_DIR=... uv run pytest -m corpus

The pinned numbers come from King & Morante (2020). If they change, the data has changed.
"""

import os
from collections import Counter
from pathlib import Path

import pytest

from modalsense.corpus import load_corpus

pytestmark = pytest.mark.corpus

XML_DIR = os.environ.get("MODALSENSE_XML_DIR")
TEXT_DIR = os.environ.get("MODALSENSE_TEXT_DIR")


@pytest.fixture(scope="module")
def documents() -> list:  # type: ignore[type-arg]
    if not (XML_DIR and TEXT_DIR):
        pytest.skip("set MODALSENSE_XML_DIR and MODALSENSE_TEXT_DIR to run")
    return load_corpus(Path(XML_DIR), Path(TEXT_DIR))


def test_corpus_size(documents: list) -> None:  # type: ignore[type-arg]
    assert len(documents) == 50
    assert sum(len(d.annotations) for d in documents) == 450


def test_sense_distribution(documents: list) -> None:  # type: ignore[type-arg]
    senses = Counter(a.sense.value for d in documents for a in d.annotations)

    assert senses == {"Epistemic": 155, "Epistemic-dynamic": 106, "Deontic": 101, "Dynamic": 88}
