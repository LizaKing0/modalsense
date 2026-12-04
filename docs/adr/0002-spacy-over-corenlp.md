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
- **Copular clauses are analysed differently.** In "vaccines *can* be **dangerous**", CoreNLP
  (Universal Dependencies) makes the adjective the head, while spaCy makes *be* the head. The
  governor feature therefore agrees with 2018 on only 83% of modals, and loses informative
  predicates (*low*, *susceptible*, *immune*). On the same folds, the two feature sets still score
  about the same (0.73 vs 0.76 macro-F1, see [history](../history.md)). Using the predicate as
  governor in copular clauses would be a small, testable improvement.
- The small model is fast but not the most accurate parser. Swapping models is one option
  (`--spacy-model`). Comparing parsers would be a worthwhile experiment.
