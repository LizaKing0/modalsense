# 2018 vs 2026: from thesis notebooks to research software

In 2018, for my Research Master's thesis at the VU, I annotated modal verb senses in the
vaccination debate and trained classifiers to predict them. The code was a set of Jupyter
notebooks. It produced the numbers for the thesis and the CLIN 2019 talk, and in July 2019 I
refactored the preprocessing into functions for the LREC paper. But nobody else, or me eight
years later, could rerun it from raw data to results.

This page compares the final thesis notebooks with `modalsense`. The comparison was checked by
loading the 2018 feature table next to the new pipeline: all 450 VCM instances match, with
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
4. **Final models**: one XGBoost classifier per verb (*can*, *could*, *may*, *must*, *should*),
   `max_depth=100`, `n_estimators=500`, evaluated with `KFold(n_splits=3)`. Reported accuracy:
   *can* 0.57, *could* 0.50, *may* 0.80, *must* 0.89, *should* 0.86. Earlier experiments used
   SVMs, and one compared against a most-frequent-sense baseline.

## What changed

| | Thesis notebooks (2018–2019) | `modalsense` (2026) |
|---|---|---|
| **Paths** | `/Users/lizaking/Documents/Thesis/...` in every notebook | CLI options or environment variables |
| **Parsing** | CoreNLP by hand, outside the code | spaCy called from Python; versions pinned and recorded ([ADR 0002](adr/0002-spacy-over-corenlp.md)) |
| **Joining** | pandas merges; edge cases fixed by hand by row number | `char_span` on the parse; the `<ROOT>` case handled by a rule and a test |
| **Data checks** | none: a misaligned span would silently produce wrong features | every span checked against the text; all problems reported at once |
| **Training data** | VCM + MASC in one table | VCM only ([ADR 0005](adr/0005-scope.md)) |
| **Folds** | `KFold(3)` **without shuffling** on a table sorted VCM first, then MASC. Folds ended up split mostly *by corpus*: for *can*, the first test fold is all VCM and is trained mostly on MASC. This was a side effect of row order, not a design choice, and it was not documented. | 5 folds grouped by document and stratified by sense, with a fixed seed; the same folds for every model ([ADR 0003](adr/0003-group-folds-by-document.md)) |
| **Metric and baselines** | accuracy; the final experiments report no baseline. An early experiment had a most-frequent-sense baseline, but scored it on the *training* data. | macro-F1 plus accuracy; majority and majority-per-verb baselines on the same test folds ([ADR 0004](adr/0004-baselines-and-macro-f1.md)) |
| **Model** | XGBoost, `max_depth=100`, chosen by trial and error | logistic regression with defaults; nothing tuned on test folds |
| **Environment** | whatever was installed on my laptop | `pyproject.toml` + `uv.lock`; CI on Linux and Windows, Python 3.11 to 3.13 |
| **Tests** | none | 44 unit tests on synthetic fixtures + opt-in tests against the real corpus |
| **Results** | notebook outputs | `metrics.json` + `report.md` from one command, committed |

## Does the rebuild reproduce the thesis features?

Two checks, on the 450 VCM modals:

**Feature agreement** between the 2018 CoreNLP features and the new spaCy features:

| Feature | Agreement |
|---|---|
| right / left context word | 100% / 99% |
| negation | 96% |
| governor lemma | 83% |
| subject lemma | 71% |

The governor disagreements are systematic. In copular clauses ("vaccines *can* be
**dangerous**") CoreNLP's Universal Dependencies make the adjective the head of the clause,
while spaCy makes *be* the head. So the 2018 features carried the predicate (*low*,
*susceptible*, *immune*), and the new ones mostly see *be*. See
[ADR 0002](adr/0002-spacy-over-corenlp.md).

**Same evaluation, different features.** Logistic regression on identical document-grouped
folds (seed 0):

| Features | Macro-F1 | Accuracy |
|---|---|---|
| 2018 CoreNLP: verb + syntax | 0.728 ± 0.017 | 0.749 |
| 2018 CoreNLP: verb + syntax + manual animacy | 0.735 ± 0.017 | 0.753 |
| 2018 CoreNLP: all, including context and animacy | 0.732 ± 0.043 | 0.752 |
| 2026 spaCy: verb + syntax | 0.758 ± 0.062 | 0.774 |

The two feature sets perform about the same; the difference is within fold-to-fold variation.
Manual animacy adds very little. So the large differences from the thesis numbers come from the
**evaluation design** (training data, folds, metric), not from the parser or the features.

## What I learned in between

The 2018 code was not careless; it was exploratory. Notebooks are a good tool for finding out
what the data looks like, and the 2019 refactor into functions was a step in the right direction.
The problem was that the exploration *became* the pipeline. The order of cell execution was the
only record of how a number was produced. Something as important as "the folds are split by
corpus" was an accident of row order that nobody, including me, could see in the code.

Seven years of building production software, first at Shell and then in a regulated
medical-device setting, taught me which habits pay off. They are the ones that make a result
checkable by someone else: validation that fails loudly, tests for the cases that surprised you,
one command from raw data to report, evaluation choices that are explicit in the code, and a
written reason for every non-obvious decision.

## What I did *not* change

- **The task and the annotations.** These are the published LREC 2020 annotations, unchanged.
- **The feature ideas.** Governor, subject, negation and context window come from the thesis.
  Passive voice and perfect aspect are new.
- **Out of scope for now** ([ADR 0005](adr/0005-scope.md)): MASC, stance and manual animacy.
