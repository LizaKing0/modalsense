# Results

`results/` holds the output of the latest full run on the corpus:

- `metrics.json`: run settings, software versions, label counts, and per-fold, per-sense and
  per-verb scores for every model;
- `report.md`: the same results as tables (included below).

Both contain only aggregate numbers, no corpus text ([ADR 0001](adr/0001-no-data-in-repo.md)).

To reproduce them, with access to the corpus:

```bash
uv run modalsense run --out results
git diff results/    # empty if nothing changed
```

The same data, seed and software versions give identical files. If a change to the code changes
the numbers, the updated `results/` is committed together with that change, so the diff shows
its effect.

For what the numbers mean, see King & Morante (2020) and the thesis. This repository documents
how they are produced.

--8<-- "results/report.md"
