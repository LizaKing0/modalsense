# 0004: Baselines first, macro-F1, logistic regression

**Status:** accepted

## Context

The sense distribution is skewed (Epistemic 155, Dynamic 88), and so is each verb's: *might* is
always epistemic in this corpus. A classifier can look good on accuracy while learning nothing
beyond the verb. The final thesis experiments reported per-verb accuracy without a baseline. An
early experiment did have a most-frequent-sense baseline, but scored it on the training data,
which makes it look stronger or weaker than it is depending on the split.

## Decision

- Always report two baselines: the overall majority sense and each verb's majority sense. The
  second is the one a model has to beat.
- Use macro-F1 as the headline metric, so the rarer senses count as much as the frequent ones.
- Use logistic regression with balanced class weights as the learned model, without
  hyperparameter tuning.

## Consequences

- The headline claim is a relative one ("+0.17 macro-F1 over the per-verb baseline"), which is
  more robust than an absolute number on 450 examples.
- No tuning means no nested cross-validation and no tuning on test folds. Better scores are
  probably possible, and that would be the next step.
- The learned weights can be inspected for linguistic analysis, which a researcher in this area
  would want.
