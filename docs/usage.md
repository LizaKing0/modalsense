# Usage

## Installation

```bash
uv sync --extra model     # or: pip install ".[model]"
```

The `model` extra installs spaCy's `en_core_web_sm` (3.8.0). Another pipeline can be chosen with
`--spacy-model`, but results are only comparable for the same pipeline and version. Every run
records the versions in `metrics.json`.

## Pointing at the corpus

Both commands need two directories (see [data.md](data.md)):

| Option | Environment variable | Contents |
|---|---|---|
| `--xml-dir` | `MODALSENSE_XML_DIR` | eHOST `*.knowtator.xml` annotation files |
| `--text-dir` | `MODALSENSE_TEXT_DIR` | the raw `*.txt` source texts |

## `modalsense validate`

Loads every document, checks that each annotated span matches its text exactly, and prints a
verb × sense table. It reports **all** problems at once (missing texts, misaligned offsets,
unknown senses, duplicate documents), not just the first one.

Exit code `0` means the data is consistent and `1` means there are data problems (listed on
stderr), so it can be used as a check in other pipelines.

## `modalsense run`

```bash
modalsense run [--out results] [--folds 5] [--seed 0] [--spacy-model en_core_web_sm] [--include-text]
```

1. Loads and validates the corpus, as `validate` does.
2. Parses each document once and builds a feature dictionary per modal ([method.md](method.md)).
3. Scores every model on the same document-grouped folds.
4. Writes:
   - `metrics.json`: run settings, software versions, label counts, and per-fold, per-sense and
     per-verb scores for every model;
   - `report.md`: the same results as readable tables;
   - `errors.tsv`, only with `--include-text`: misclassified modals with their sentence, for
     error analysis. **This file contains corpus text. Do not publish it.** Git ignores it.

The same data, seed and software versions give identical `metrics.json` files.

## Python API

```python
from pathlib import Path
from modalsense.corpus import load_corpus
from modalsense.features import extract_instances, load_parser
from modalsense.models import default_models
from modalsense.evaluate import evaluate

documents = load_corpus(Path("xml"), Path("text"))
instances = extract_instances(documents, load_parser())
for result in evaluate(instances, default_models(), n_splits=5, seed=0):
    print(result.name, round(result.macro_f1, 3))
```

See the [API reference](api.md).
