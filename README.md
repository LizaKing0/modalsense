# modalsense

[![CI](https://github.com/LizaKing0/modalsense/actions/workflows/ci.yml/badge.svg)](https://github.com/LizaKing0/modalsense/actions/workflows/ci.yml)
[![Docs](https://github.com/LizaKing0/modalsense/actions/workflows/docs.yml/badge.svg)](https://lizaking0.github.io/modalsense)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

A rebuild of the modal verb sense classification experiments from my 2018 master's thesis:
from Jupyter notebooks to tested, documented research software.

> *Must* children be vaccinated? Here *must* is **deontic** (an obligation). In "the virus *must*
> have spread", it is **epistemic** (a conclusion).

`modalsense` reads the [Vaccination Corpus Modals](https://github.com/cltl/vaccination-corpus)
(VCM: 450 adjudicated modals in 50 documents, [King & Morante, LREC 2020](#citation)). It checks
that every annotation lines up with its source text, extracts syntactic and lexical features with
spaCy, and compares classifiers with cross-validation that never puts the same document in both
training and test data.

## What the rebuild found

[docs/history.md](docs/history.md) compares the new pipeline with the thesis notebooks, using
[a script](scripts/compare_2018.py) that matches all 450 modals with the 2018 feature table.

- **Switching parser changes the features without changing the scores.** spaCy and Stanford
  CoreNLP disagree on the head of copular clauses ("vaccines *can* be **dangerous**"). A rule now
  restores the 2018 meaning of the governor feature (agreement 84% → 93%); macro-F1 did not
  change measurably ([ADR 0002](docs/adr/0002-spacy-over-corenlp.md)).
- **The 2018 features had bugs** that no check caught at the time: *can't* became the verb `ca`
  in 21 cases, and its negation was mostly lost. Both are now covered by tests.
- **The hardest distinction is Dynamic vs Epistemic-dynamic**, and syntax does not resolve it
  ([results](results/report.md)).

## What you can run

- **Without the corpus:** the whole test suite, on synthetic fixtures in the real annotation
  format. This is what CI runs.
- **With the corpus:** the full pipeline (`modalsense run`), which writes `metrics.json` and a
  Markdown report for two baselines and three feature sets. The source texts are not publicly
  available ([docs/data.md](docs/data.md)), so the latest run is committed in
  [results/](results/report.md).

## Quick start

Requires Python ≥ 3.11 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/LizaKing0/modalsense && cd modalsense
uv sync --extra model          # installs the package and the spaCy English model

export MODALSENSE_XML_DIR=/path/to/vaccination-corpus/data/annotations-xml-ehost/modals
export MODALSENSE_TEXT_DIR=/path/to/source-texts

uv run modalsense validate     # are all 450 spans aligned with the texts?
uv run modalsense run          # features → cross-validation → results/
```

**The corpus is not included.** Its terms of use forbid redistribution, so this repository holds
only code, synthetic test fixtures and aggregate results. See [docs/data.md](docs/data.md) for
how to get the data and how to lay it out.

## Documentation

- [Usage](docs/usage.md): commands, options, outputs
- [Data](docs/data.md): corpus format, licence, known quirks
- [Method](docs/method.md): features, models, evaluation protocol
- [Results](docs/results.md): the committed output and how to reproduce it
- [2018 vs 2026](docs/history.md): what changed from the thesis code, and why
- [Design decisions](docs/adr/): one short record per decision

## Development

```bash
uv sync --extra model
uv run pytest                  # unit tests on synthetic fixtures (no corpus needed)
uv run pytest -m corpus        # checks against the real corpus (needs the env vars above)
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pre-commit install      # run the same checks on every commit
```

CI runs lint, type checks and tests on Linux and Windows for Python 3.11 to 3.13. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## How this was built

I built this in December 2026, over about one day, as a code sample for a job interview. It
re-implements the sense classification experiments from my 2018 thesis, on the VCM part of the
data only. I used Claude Code as a pair programmer. The design
decisions, the experiment choices and the interpretation of the results are mine, and the
reasoning is written down in [docs/adr](docs/adr/).

Out of scope for now (see [ADR 0005](docs/adr/0005-scope.md)): the MASC comparison data, stance
classification, and manually annotated subject animacy from the thesis.

## Citation

To cite the software, use [CITATION.cff](CITATION.cff) (GitHub shows a "Cite this repository"
button). For the corpus and the annotation scheme:

> Liza King and Roser Morante (2020). Must Children be Vaccinated or not? Annotating Modal Verbs
> in the Vaccination Debate. *Proceedings of the 12th Language Resources and Evaluation Conference
> (LREC 2020)*, Marseille, France.

## License

Code: [Apache-2.0](LICENSE). The Vaccination Corpus has its own
[terms of use](https://github.com/cltl/vaccination-corpus#terms-and-conditions).
