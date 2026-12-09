# Proposals: a new encoding for Devanagari

Design work for a clean-slate Devanagari encoding, built on the evidence in
[`../ANALYSIS.md`](../ANALYSIS.md). Each file takes one question. A few
premises are settled; everything else is kept as a set of **options**, with
the evidence for each and how each fares against the goals. The proposal
carries the options forward side by side rather than choosing between
them: a complete encoding is one choice from each set, and the comparisons
are there to inform that choice, not to make it.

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
5. **Editors, IMEs and typography can find the akṣara and its units.**
   The boundaries of each akṣara, and of the units inside it, can be read
   from the text without a font. Software can then decide cursor
   movement, selection, deletion and spacing (letter-spacing,
   justification). How deletion and backspace behave is the editor's or
   the IME's choice, not the encoding's.
6. **No ZWJ or ZWNJ, for anything.** Every distinction they carry today
   (eyelash ra, a requested half form, a visible virāma between consonants,
   a full ra after a half form) is either a unit of its own or presentation
   the text does not record. Neither character is needed in Devanagari
   text.

## Ground rules

- **Input and editing are the input method's and the editor's job.** How
  people prefer to type (in spoken order, by half letters, on a typewriter
  layout) and how backspace should behave do not decide the encoding: an
  IME can map any keystrokes onto it and delete by whatever unit users
  expect. The encoding's part is to give the IME good information: where
  each akṣara begins and ends, and what it is made of.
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
it conflicts with goal 4. Where order matters there are now options
([01](01-ra.md#options-where-reph-is-stored), [03](03-visual.md)).

## Settled premises

| # | Premise |
|---|---------|
| [01](01-ra.md) | Reph, rakār and eyelash ra are their own units |
| [02](02-virama.md) | A visible virāma (two akṣaras) is separate from joining (one akṣara) |

## Option sets

| # | Question | Options |
|---|----------|---------|
| [01](01-ra.md#options-where-reph-is-stored) | Where reph is stored | (a) before the cluster · (b) last in the akṣara |
| [02](02-virama.md#options-how-joining-is-encoded) | How joining is encoded | A one conjoiner · B conjoiner + requests · C form joiners · D ligature units · E half letters · F half + subjoined letters |
| [03](03-visual.md#the-i-sign-two-options) | Where the i-sign is stored | O1 after its cluster · O2 before it, as drawn |
| [03](03-visual.md#units-visual-pieces) | Letters or visual pieces | letters · V2 bodies and stems |
| [04](04-regional-forms.md#options) | Language-specific forms | R1 unify, language picks · R2 separate code points · R3 unify + variation sequences · R4 the font decides |
| [05](05-atomic-conjuncts.md#options) | Atomic conjuncts (क्ष ज्ञ, perhaps त्र श्र) | K0 joined, as today · K1 letters, the sequence means unligated · K2 letters, the sequence not allowed · K3 letters that decompose |

The sets are independent: any joining option can be combined with either
reph position, either i-sign position and any atomic-letter option. The options page lets you combine
them.

## Options page

[`viz/index.html`](viz/index.html) (built by `make` from
[`tools/viz_template.html`](tools/viz_template.html)) sets any text in every
option, unit by unit under each akṣara, in a modern Hindi and a stacked
Sanskrit style. It shows which options change the encoding when only the
tradition changes, the units an editor gets in each (stepped through as
one possible backspace), how letter-spacing falls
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
