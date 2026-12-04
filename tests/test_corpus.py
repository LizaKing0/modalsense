import re
import sys
from pathlib import Path

import pytest
from conftest import ehost_xml

from modalsense.corpus import CorpusError, doc_id, load_corpus


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("1#NPR#2015-01-09.txt.knowtator.xml", "1#NPR#2015-01-09"),
        ("1#NPR#2015-01-09.txt", "1#NPR#2015-01-09"),
        ("954#News#2015-08-27T18:19:53Z.txt", "954#News#2015-08-27T18_19_53Z"),
        ("954#News#2015-08-27T18_19_53Z.txt", "954#News#2015-08-27T18_19_53Z"),
        ("50#Alternative_Doctor.txt.knowtator.xml ", "50#Alternative_Doctor"),
        ("279#unknown#.txt", "279#unknown#"),
    ],
)
def test_doc_id_normalises_both_spellings(name: str, expected: str) -> None:
    assert doc_id(name) == expected


def test_loads_fixture_corpus(xml_dir: Path, text_dir: Path) -> None:
    documents = load_corpus(xml_dir, text_dir)

    assert [d.doc_id for d in documents] == [
        "1#Test_Blog#2015-01-01",
        "2#Test_News#2015-08-27T18_19_53Z",
    ]
    assert sum(len(d.annotations) for d in documents) == 9
    for document in documents:
        for a in document.annotations:
            assert document.text[a.start : a.end] == a.surface


def _write(tmp_path: Path, text: str, xml: str, xml_name: str = "d.txt.knowtator.xml") -> None:
    (tmp_path / "xml").mkdir(exist_ok=True)
    (tmp_path / "text").mkdir(exist_ok=True)
    (tmp_path / "text" / "d.txt").write_text(text, encoding="utf-8", newline="")
    (tmp_path / "xml" / xml_name).write_text(xml, encoding="utf-8")


def test_reports_every_misaligned_span(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "We can go. They may stay.",
        ehost_xml(
            "d.txt",
            [(3, 6, "can", "Dynamic"), (2, 5, "may", "Deontic"), (0, 2, "x", "Dynamic")],
        ),
    )

    with pytest.raises(CorpusError) as caught:
        load_corpus(tmp_path / "xml", tmp_path / "text")

    # The correct "can" is not reported; both wrong spans are, not just the first.
    assert caught.value.problems == [
        "d: span 0-2 is 'We' in the text but 'x' in the annotation",
        "d: span 2-5 is ' ca' in the text but 'may' in the annotation",
    ]


def test_crlf_text_keeps_offsets(tmp_path: Path) -> None:
    """eHOST counts "\\r\\n" as two characters; reading in text mode would shift every offset."""
    _write(tmp_path, "Hi.\r\nWe can go.", ehost_xml("d.txt", [(8, 11, "can", "Dynamic")]))

    [document] = load_corpus(tmp_path / "xml", tmp_path / "text")

    assert document.annotations[0].surface == "can"


def test_missing_text_is_reported(tmp_path: Path) -> None:
    _write(tmp_path, "", ehost_xml("other.txt", []))

    with pytest.raises(CorpusError, match=re.escape("no source text 'other.txt'")):
        load_corpus(tmp_path / "xml", tmp_path / "text")


def test_two_files_for_one_document_are_reported(tmp_path: Path) -> None:
    _write(tmp_path, "We can.", ehost_xml("d.txt", []))
    (tmp_path / "xml" / "copy.txt.knowtator.xml").write_text(ehost_xml("d.txt", []))

    with pytest.raises(CorpusError, match="a second annotation file"):
        load_corpus(tmp_path / "xml", tmp_path / "text")


def test_empty_directory_is_reported(tmp_path: Path) -> None:
    with pytest.raises(CorpusError, match=re.escape("no *.knowtator.xml files")):
        load_corpus(tmp_path, tmp_path)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows cannot store trailing spaces")
def test_xml_file_name_with_trailing_space_is_found(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "We can.",
        ehost_xml("d.txt", [(3, 6, "can", "Dynamic")]),
        xml_name="d.txt.knowtator.xml ",
    )

    [document] = load_corpus(tmp_path / "xml", tmp_path / "text")

    assert document.doc_id == "d"


def test_fixtures_are_checked_out_byte_exact(text_dir: Path) -> None:
    """Guards .gitattributes: git on Windows would otherwise turn "\\n" into "\\r\\n" (issue #1)."""
    for path in text_dir.iterdir():
        assert b"\r" not in path.read_bytes(), f"{path.name} was converted to CRLF on checkout"
