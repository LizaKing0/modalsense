# 0001: No corpus data in the repository

**Status:** accepted

## Context

The Vaccination Corpus terms of use say the dataset "must not be provided or shared in part or
full with any third party", and the source texts are copyrighted web articles. A public code
repository is sharing with third parties. Tests and examples still need realistic input.

## Decision

- The code takes the corpus location as arguments or environment variables.
- Unit tests use invented sentences in the real eHOST layout (`tests/fixtures/`).
- Tests on the real corpus are opt-in (`pytest -m corpus`) and skip without the data.
- Only aggregate results (counts, scores, confusion matrices) are committed. Any output with
  sentences (`errors.tsv`) needs an explicit `--include-text` flag and is git-ignored.

## Consequences

- CI cannot check the real-data numbers. The `corpus` tests pin them (50 documents, 450 spans,
  sense totals), so a local run catches any drift.
- Someone without corpus access can run every test and read every result, but cannot reproduce
  the results. That is a limit of the data licence, and the documentation says so.
