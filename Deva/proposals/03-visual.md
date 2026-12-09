# 03. Visual encodings

**Options.** Should the encoding follow the drawing rather than the
phonology, in its order, in its units, or both?

There are two separate axes:

| | Phonological | Visual |
|--|--|--|
| **Order** | Stored as spoken, or as the akṣara's structure: कि = क ि | Stored left to right as drawn: कि = ि क |
| **Units** | Letters, vowels, marks: ो is one vowel sign | Pieces of the drawing: ो = stem + e-mark, स = body + stem |

The options page shows both as rows **V1** (visual order) and **V2**
(visual order and visual pieces).

## Order

### What gets reordered today

In Devanagari, three things are drawn somewhere other than where they are
stored:

| What | Stored | Drawn |
|------|--------|-------|
| i-sign ि | After the cluster | Before the whole cluster, with a length that spans it (Noto has 16 lengths) |
| Reph | Before the cluster | After it, on its rightmost stem |
| Prishthamātrā ॎ (old-style e) | After the consonant | Before it |

Reph is handled in [01](01-ra.md#options-where-reph-is-stored): storing it
last in the akṣara, as a mark, removes its reordering without making the
encoding visual. Prishthamātrā is a style of the e-sign (see the analysis)
and needn't be encoded. That leaves **the i-sign**.

### The i-sign: two options

| | O1 Stored after the cluster: `स त ि` (स्ति) | O2 Stored before it: `ि स त` |
|--|--|--|
| 4. Reordering | The renderer moves it in front of the cluster | **None** |
| 1. Font magic | The font picks a length spanning the cluster | The same: it must look ahead instead of back |
| 2. Grapheme ↔ code point | Stored order differs from what the eye reads | **Stored order is reading order** |
| 3. Akṣara | Falls out: marks extend the akṣara | Needs a "prepend" rule so that ि joins the following akṣara (as UAX #29 does for Prepend characters) |
| 5. Units for editors | ि is a mark of its akṣara | ि comes before its akṣara: editors and IMEs need a prepend rule to attach it to the following consonant, and deleting one unit from the end of कि removes क |
| Search, sorting, transliteration | Read in order | Must move ि after its cluster first |
| Precedent | Every Indic script in Unicode | Thai and Lao pre-vowels: their collation needs a special rule, and UAX #29 lets the cursor stop between the vowel and its consonant |

**Comparison.** O2 is the only remaining way to take reordering out of
Devanagari entirely (goal 4) and to make stored order match reading order
(goal 2). Its cost falls on everything that reads the text for sound, and on the
akṣara rule that IMEs and editors depend on, which must look forward from
ि. How deletion behaves is up to them either way.

## Units: visual pieces

Today's fonts build many glyphs from parts:

- **A half form is the letter without its stem** for stemmed consonants.
  Shobhika's half glyphs are 23 to 41% narrower than the full letters for
  क ज स म ल झ (see `inventory/`).
- **The ā-sign ा is a stem.** ो and ौ are drawn as ा with the e- and
  ai-marks above.
- **In Marathi style, आ ओ औ are drawn as अ + ा (+ mark).** Unicode forbids
  exactly these visual spellings (its "do not use" sequences, [§3](../ANALYSIS.md#3-vowel-letters-and-vowel-signs)).

A visual-pieces encoding (V2) would make these the units: BODY + STEM for
a full letter, BODY alone for a half form, STEM for ā.

| | For | Against |
|--|--|--|
| 1. Font magic | No half forms to derive for stemmed letters | Ligatures, stacks and stemless letters (ङ छ ट ठ ड ढ द ह) don't split, so they stay atomic or font-made |
| 2. Grapheme ↔ code point | Each mark on paper is a code point | One letter is several code points, and which ones depends on the style |
| 3. Akṣara | | Must be parsed from pieces |
| Tradition test | | **Fails:** a stacked printing of the same word uses different pieces |
| Sound, search, collation | | Phonology must be parsed back out for every use except display |

**Precedent:**
- **8-bit Hindi font encodings** such as Kruti Dev, still common in Hindi
  typing, are visual in both order and pieces.
- **Zawgyi in Myanmar** was a visual encoding used alongside Unicode, and
  shows what it costs: years of text that could be read only with the
  right font.

**Comparison.** Bodies and stems are a good way to *build fonts* (a font
maker can compose half and full forms from them). As text they fail the
tradition test and hide the sound; in exchange they take all reordering
and most ligature lookup out of the font.
