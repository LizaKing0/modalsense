# modalsense

Reproducible classification of modal verb senses in the online vaccination debate.

`modalsense` reads the Vaccination Corpus Modals (450 adjudicated modals in 50 documents) and
checks every annotation against its source text. It extracts syntactic and lexical features with
spaCy and compares classifiers with cross-validation grouped by document.

- New here? Start with [Usage](usage.md) and [Data](data.md).
- Interested in the findings? See [Results](results.md).
- Wondering why it is built this way? See [2018 vs 2026](history.md) and the
  [design decisions](adr/README.md).
