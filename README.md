# modalsense

[![CI](https://github.com/LizaKing0/modalsense/actions/workflows/ci.yml/badge.svg)](https://github.com/LizaKing0/modalsense/actions/workflows/ci.yml)
[![Docs](https://github.com/LizaKing0/modalsense/actions/workflows/docs.yml/badge.svg)](https://lizaking0.github.io/modalsense)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Reproducible classification of **modal verb senses** (*can*, *could*, *may*, *might*, *must*,
*shall*, *should*) in the online vaccination debate.

> *Must* children be vaccinated? Here *must* is **deontic** (an obligation). In "the virus *must*
> have spread", it is **epistemic** (a conclusion). How people use these senses says a lot about
> how they argue, so telling them apart automatically is a first step towards studying stance
> and argumentation at scale.

`modalsense` reads the [Vaccination Corpus Modals](https://github.com/cltl/vaccination-corpus)
(VCM: 450 adjudicated modals in 50 documents, [King & Morante, LREC 2020](#citation)). It checks
that every annotation lines up with its source text, extracts syntactic and lexical features with
spaCy, and compares classifiers with cross-validation that never puts the same document in both
training and test data.

It is a rebuild of the notebooks from my 2018 master's thesis as maintainable research software.
[docs/history.md](docs/history.md) compares the two.

## Results

Macro-F1, 5-fold cross-validation grouped by document ([full report](results/report.md)):

| Model | Macro-F1 | Accuracy |
|---|---|---|
| majority sense | 0.128 | 0.344 |
| majority sense per verb (the baseline to beat) | 0.589 ± 0.030 | 0.698 |
| logistic regression, verb + syntax features | **0.758 ± 0.062** | 0.774 |
| logistic regression, all features | 0.751 ± 0.072 | 0.767 |

Most errors involve *can*: telling **dynamic** ability ("she *can* swim") from
**epistemic-dynamic** possibility ("vaccines *can* cause fever") is hard for annotators as well.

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
- [Results](docs/results.md): numbers, error analysis, the leakage check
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
