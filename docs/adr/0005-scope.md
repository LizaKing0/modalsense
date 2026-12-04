# 0005: Scope: VCM sense classification only

**Status:** accepted

## Context

The thesis also used about 760 sentences from MASC (other genres), predicted stance (pro/anti
vaccination) from modal features, and used manually annotated subject animacy. The rebuild had
about one day.

## Decision

Rebuild only modal sense classification on VCM, and do it properly: validation, tests, a sound
evaluation protocol, documentation.

## Consequences

Possible next steps, each a self-contained extension:

- **MASC**: a second corpus reader; test whether models trained on the vaccination debate
  transfer to other genres.
- **Stance**: needs document-level labels that are not part of the public annotations.
- **Animacy**: approximate it automatically (pronouns, named entities) and compare with the
  2018 manual feature.
- **Stronger models**: a fine-tuned transformer, compared against the same baselines and folds.
