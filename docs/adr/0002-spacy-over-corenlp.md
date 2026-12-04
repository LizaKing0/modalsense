# 0002: spaCy instead of Stanford CoreNLP

**Status:** accepted

## Context

The 2018 pipeline ran Stanford CoreNLP (Java) by hand and converted its JSON output in pandas.
That meant a Java install, a manual step outside the code, and an output format that needed a
lot of reshaping.

## Decision

Use spaCy with `en_core_web_sm` 3.8.0, pinned through `uv.lock` and recorded in every
`metrics.json`.

## Consequences

- One `uv sync` installs everything, the whole pipeline is Python, and CI can run it.
- The parses differ from CoreNLP's, so feature values and scores are not directly comparable
  with 2018.
- spaCy tokenises contractions differently from the annotators (`can't` → `ca` + `n't`).
  `features.modal_token` handles this, and the tests cover every spelling found in the corpus.
- The small model is fast but not the most accurate parser. Swapping models is one option
  (`--spacy-model`). Comparing parsers would be a worthwhile experiment.
