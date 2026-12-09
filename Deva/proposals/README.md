# Proposals: a new encoding for Devanagari

Design work for a clean-slate Devanagari encoding, built on the evidence in
[`../ANALYSIS.md`](../ANALYSIS.md). Each file records one decision, or one
open question, with the evidence for it and the options considered.

None of this assigns code points. Units have working names (REPH, CONJOINER,
…). Where we need to test them on real text, the prototype gives them
placeholder code points in Plane 15 private use. Those are a testing device,
not a proposal.

## Goals

What every option is measured against:

1. **Less font magic.** The text says what is written; the font draws it.
   Today a font decides reph, rakār, half forms and visible virāmas from
   context; as much of that as possible moves into the text.
2. **Clear correspondence between graphemes and code points,** for users
   and for font makers: looking at a written form, it should be plain which
   characters it stands for, and the reverse.
3. **A clean akṣara that software can find without a font.** A cluster
   joined by a conjunct, half forms or stacking is **one** akṣara; consonants
   separated by a **visible** virāma are **two**.
4. **Less reordering** between the stored order and the drawn order.
5. **Editing and typography work on the akṣara:** cursor movement,
   selection, deletion and backspace, and spacing (letter-spacing,
   justification) should fall out of the encoding.

## Ground rules

- **Input is the input method's job.** How people prefer to type (in
  spoken order, by half letters, on a typewriter layout) does not decide
  the encoding: an IME can map any keystrokes onto it.
- **Encode units of writing, not styles of drawing.** Within one akṣara,
  differences that only a typographic tradition makes (ligature, half
  form, stack) are one text. *Test:* does the difference survive
  reprinting the same text in another tradition? If yes, it is spelling
  (reph vs. eyelash ra); if no, it is presentation.
- **Keep sound as a property.** Units that are not "ra" in the encoding
  (reph, rakār) still record /r/, for search, collation and
  transliteration.
- **Fonts are evidence, not constraints.** The fonts we studied show what
  users and typographers treat as units and how much rendering varies.
  What today's fonts can draw decides nothing: fonts for a new encoding
  will be made for it.

*Withdrawn:* an earlier draft had "text order follows speech" as a
principle. It rested partly on typing, which is the IME's business, and
it conflicts with goal 4. Where order matters it is now an open question
([01](01-ra.md#reopened-where-reph-is-stored), [03](03-visual.md)).

## Status

| # | Topic | Status |
|---|-------|--------|
| [01](01-ra.md) | Reph, rakār and eyelash ra as their own units | **Decided** |
| [01](01-ra.md#reopened-where-reph-is-stored) | Where reph is stored: before its consonant, or last in the akṣara | **Reopened** |
| [02](02-virama.md) | Visible virāma (two akṣaras) vs. conjunct (one akṣara) | **Decided** |
| [02](02-virama.md#open-question-how-is-joining-encoded) | How joining is encoded: one conjoiner, form joiners, half letters, … | **Open** |
| [03](03-visual.md) | Visual order and visual pieces instead of phonological units | **Open** |
| [04](04-regional-forms.md) | Language-specific letter forms: separate code points or unified | **Open** |

## Options page

[`viz/index.html`](viz/index.html) (built by `make` from
[`tools/viz_template.html`](tools/viz_template.html)) sets any text in every
option, unit by unit under each akṣara, in a modern Hindi and a stacked
Sanskrit style. It shows which options change the encoding when only the
tradition changes, what backspace does in each, how letter-spacing falls
on akṣaras, and a scorecard against the goals.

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
