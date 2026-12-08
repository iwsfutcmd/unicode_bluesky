# 02. Visible virāma and conjunct formation

**Status: decided** that the visible virāma and conjunct formation are
separate units. **Open:** whether conjunct formation should itself be
split by form (half, stacked, …).

## Decided: VIRAMA and CONJOINER

| Unit | Meaning | Drawn as | Example |
|------|---------|----------|---------|
| VIRAMA | The consonant has no vowel, and the akṣara ends here | Always the visible virāma stroke | जगत् = ज ग त VIRAMA |
| CONJOINER | The consonant has no vowel and joins the next consonant in the same akṣara | Any of the script's ways of drawing a cluster: ligature, half form, stacked form, or a visible virāma on the first consonant | क्ष = क CONJOINER ष |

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

### Consequence: inside a cluster, a visible virāma is a way of drawing it

The script allows several ways to draw the same cluster: as a ligature, as
a half form, stacked, or with a visible virāma on the first consonant. The
same Hindi or Sanskrit text is printed in each of these styles, depending
on the tradition, and it stays the same text.

The four fonts show the full range ([`../analysis/conjunct_forms.md`](../analysis/conjunct_forms.md)).
Noto writes ट्क and ड्ग with a visible virāma; Siddhanta stacks them, as
Sanskrit typography traditionally does. Standard Hindi spelling, as we
understand it, prefers a visible halant after the stemless consonants
ङ ट ठ ड ढ द; this still needs checking against the Central Hindi
Directorate's rules.

So **inside a cluster it is always CONJOINER, even when it is drawn as a
virāma.** VIRAMA means the akṣara ends: word-final, or a deliberate break
such as क्‌ष. Input methods will have to make this clear: a writer who
sees a virāma in ट्क should still type CONJOINER.

## Open question: one conjoiner, or several?

Should the encoding say *how* a cluster is drawn (half form, stacked,
ligature), or only *that* the consonants form one cluster?

### Evidence

- **The forms follow register and typographic tradition, not words.** No
  word is spelled differently because it uses a half form rather than a
  stacked one. The difference is Hindi vs. Sanskrit practice, or one
  typographer vs. another. We know of no minimal pair; finding one would
  change the answer.
- **The four fonts, as a sample of that practice, draw the same cluster in
  different ways.** All four draw it the same way for only 450 of the
  1,089 consonant pairs. Even Noto Sans and Serif, from one project, differ
  on 11.
- **The set of ligatures is open-ended.** Only 79 of 1,596 conjunct units
  are in all four fonts (§11). Which clusters get a ligature is a matter
  of tradition and taste, not something an encoding could list.
- **Writers do want control sometimes.** Today they use ZWJ (a half form
  instead of a ligature: क्‍ष) and ZWNJ (a visible virāma). Uses include
  Sanskrit editions, teaching material, and showing a cluster's parts.

### Options

| | Units | For | Against |
|--|-------|-----|---------|
| **A** | One CONJOINER. The form is the font's and the locale's choice. | One spelling per word. Search, collation and segmentation stay simple. Matches principle 1. | No way to ask for a form in plain text. Today's ZWJ uses are lost, or move to markup or font features. |
| **B** | One CONJOINER, plus optional form requests after it (half, stacked, no ligature). The requests are ignored for matching. | One spelling for matching, while keeping today's control, with defined meanings instead of ZWJ/ZWNJ guesswork. | Invisible characters: two texts that look different match, and two that match look different. Needs ignorable-character rules for identifiers and spoofing. |
| **C** | Two conjoiners: HALF (side by side) and STACK (one under the other). Ligatures stay the font's choice. | Records the main register difference (Hindi half forms, Sanskrit stacks), and EYELASH becomes "ra + HALF". | The same word gets two spellings, so search has to fold them. Every text has to commit to one style, although the same text is printed in both. |
| **D** | Separate units for half, stacked and ligature. | Full control. | The set of ligatures is open-ended and differs by tradition, so the encoding would have to fix one. Rejected. |

### Leaning

**A as the core, with B kept in reserve.** The same text is printed in
every style, so the form is presentation, and principle 1 keeps
presentation out of the text.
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
