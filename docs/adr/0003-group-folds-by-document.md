# 0003: Cross-validation folds grouped by document

**Status:** accepted

## Context

Modals in one article share an author, a topic and a style. With shuffled folds, a model can be
tested on sentences from articles it was trained on, and score well partly by recognising the
article. With 450 instances, a single train/test split would also give very noisy estimates.

The thesis used unshuffled `KFold(3)`. Its folds were whatever the row order of the feature table
made them: mostly split by corpus, because VCM rows came before MASC rows. The evaluation design
was decided by data layout instead of in code.

## Decision

Use `StratifiedGroupKFold` with 5 folds and a fixed seed: grouped by document, stratified by
sense. Every model is scored on the same folds, so comparisons are paired.

## Consequences

- The scores estimate performance on *new documents*, which is how the tool would be used.
- Measured effect ([results](../results.md#does-grouping-by-document-matter)): small overall,
  up to +0.018 macro-F1 inflation with shuffled folds when lexical context features are used.
  The protocol is kept because it is correct, costs nothing, and matters more for models that
  memorise more.
- With 50 documents of very different lengths, folds differ in size. The per-fold standard
  deviation is reported so readers can see the spread.
