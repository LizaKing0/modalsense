from pathlib import Path

import pytest
from conftest import ehost_xml
from defusedxml import EntitiesForbidden

from modalsense.ehost import AnnotationError, ModalAnnotation, Sense, read_ehost


def test_reads_fixture_in_offset_order(xml_dir: Path) -> None:
    source, annotations = read_ehost(xml_dir / "1#Test_Blog#2015-01-01.txt.knowtator.xml")

    assert source == "1#Test_Blog#2015-01-01.txt"
    assert [a.surface for a in annotations] == ["should", "can", "can", "must", "can", "Should"]
    assert annotations[0] == ModalAnnotation(8, 14, "should", Sense.DEONTIC)
    assert [a.start for a in annotations] == sorted(a.start for a in annotations)


def test_verb_is_lower_case() -> None:
    assert ModalAnnotation(0, 6, "SHOULD", Sense.DEONTIC).verb == "should"


def test_annotations_are_sorted_even_if_the_file_is_not(tmp_path: Path) -> None:
    path = tmp_path / "doc.xml"
    path.write_text(ehost_xml("doc.txt", [(20, 23, "may", "Epistemic"), (0, 3, "can", "Dynamic")]))

    _, annotations = read_ehost(path)

    assert [a.start for a in annotations] == [0, 20]


def test_missing_sense_is_an_error_not_a_silent_drop(tmp_path: Path) -> None:
    path = tmp_path / "doc.xml"
    path.write_text(ehost_xml("doc.txt", [(0, 3, "can", None)]))

    with pytest.raises(AnnotationError, match="0 sense values"):
        read_ehost(path)


def test_unknown_sense_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "doc.xml"
    path.write_text(ehost_xml("doc.txt", [(0, 3, "can", "Bouletic")]))

    with pytest.raises(AnnotationError, match="unknown sense 'Bouletic'"):
        read_ehost(path)


def test_missing_text_source_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "doc.xml"
    path.write_text("<annotations></annotations>")

    with pytest.raises(AnnotationError, match="textSource"):
        read_ehost(path)


def test_external_entities_are_refused(tmp_path: Path) -> None:
    """Annotation files are input from elsewhere; the parser must not resolve entities."""
    path = tmp_path / "doc.xml"
    path.write_text(
        '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
        '<annotations textSource="doc.txt">&x;</annotations>'
    )

    with pytest.raises(EntitiesForbidden):
        read_ehost(path)
