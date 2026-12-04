# Data

## What you need

1. **Annotations.** The `data/annotations-xml-ehost/modals/` folder of the
   [Vaccination Corpus](https://github.com/cltl/vaccination-corpus): 50 eHOST/Knowtator XML
   files, one per document.
2. **Source texts.** The 50 raw `.txt` files the annotation offsets refer to. They are **not** in
   the public repository; contact the corpus maintainers
   ([CLTL, Vrije Universiteit Amsterdam](https://github.com/cltl/vaccination-corpus)) about
   access.

Read the [terms of use](https://github.com/cltl/vaccination-corpus#terms-and-conditions) before
cloning. Among other things, the dataset may only be used for research and must not be shared
with third parties.

## Why there is no data in this repository

Because of those terms ([ADR 0001](adr/0001-no-data-in-repo.md)):

- the code takes directory paths and never assumes a location;
- tests run on invented sentences in `tests/fixtures/`, using the same XML layout;
- checks against the real corpus are marked `@pytest.mark.corpus` and run only when the data is
  available locally;
- only aggregate numbers are committed (`results/`). Outputs that contain sentences are opt-in
  and ignored by git.

## eHOST format

Each annotation is split across three elements, linked by id:

```xml
<annotation>
    <mention id="EHOST_Instance_151036" />
    <annotator id="eHOST_2010">ADJUDICATION</annotator>
    <span start="184" end="187" />
    <spannedText>can</spannedText>
</annotation>
<stringSlotMention id="EHOST_Instance_151047">
    <mentionSlot id="Sense" />
    <stringSlotMentionValue value="Dynamic" />
</stringSlotMention>
<classMention id="EHOST_Instance_151036">
    <hasSlotMention id="EHOST_Instance_151047" />
    <mentionClass id="MODAL">can</mentionClass>
</classMention>
```

`modalsense.ehost.read_ehost` joins them into one record: `start`, `end`, `surface`, `sense`.
Offsets count characters in the raw text, so the texts are read with `newline=""`. Converting
`\r\n` would shift every offset after the first line break.

## Senses

| Sense | Meaning (simplified) | Typical verbs in VCM |
|---|---|---|
| Epistemic | the speaker's judgement of how likely something is | *may*, *might*, *could* |
| Deontic | obligation or permission | *should*, *must* |
| Dynamic | ability or capacity of the subject | *can* |
| Epistemic-dynamic | what is possible given the circumstances | *can*, *could* |

See the annotation guidelines in the corpus repository (`docs/`) for the exact definitions.

## Known quirks (handled)

| Quirk | Handling |
|---|---|
| `textSource` contains `:` (e.g. `…T18:19:53Z`) but copies of the files use `_`, because Windows file names cannot contain `:` | `corpus.doc_id` normalises both to `_` |
| One published file name ends in a space (`50#Alternative_Doctor.txt.knowtator.xml `) | names are stripped before matching |
| Modals in contractions (`can't`, `can’t`, `cannot`) are split differently by spaCy (`ca` + `n't`) | spans are expanded to token boundaries; the first token is the modal |
| Mixed case (`Should`, `SHOULD`) | `ModalAnnotation.verb` lower-cases; the surface form is kept |
| Three modals have no governing verb ("Yes, we *can*.") | explicit `<ROOT>` feature value |
