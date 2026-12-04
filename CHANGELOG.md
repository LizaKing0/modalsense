# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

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
