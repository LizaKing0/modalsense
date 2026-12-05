# Modal sense classification results

450 modals in 50 documents. 5-fold cross-validation grouped by document and stratified by sense (seed 0). Parser: `en_core_web_sm`. Mean ± standard deviation over folds.

## Model comparison

| Model | Features | Macro-F1 | Accuracy |
|---|---|---|---|
| majority | verb | 0.128 ± 0.001 | 0.344 |
| majority-per-verb | verb | 0.589 ± 0.030 | 0.698 |
| logreg: verb+syntax | verb, syntax | 0.755 ± 0.065 | 0.771 |
| logreg: verb+context | verb, context | 0.753 ± 0.055 | 0.767 |
| logreg: all features | verb, syntax, context | 0.750 ± 0.075 | 0.767 |

## Best model: logreg: verb+syntax

### Per sense (pooled out-of-fold predictions)

| Sense | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Epistemic | 0.912 | 0.865 | 0.887 | 155 |
| Epistemic-dynamic | 0.660 | 0.642 | 0.651 | 106 |
| Deontic | 0.918 | 0.881 | 0.899 | 101 |
| Dynamic | 0.544 | 0.636 | 0.586 | 88 |

### Confusion matrix (rows: gold, columns: predicted)

|  | Epistemic | Epistemic-dynamic | Deontic | Dynamic |
|---|---|---|---|---|
| Epistemic | 134 | 6 | 8 | 7 |
| Epistemic-dynamic | 6 | 68 | 0 | 32 |
| Deontic | 3 | 1 | 89 | 8 |
| Dynamic | 4 | 28 | 0 | 56 |

### Accuracy per verb

| Verb | n | majority-per-verb | logreg: verb+syntax |
|---|---|---|---|
| can | 198 | 0.475 | 0.596 |
| could | 44 | 0.636 | 0.727 |
| may | 72 | 0.986 | 0.986 |
| might | 31 | 1.000 | 1.000 |
| must | 19 | 0.789 | 0.895 |
| shall | 1 | 0.000 | 0.000 |
| should | 85 | 0.882 | 0.918 |
