# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `scripts/compare_2018.py`: feature agreement and scores against the 2018 thesis features,
  so the numbers in `docs/history.md` can be regenerated.

### Changed

- In copular clauses ("can be *dangerous*") the governor features follow Universal
  Dependencies, as the 2018 CoreNLP features did: the complement, not *be*
  ([ADR 0002](docs/adr/0002-spacy-over-corenlp.md)).

### Fixed

- `scripts/compare_2018.py` reads the 2018 verb from `lemma` instead of `originalText`, which
  holds CoreNLP's split form `ca` for *can't*. The earlier claim that the 2018 models saw `ca`
  as a separate verb was wrong and is corrected in `docs/history.md` and the README.
- Test fixtures are checked out byte-exact on Windows, so their offsets stay valid (#1).

## [0.1.0] - 2026-12-04

### Added

- eHOST/Knowtator reader that rejects annotations with a missing or unknown sense.
- Corpus loader that pairs annotations with source texts, normalises file-name variants and
  checks every span, reporting all problems at once.
- spaCy features: governor, grand-governor, subject, negation, passive, perfect aspect,
  ±2 context words.
- Baselines (majority, majority-per-verb) and logistic regression with three feature ablations.
- Evaluation with stratified, document-grouped cross-validation; JSON and Markdown reports.
- `modalsense validate` and `modalsense run` commands.
