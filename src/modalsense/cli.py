"""Command-line interface: ``modalsense validate`` and ``modalsense run``.

Corpus locations come from ``--xml-dir``/``--text-dir`` or the ``MODALSENSE_XML_DIR`` and
``MODALSENSE_TEXT_DIR`` environment variables, so no machine-specific path is ever written in
the code.

Exit codes: 0 success, 1 the data has problems (listed on stderr), 2 wrong usage.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from modalsense import __version__
from modalsense.corpus import CorpusError, Document, load_corpus
from modalsense.ehost import Sense
from modalsense.features import AlignmentError, extract_instances, load_parser
from modalsense.models import default_models
from modalsense.report import RunInfo, render_report, write_errors, write_metrics

EXIT_DATA_ERROR = 1


def _corpus_arguments(parser: argparse.ArgumentParser) -> None:
    for name, variable in (("xml-dir", "MODALSENSE_XML_DIR"), ("text-dir", "MODALSENSE_TEXT_DIR")):
        default = os.environ.get(variable)
        parser.add_argument(
            f"--{name}",
            type=Path,
            default=Path(default) if default else None,
            required=default is None,
            help=f"directory with the corpus {name.split('-')[0]} files (or set ${variable})",
        )


def build_parser() -> argparse.ArgumentParser:
    """Define the commands and their options."""
    parser = argparse.ArgumentParser(prog="modalsense", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="check that annotations and texts line up")
    _corpus_arguments(validate)

    run = commands.add_parser("run", help="extract features, cross-validate, write a report")
    _corpus_arguments(run)
    run.add_argument("--out", type=Path, default=Path("results"), help="output directory")
    run.add_argument("--folds", type=int, default=5, help="number of cross-validation folds")
    run.add_argument("--seed", type=int, default=0, help="random seed for fold assignment")
    run.add_argument("--spacy-model", default="en_core_web_sm", help="spaCy pipeline to load")
    run.add_argument(
        "--include-text",
        action="store_true",
        help="also write errors.tsv with corpus sentences (do not publish; see docs/data.md)",
    )
    return parser


def _summary(documents: Sequence[Document]) -> str:
    counts = Counter((a.verb, a.sense) for d in documents for a in d.annotations)
    verbs = sorted({verb for verb, _ in counts})
    width = max(len(s) for s in Sense)
    lines = [f"{len(documents)} documents, {sum(counts.values())} annotated modals", ""]
    lines.append(f"{'':8}" + "".join(f"{s.value:>{width + 2}}" for s in Sense))
    for verb in verbs:
        lines.append(f"{verb:8}" + "".join(f"{counts[verb, s]:>{width + 2}}" for s in Sense))
    return "\n".join(lines)


def _validate(args: argparse.Namespace) -> int:
    documents = load_corpus(args.xml_dir, args.text_dir)
    print(_summary(documents))
    print("\nAll annotations line up with their source texts.")
    return 0


def _run(args: argparse.Namespace) -> int:
    from modalsense.evaluate import evaluate

    documents = load_corpus(args.xml_dir, args.text_dir)
    instances = extract_instances(documents, load_parser(args.spacy_model))
    results = evaluate(instances, default_models(args.seed), n_splits=args.folds, seed=args.seed)

    info = RunInfo(args.folds, args.seed, args.spacy_model, len(documents), len(instances))
    args.out.mkdir(parents=True, exist_ok=True)
    write_metrics(args.out / "metrics.json", info, instances, results)
    report = render_report(info, results)
    (args.out / "report.md").write_text(report, encoding="utf-8")
    if args.include_text:
        best = max(results, key=lambda r: r.macro_f1)
        write_errors(args.out / "errors.tsv", instances, best.predictions)

    print(report)
    print(f"Results written to {args.out}/")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``modalsense`` command."""
    args = build_parser().parse_args(argv)
    command = {"validate": _validate, "run": _run}[args.command]
    try:
        return command(args)
    except (CorpusError, AlignmentError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_DATA_ERROR


if __name__ == "__main__":
    sys.exit(main())
