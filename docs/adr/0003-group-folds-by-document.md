# 0003: Cross-validation folds grouped by document

**Status:** accepted

## Context

Modals in one article share an author, a topic and a style. With shuffled folds, a model can be
tested on sentences from articles it was trained on, and score well partly by recognising the
article. With 450 instances, a single train/test split would also give very noisy estimates.

## Decision

Use `StratifiedGroupKFold` with 5 folds and a fixed seed: grouped by document, stratified by
sense. Every model is scored on the same folds, so comparisons are paired.

## Consequences

- The scores estimate performance on *new documents*, which is how the tool would be used.
- I measured the effect once instead of assuming it: shuffled folds scored up to 0.018
  macro-F1 higher, and only for feature sets with context words. The protocol is kept anyway: it
  is correct for the intended use, costs nothing, and matters more for models that memorise
  more.
- With 50 documents of very different lengths, folds differ in size. The per-fold standard
  deviation is reported so readers can see the spread.
