# Method

## Task

Given an annotated modal in context, predict one of four senses: Epistemic, Epistemic-dynamic,
Deontic, Dynamic. There are 450 instances from 50 documents.

## Features

Each document is parsed once with spaCy (`en_core_web_sm`). For each modal
([`modalsense.features`](api.md)):

| Group | Features | Why |
|---|---|---|
| `verb` | the modal, lower-cased | each verb has a strongly preferred sense |
| `syntax` | lemma and tag of the governing verb; lemma of *its* governor; subject lemma and tag; negation (`not`/`never`); passive voice; perfect aspect | e.g. perfect aspect ("*must have* spread") points to epistemic readings, passives and animate subjects to deontic ones |
| `context` | two words left and right, within the sentence | lexical cues; also the group most likely to memorise documents (see [results](results.md#does-grouping-by-document-matter)) |

Absent values get explicit placeholders (`<ROOT>`, `<NONE>`, `<S>`, `</S>`). These replace the
manual fixes of the 2018 code.

## Models

| Name | Description |
|---|---|
| `majority` | always the most frequent sense |
| `majority-per-verb` | each verb's most frequent training sense; ties broken alphabetically |
| `logreg: …` | one-hot features (`DictVectorizer`) + logistic regression with balanced class weights, in three feature ablations |

Logistic regression is a deliberate choice ([ADR 0004](adr/0004-baselines-and-macro-f1.md)): it
is fast, deterministic, needs no tuning on 450 examples, and its weights can be inspected. It is
a baseline that stronger models (e.g. fine-tuned transformers) would have to beat.

## Evaluation protocol

- **Folds**: `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)`, grouped by
  document and stratified by sense ([ADR 0003](adr/0003-group-folds-by-document.md)).
- **Paired**: all models are scored on the same folds.
- **Metric**: macro-F1 (mean ± sd over folds) as the main number. Also accuracy, per-sense
  precision/recall/F1, per-verb accuracy and a confusion matrix, computed on pooled
  out-of-fold predictions.
- **Reproducibility**: fixed seed, pinned dependencies (`uv.lock`), and versions recorded in
  `metrics.json`.
