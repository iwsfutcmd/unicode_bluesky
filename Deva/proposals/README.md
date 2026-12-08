# Proposals: a new encoding for Devanagari

Design work for a clean-slate Devanagari encoding, built on the evidence in
[`../ANALYSIS.md`](../ANALYSIS.md). Each file records one decision, or one
open question, with the evidence for it and the options considered.

None of this assigns code points. Units have working names (REPH, CONJOINER,
…). Where we need to test them on real text, the prototype gives them
placeholder code points in Plane 15 private use. Those are a testing device,
not a proposal.

## Working principles

These came out of the analysis, and each decision should be checked against
them:

1. **Encode the units of writing, not the drawing.** If two spellings
   differ only in how a font draws them, they are one text.
2. **Encode the akṣara's structure.** Which consonants form a cluster,
   where its vowel and marks go, and where it ends should be readable from
   the text without a font.
3. **No font magic for spelling.** If a difference changes how a word is
   spelled (reph vs. eyelash ra in Marathi), it is in the text. If it does
   not (ligature vs. half form), it is not.
4. **Text order follows speech.** Characters are stored in the order they
   are pronounced; the renderer moves them where the script puts them.
5. **Keep sound as a property.** New units that are not "ra" in the
   encoding (reph, rakār) still record that they are /r/, for search,
   collation and transliteration.
6. **Fonts are evidence, not constraints.** The fonts we studied show what
   the script's users and typographers treat as units, and how much
   rendering varies. What today's fonts can or cannot draw doesn't decide
   anything: fonts for a new encoding will be made for it.

## Status

| # | Topic | Status |
|---|-------|--------|
| [01](01-ra.md) | Reph, rakār and eyelash ra as their own units | **Decided** |
| [02](02-virama.md) | Visible virāma vs. conjunct formation | **Decided** |
| [02](02-virama.md#open-question-one-conjoiner-or-several) | One conjoiner, or separate half / stacked forms | **Open** |

## Prototype

[`tools/proto.py`](tools/proto.py) converts Unicode text into the proposal's
units and back. Its test corpus is the fonts' shaping witnesses, which
cover every cluster the fonts know but are not real text; a corpus of
running text is still to come.

```bash
python3 proposals/tools/proto.py "कर्म क्रम वाऱ्याने विद्या जगत्"
```

```bash
python3 proposals/tools/proto.py --test
```

`make` (in `Deva/`) runs the tests and a round trip over every shaping
witness in [`../inventory/`](../inventory/); the result is in
[`roundtrip.md`](roundtrip.md).
