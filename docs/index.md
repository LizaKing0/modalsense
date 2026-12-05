# modalsense

A rebuild of the modal verb sense classification experiments from my 2018 master's thesis:
from Jupyter notebooks to tested, documented research software.

`modalsense` reads the Vaccination Corpus Modals (450 adjudicated modals in 50 documents) and
checks every annotation against its source text. It extracts syntactic and lexical features with
spaCy and compares classifiers with cross-validation grouped by document.

- New here? Start with [Usage](usage.md) and [Data](data.md).
- What changed since 2018, and what the rebuild found? See [2018 vs 2026](history.md).
- Why is it built this way? See the [design decisions](adr/README.md).
- The numbers themselves are in [Results](results.md).
