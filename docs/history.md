# 2018 vs 2026: from thesis notebooks to research software

In 2018, for my Research Master's thesis at the VU, I annotated modal verb senses in the
vaccination debate and trained classifiers to predict them. The code was a set of Jupyter
notebooks. It produced the numbers for the thesis and the CLIN 2019 talk, and in July 2019 I
refactored the preprocessing into functions for the LREC paper.

The notebooks are not published: they hard-code paths to the corpus on my old laptop and
show corpus text in their outputs. This page compares them with `modalsense` instead. The 2018
feature table they produced was loaded next to the new pipeline: all 450 VCM modals match, with
identical gold senses.


## What the thesis pipeline did

1. **Parsing**: Stanford CoreNLP, run by hand from a Java command in a markdown cell.
2. **Joining annotations to tokens**: pandas merges on character offset, file name and token.
   An earlier version of this step joined on the wrong keys. One cell is commented *"This line is
   a problem because there are now too many rows!!!"*, and four modals without a governing verb
   were restored by hand (`df_check.at[26, 'sense'] = 'Epistemic-dynamic'`).
3. **Data**: the 450 VCM modals were combined with 761 modals from MASC (other genres) into one
   table of 1,211 rows. Features: governor, grand-governor, subject, negation, ±2 context words,
   and manually annotated subject animacy.
4. **Models**: SVMs and gradient-boosted trees (XGBoost), trained and scored inside the
   notebooks.

## What changed

| | Thesis notebooks (2018–2019) | `modalsense` (2026) |
|---|---|---|
| **Paths** | hard-coded paths to my laptop throughout | CLI options or environment variables |
| **Parsing** | CoreNLP by hand, outside the code | spaCy called from Python; versions pinned and recorded ([ADR 0002](adr/0002-spacy-over-corenlp.md)) |
| **Joining** | pandas merges; edge cases fixed by hand by row number | `char_span` on the parse; the `<ROOT>` case handled by a rule and a test |
| **Data checks** | none: a misaligned span would silently produce wrong features | every span checked against the text; all problems reported at once |
| **Training data** | VCM + MASC in one table | VCM only, for now ([ADR 0005](adr/0005-scope.md)) |
| **Evaluation** | cells in each notebook | one module, the same folds for every model, explicit in code ([ADR 0003](adr/0003-group-folds-by-document.md)) |
| **Environment** | whatever was installed on my laptop | `pyproject.toml` + `uv.lock`; CI on Linux and Windows, Python 3.11 to 3.13 |
| **Tests** | none | unit tests on synthetic fixtures, run in CI; opt-in tests against the real corpus |
| **Results** | notebook outputs | `metrics.json` + `report.md` from one command, committed |

## Does the rebuild reproduce the thesis features?

Two checks, on the 450 VCM modals. Both come from
[`scripts/compare_2018.py`](https://github.com/LizaKing0/modalsense/blob/main/scripts/compare_2018.py),
which takes the 2018 feature table as input. That table contains corpus text, so it is not in
the repository.

**The 2018 table.** It is the notebooks' working table, so most of its columns are not features.
The script maps them as follows (`features_2018`):

| Role | 2018 columns | modalsense |
|---|---|---|
| Join keys and provenance | `textSource`, `char_begin_x`, `char_end`, `sentence_index`, `index`, `governor` | `doc_id`, `start` |
| Modal | `lemma` (`originalText` keeps CoreNLP's split form, e.g. `ca`) | `verb` |
| Governor | `gov_lemma`, `gov_pos`, `grandGovernorGloss` (a word form, not a lemma) | `gov_lemma`, `gov_tag`, `grand_gov_lemma` |
| Subject | `subj_lemma`, `subj_pos` | `subj_lemma`, `subj_tag` |
| Negation | `lemma_neg` | `negation` |
| Context | `context_left`, `context_two_left`, `context_right`, `context_two_right` | `left_1`, `left_2`, `right_1`, `right_2` |
| Raw token forms the features were derived from | `originalText`, `pos`, `dep`, `governorGloss`, `subj_token` | not compared |
| Out of scope ([ADR 0005](adr/0005-scope.md)) | `animation` (manual animacy), `stance` | none |
| Label | `sense` | `sense` (checked: identical for all 450) |

Some columns record the notebooks' history. `char_begin_x` has the suffix pandas adds when it
merges two tables with the same column, and `governor` is a token index stored as a float
(`44.0`), as pandas does for a column with missing values.

**Feature agreement** between the 2018 CoreNLP features and the spaCy features, matched on
document and character offset:

| Feature | Agreement |
|---|---|
| verb | 100% |
| governor lemma | 93% (84% before the copular rule) |
| subject lemma | 71% |
| negation | 96% |
| context word left / right | 99% / 100% |

The governor disagreements were systematic. In copular clauses ("vaccines *can* be
**dangerous**") Universal Dependencies, which CoreNLP used in 2018, make the complement
(*dangerous*) the head of the clause, while spaCy makes *be* the head. To keep the governor
feature comparable with 2018, a rule now follows the UD analysis: when the governor is *be*, its
complement is used instead ([ADR 0002](adr/0002-spacy-over-corenlp.md)). It changed 55
governors.

Some disagreements are gaps in the 2018 features. In 20 modals the 2018 negation is empty
although a negator follows the modal. 14 of them are *can’t* with a curly apostrophe: every
*can't* with a straight apostrophe got `not`, and none with a curly one did. modalsense tests
both spellings.

**Same evaluation, different features.** Logistic regression (verb + syntax) on identical
document-grouped folds (seed 0):

| Features | Macro-F1 | Accuracy |
|---|---|---|
| 2018 CoreNLP | 0.730 ± 0.017 | 0.751 |
| 2026 spaCy | 0.755 ± 0.065 | 0.771 |

The two feature sets perform about the same; the difference is within fold-to-fold variation.
So replacing CoreNLP with spaCy did not cost anything measurable, and the rebuild reproduces the
original features closely enough to build on. (The thesis numbers themselves are not comparable
with these: different training data and a different evaluation setup.)


## What I did *not* change

- **The task and the annotations.** These are the published LREC 2020 annotations, unchanged.
- **The feature ideas.** Governor, subject, negation and context window come from the thesis.
  Passive voice and perfect aspect are new.
- **Out of scope for now** ([ADR 0005](adr/0005-scope.md)): MASC, stance and manual animacy.
