# 02. Visible virāma and conjunct formation

**Status: decided** that the visible virāma and conjunct formation are
separate units. **Open:** whether conjunct formation should itself be
split by form (half, stacked, …).

## Decided: VIRAMA and CONJOINER

| Unit | Meaning | Drawn as | Example |
|------|---------|----------|---------|
| VIRAMA | The consonant has no vowel, and the akṣara ends here | Always the visible virāma stroke | जगत् = ज ग त VIRAMA |
| CONJOINER | The consonant has no vowel and joins the next consonant in the same akṣara | Whatever the font draws for that cluster: ligature, half form, stacked form, or a visible virāma as a fallback | क्ष = क CONJOINER ष |

Today U+094D does both jobs, and ZWNJ and ZWJ steer between them
([§1](../ANALYSIS.md#1-one-virama-three-jobs)).

### Why

- **One code point, three jobs.** U+094D marks a missing vowel, asks for
  a conjunct, and is drawn as a visible stroke. The writer can only hint
  with ZWJ and ZWNJ, and the hints aren't reliable (§1).
- **Segmentation needs it.** Since Unicode 15.1, grapheme segmentation
  joins C + virāma + C into one cluster (rule GB9c), whatever the font
  draws. With CONJOINER and VIRAMA, the text itself says where the akṣara
  ends.
- **Precedent:**
  - Khmer separates COENG U+17D2 (forms subscripts, invisible) from
    VIRIAM U+17D1 (visible);
  - Myanmar split U+1039 VIRAMA (stacking, invisible) from U+103A ASAT
    (visible killer) in Unicode 5.1, to stop exactly this ambiguity.

### Consequence: a visible virāma inside a cluster is the font's choice

[`../analysis/conjunct_forms.md`](../analysis/conjunct_forms.md) shapes all
1,089 pairs of basic consonants (ra excluded) in the four fonts:

| Form | Noto Sans | Noto Serif | Shobhika | Siddhanta |
|---|--:|--:|--:|--:|
| ligature | 41 | 38 | 423 | 89 |
| stacked | 6 | 12 | 90 | 222 |
| half | 838 | 835 | 447 | 778 |
| visible virāma | 173 | 173 | 129 | 0 |
| near-full half form | 31 | 31 | 0 | 0 |

- **Noto has no half forms for the consonants without a vertical stem**
  (ङ ट ठ ड ढ द).
  - The common clusters get their own glyph: द्ध, द्य and द्व are
    ligatures, and ट्ट is stacked.
  - All other clusters fall back to a visible virāma (ट्क, ड्ग): 173
    pairs.
- **Siddhanta never shows a virāma.** It stacks those same clusters, as
  Sanskrit typography traditionally does. Shobhika stacks some and shows
  the virāma for others.
- **Standard Hindi spelling,** as we understand it, prefers a visible
  halant after these letters. We still need to check that against the
  Central Hindi Directorate's rules.

So for the same cluster, a visible virāma depends on the font's coverage
and on register (Hindi or Sanskrit). **Inside a cluster it is always CONJOINER,
even when it is drawn as a virāma.** VIRAMA means the akṣara ends:
word-final, or a deliberate break such as क्‌ष. Input methods will have to
make this clear: a writer who sees a virāma in ट्क (Noto) should still
type CONJOINER.

### Also found: a half form that hides the virāma

Noto's half cha (`ch-deva`) is the full letter छ less the short joint under
the headline, so छ्क is all but indistinguishable from छक. Shobhika's
`ardhaCha.dv` is drawn the same way. Today the text holds the difference,
but the reader can't see it. Whatever the answer to the open question, the
fonts need a visible form for every consonant body without a vowel.

## Open question: one conjoiner, or several?

Should the encoding say *how* a cluster is drawn (half form, stacked,
ligature), or only *that* the consonants form one cluster?

### Evidence

- **The fonts don't agree.** All four draw a cluster the same way for only
  450 of the 1,089 pairs. Only 6 are stacked in all four, and only 27
  ligated in all four.
- **Even sibling fonts disagree.** Noto Sans and Serif, from the same
  project, differ on 11 pairs (ligature vs. half or stacked).
- **The forms follow register and font, not words.** No word is spelled
  differently because it uses a half form rather than a stacked one. The
  difference is Hindi vs. Sanskrit practice, or one designer vs. another.
  We know of no minimal pair; finding one would change the answer.
- **The ligatures belong to each font.** Only 79 of 1,596 conjunct units
  are in all four fonts (§11). An encoding can't list them.
- **Writers do want control sometimes.** Today they use ZWJ (a half form
  instead of a ligature: क्‍ष) and ZWNJ (a visible virāma). Uses include
  Sanskrit editions, teaching material, and showing a cluster's parts.

### Options

| | Units | For | Against |
|--|-------|-----|---------|
| **A** | One CONJOINER. The form is the font's and the locale's choice. | One spelling per word. Search, collation and segmentation stay simple. Matches principle 1. | No way to ask for a form in plain text. Today's ZWJ uses are lost, or move to markup or font features. |
| **B** | One CONJOINER, plus optional form requests after it (half, stacked, no ligature). The requests are ignored for matching. | One spelling for matching, while keeping today's control, with defined meanings instead of ZWJ/ZWNJ guesswork. A font that can't comply falls back to its default. | Invisible characters: two texts that look different match, and two that match look different. Needs ignorable-character rules for identifiers and spoofing. |
| **C** | Two conjoiners: HALF (side by side) and STACK (one under the other). Ligatures stay the font's choice. | Records the main register difference (Hindi half forms, Sanskrit stacks), and EYELASH becomes "ra + HALF". | The same word gets two spellings, so search has to fold them. Most fonts can't comply (Noto stacks 6 of 1,089 pairs). Our data says it's style. |
| **D** | Separate units for half, stacked and ligature. | Full control. | Ligatures are font-specific (79 of 1,596 shared). The encoding would have to know each font's repertoire. Rejected. |

### Leaning

**A as the core, with B kept in reserve.** The data says the form is
presentation, and principle 1 says presentation stays out of the text.
If real uses need plain-text control (Sanskrit editions, teaching), B adds
it without creating a second spelling. C is worth keeping on the table only
if we find spellings that depend on the form.

### What would settle it

1. **Minimal pairs:** any word whose meaning or correct spelling depends on
   half vs. stacked vs. ligature. EYELASH vs. REPH is one, and it is
   already handled in [01](01-ra.md).
2. **Orthographic norms:** do the Hindi, Marathi, Nepali and Sanskrit
   standards *require* a form, or only prefer one? A requirement that
   varies by language is a locale rule, which A handles.
3. **Corpus:** how often real text uses ZWJ or ZWNJ after a virāma, and
   for what.
4. **A standalone half form** (क्‍ at the end of a word, used in
   teaching charts): under A it is C + CONJOINER with nothing following.
   Is that allowed, and how is it drawn?
