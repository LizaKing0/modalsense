import json
from pathlib import Path

import pytest

from modalsense.cli import main


def test_validate_prints_summary(
    xml_dir: Path, text_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["validate", "--xml-dir", str(xml_dir), "--text-dir", str(text_dir)])

    out = capsys.readouterr().out
    assert code == 0
    assert "2 documents, 9 annotated modals" in out


def test_validate_reads_paths_from_environment(
    xml_dir: Path, text_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MODALSENSE_XML_DIR", str(xml_dir))
    monkeypatch.setenv("MODALSENSE_TEXT_DIR", str(text_dir))

    assert main(["validate"]) == 0


def test_data_problems_exit_with_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["validate", "--xml-dir", str(tmp_path), "--text-dir", str(tmp_path)])

    assert code == 1
    assert "no *.knowtator.xml files" in capsys.readouterr().err


def test_run_writes_aggregate_results_only(xml_dir: Path, text_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "results"

    code = main(
        [
            "run",
            "--xml-dir",
            str(xml_dir),
            "--text-dir",
            str(text_dir),
            "--out",
            str(out),
            "--folds",
            "2",
        ]
    )

    assert code == 0
    assert sorted(p.name for p in out.iterdir()) == ["metrics.json", "report.md"]
    metrics = json.loads((out / "metrics.json").read_text())
    assert metrics["run"]["n_instances"] == 9
    assert "predictions" not in metrics["models"][0]
    assert "Parents should" not in (out / "report.md").read_text()


def test_run_include_text_writes_errors(xml_dir: Path, text_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "results"

    main(
        [
            "run",
            "--xml-dir",
            str(xml_dir),
            "--text-dir",
            str(text_dir),
            "--out",
            str(out),
            "--folds",
            "2",
            "--include-text",
        ]
    )

    header = (out / "errors.tsv").read_text(encoding="utf-8").splitlines()[0]
    assert header.split("\t") == ["doc_id", "start", "verb", "gold", "predicted", "sentence"]
