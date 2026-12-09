# 04. Language-specific letter forms

**Options.** Nepali, Marathi and other languages draw some letters and
digits differently. Should those forms be separate code points, or unified
with the common letter?

## What varies

From the `locl` features of Noto Sans and Serif Devanagari
([§9](../ANALYSIS.md#9-language-tags-change-what-the-text-says)):

| Language | Forms | With |
|----------|-------|------|
| Nepali | झ, and its half and rakār forms | Language tag |
| Nepali | Digits ५ ८ ९ | Language tag; the Nepali nine only with `ss01` |
| Marathi | ल and श, their half and rakār forms, and श्ल | Language tag |
| Sanskrit | The rakār form of क्र | Language tag |
| Santali | The position of nukta after आ | Language tag |

Other differences between languages are not letter shapes, and are already
handled:

- **Spelling:** Marathi eyelash ra vs. reph is encoded ([01](01-ra.md)).
- **Akṣara structure:** a visible virāma vs. a joined cluster is encoded
  ([02](02-virama.md)).
- **Within-akṣara presentation:** half form vs. ligature vs. stack, such
  as the Sanskrit क्त ligature, follows the tradition test in
  [02](02-virama.md).

## The test

Do the two forms ever **contrast within one language**? A Marathi reader
reads a Hindi-style ल as ल, and Marathi has no word in which the two
shapes mean different things. The sound, the transliteration and the
alphabetical order are the same. So the Marathi ल is **the same letter
drawn in a regional style**, as the Serbian italic б is the same letter as
the Russian one.

We know of no Devanagari regional form that fails this test. Finding one
would make that form a separate letter.

## Options

| | How | For | Against |
|--|--|--|--|
| **R1** Unify; the language picks the form | Today's model: a language tag selects `locl` | One letter, one code point; search, sorting and transliteration need nothing | The form depends on metadata that plain text often loses (§9): a form of font magic (goal 1) |
| **R2** Separate code points | MARATHI LA beside LA | The text alone fixes the form; goal 2 is direct | Two code points for one letter: search, sorting and spoofing checks must fold them. The choice depends on the keyboard, not the language |
| **R3** Unify, with optional variation sequences | LA + a variation selector for the Marathi form; the language sets the default | Plain text can fix the form where it matters (dictionaries, comparisons, mixed text). Matching ignores the selector | Another invisible character; needs a registry of sequences |
| **R4** Unify; the font decides | A Marathi font draws the Marathi ल | No mechanism at all | Mixed-language text in one font can't show both forms |

**Comparison.** The forms pass the identity test, which by the ground rule
(encode units of writing, not styles) points to unifying them (R1, R4).
R3 adds a way for plain text to fix the form without a second letter. R2
makes the form explicit at the cost of folding in every process that
matches text. R1 and R3 can be combined. Han unification with ideographic variation sequences, and Cyrillic
regional forms selected by language, are the precedents.

## Notes

- **Digits:** the Nepali digits have the same values as the common ones.
  Unifying them is consistent with the letters, but digit shapes matter for
  reading numbers, so check with users.
- **Defaults:** which form is the default without a language? Hindi
  practice, or a neutral form?
- **Inventory:** a full list needs more fonts, and the Bengali, Gujarati
  and other script traditions if the scheme is extended.
