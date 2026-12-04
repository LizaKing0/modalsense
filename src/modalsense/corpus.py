"""Pair eHOST annotation files with their source texts and check that they line up.

The corpus is distributed as two directories that were never formally linked:

* ``xml_dir`` holds one ``<doc>.txt.knowtator.xml`` per document, and
* ``text_dir`` holds the raw ``<doc>.txt`` the character offsets refer to.

The file names do not always match. Some operating systems cannot store ``:`` in file names, so
``2015-08-27T18:19:53Z`` became ``2015-08-27T18_19_53Z`` in one copy, and one published XML file
name ends in a space. :func:`doc_id` maps both spellings to the same key.

Every annotation is then checked: ``text[start:end]`` must equal the annotated surface text. If
it does not, the offsets point at the wrong place, and any feature computed from them would be
silently wrong. :func:`load_corpus` collects *all* problems and raises them together, so one run
gives a complete list of what to fix.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from modalsense.ehost import AnnotationError, ModalAnnotation, read_ehost

XML_SUFFIX = ".knowtator.xml"
TEXT_SUFFIX = ".txt"


class CorpusError(Exception):
    """One or more documents could not be loaded. ``problems`` lists every issue found."""

    def __init__(self, problems: Iterable[str]) -> None:
        self.problems = list(problems)
        super().__init__(
            f"{len(self.problems)} problem(s) loading the corpus:\n  " + "\n  ".join(self.problems)
        )


@dataclass(frozen=True)
class Document:
    """A source text together with its modal annotations."""

    doc_id: str
    text: str
    annotations: tuple[ModalAnnotation, ...]


def doc_id(name: str) -> str:
    """Normalise a corpus file name or ``textSource`` value to a document id.

    >>> doc_id("954#Health_Impact_News#2015-08-27T18:19:53Z.txt.knowtator.xml")
    '954#Health_Impact_News#2015-08-27T18_19_53Z'
    >>> doc_id("50#Alternative_Doctor.txt.knowtator.xml ")
    '50#Alternative_Doctor'
    """
    name = name.strip()
    for suffix in (XML_SUFFIX, TEXT_SUFFIX):
        name = name.removesuffix(suffix)
    return name.replace(":", "_")


def _misalignments(document: Document) -> list[str]:
    return [
        f"{document.doc_id}: span {a.start}-{a.end} is {document.text[a.start : a.end]!r} "
        f"in the text but {a.surface!r} in the annotation"
        for a in document.annotations
        if document.text[a.start : a.end] != a.surface
    ]


def load_corpus(xml_dir: Path, text_dir: Path) -> list[Document]:
    """Load every annotated document, sorted by document id.

    Args:
        xml_dir: Directory with eHOST ``*.knowtator.xml`` files. Other files are ignored.
        text_dir: Directory with the raw ``*.txt`` files.

    Raises:
        CorpusError: If any XML file is invalid, has no matching text, or has an annotation
            whose offsets do not match the text. All problems are reported at once.
    """
    texts = {doc_id(path.name): path for path in Path(text_dir).iterdir() if path.is_file()}
    # Match on the name with surrounding whitespace removed, so "x.knowtator.xml " is found too.
    xml_files = sorted(
        path for path in Path(xml_dir).iterdir() if path.name.strip().endswith(XML_SUFFIX)
    )
    if not xml_files:
        raise CorpusError([f"no *{XML_SUFFIX} files in {xml_dir}"])

    documents: list[Document] = []
    problems: list[str] = []
    for xml_path in xml_files:
        try:
            text_source, annotations = read_ehost(xml_path)
        except AnnotationError as error:
            problems.append(str(error))
            continue

        key = doc_id(text_source)
        if any(d.doc_id == key for d in documents):
            problems.append(f"{xml_path.name.strip()}: a second annotation file for {key!r}")
            continue
        if key not in texts:
            problems.append(
                f"{xml_path.name.strip()}: no source text {text_source!r} in {text_dir}"
            )
            continue

        # newline="" keeps "\r\n" intact: eHOST offsets count every character in the file.
        with texts[key].open(encoding="utf-8", newline="") as handle:
            document = Document(key, handle.read(), tuple(annotations))
        problems.extend(_misalignments(document))
        documents.append(document)

    if problems:
        raise CorpusError(problems)
    return sorted(documents, key=lambda d: d.doc_id)
