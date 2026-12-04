# 0005: Scope: VCM sense classification only

**Status:** accepted

## Context

The thesis trained its final models on VCM *together with* 761 modals from MASC (other genres).
It also predicted stance (pro/anti vaccination) from modal features, and used manually annotated
subject animacy. The rebuild had about one day.

## Decision

Rebuild only modal sense classification on VCM, and do it properly: validation, tests, a sound
evaluation protocol, documentation. As a result, numbers are not directly comparable with the
thesis, which also trained on MASC.

## Consequences

Possible next steps, each a self-contained extension:

- **MASC**: a second corpus reader; then measure transfer between genres explicitly
  (train on MASC, test on VCM and the other way round).
- **Stance**: needs document-level pro/anti labels. These are not part of the public
  annotations; the 2019 notebooks have them as a hand-made list of document ids.
- **Animacy**: approximate it automatically (pronouns, named entities) and compare with the
  2018 manual feature.
- **Stronger models**: a fine-tuned transformer, compared against the same baselines and folds.
