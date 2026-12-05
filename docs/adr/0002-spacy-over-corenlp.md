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
  governor feature therefore agreed with 2018 on only 84% of modals, and lost informative
  predicates (*low*, *susceptible*, *immune*).
- **Follow-up: copular predicate as governor.** `features._predicate` now replaces *be* with its
  `acomp`/`attr` complement for the governor features only; subject and negation are still read
  from *be*, where spaCy attaches them. This changed 55 of 450 governors and raised agreement with
  2018 from 84% to 93% (`scripts/compare_2018.py`). Scores did not change measurably
  (verb+syntax macro-F1 0.758 → 0.755, fold sd 0.065; one prediction net). The main error, Dynamic
  vs Epistemic-dynamic, is unaffected, so the governor is not what separates those senses. The
  rule is kept because it makes the features match their 2018 meaning at no cost.
- The small model is fast but not the most accurate parser. Swapping models is one option
  (`--spacy-model`). Comparing parsers would be a worthwhile experiment.
