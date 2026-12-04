# Test fixtures

Invented sentences in the real eHOST/Knowtator XML layout. They contain **no corpus text**:
the Vaccination Corpus may not be redistributed (see `docs/adr/0001-no-data-in-repo.md`).

They cover the cases that broke or needed care on the real corpus:

- `can't` and `cannot`: spaCy splits these differently from the annotators.
- `Yes, we can.`: a modal with no governing verb (the parser makes it the root).
- `must have spread`: perfect aspect; `Should be vaccinated`: passive voice and a capital letter.
- `2#Test_News#...`: the `textSource` inside the XML has `:` (`18:19:53Z`), the file names use `_`.
  The file names cannot contain `:` themselves, because Windows forbids it and CI runs there too.
  File names with trailing spaces (also in the real corpus) are tested in `tmp_path` on POSIX only.
