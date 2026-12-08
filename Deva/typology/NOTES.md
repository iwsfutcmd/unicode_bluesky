# Notes on the typology

Hand-written observations on the generated typologies,
[`NotoSansDevanagari/`](NotoSansDevanagari/README.md) and
[`NotoSerifDevanagari/`](NotoSerifDevanagari/README.md).
Figures are for Noto Sans Devanagari 2.007 unless a section says otherwise.
The last section compares it with Noto Serif Devanagari.

## Size of the inventory

- 845 glyphs, of which **214 are variants** of another glyph (same content,
  different shape). That leaves **631 distinct graphemic units**.
- Of the 631: 187 conjuncts, 112 consonant letters (full and half), 82 Vedic
  and annotation marks, 70 fused mark clusters, 65 punctuation and symbols,
  30 numerals, 26 vowel letters, 25 vowel signs, 16 consonant–vowel-sign
  ligatures, 5 modifiers, 3 ra-forms, 10 technical.

## Consonant bodies

- **Full vs. half is systematic.** 135 glyphs are half forms (stemless,
  joining). Nearly every consonant and conjunct that ends in a stem has a
  half partner. The full/half split runs through the whole consonant system
  as an independent dimension.
- **Rakār is the most productive part.** 129 of the 198 conjuncts are
  "X + rakār" (`k_ra`, `k_r`, `k_ss_ra`, …), almost one per consonant, in
  both full and half form. Only 69 conjuncts are ligatures of other
  consonant pairs. In this font, consonant + subscript ra behaves more like
  a regular modified form of a consonant than like a conjunct.
- **Nukta letters** (`qa`, `za`, `fa`, …) have their own full and half forms
  and their own rakār forms (`q_ra`, `q_r`, `gh_ra_nukta`, …). In this font
  nukta is part of the letter's shape, not a separable mark (but see
  below-mark clusters).
- Additional letters (Sindhi implosives, Kashmiri heavy ya, Marwari ḍa, zha)
  have the same full/half/rakār system, sometimes incompletely.

## Vowels

- The **i-sign alone has 16 shapes** (default + 15 lengths), and ī-sign 4.
  The length is set by the width of the consonant or conjunct the sign
  arches over. The vowel is the same; only the stroke's reach changes.
- Most consonant–vowel-sign ligatures are with the below signs u, ū and r̥,
  on ra, ha, da, śa (`ru`, `rū`, `hu`, `hr̥`, `dr̥`, `śr̥`). There is no
  ligature with left, above or right signs; those signs vary in length or
  combine with other marks instead.

## Marks combine as products

Fused mark clusters are cross products of a few independent dimensions,
drawn as single glyphs so the marks don't collide:

- **Above the consonant:**
  `{e, ai, ĕ, ê, ö, ay, ī, i}-sign × {∅, reph} × {∅, anusvāra, candrabindu}`,
  and for the i/ī-signs also × their lengths (15 for i, which has no
  default here, and 4 for ī). That accounts for 90 of the 162 cluster
  glyphs.
- **Below the consonant:**
  `{∅, nukta} × {∅, rakār} × {u, ū, r̥, r̥̄, l̥, l̥̄, ü, ǖ-sign, virāma}`
  (28 glyphs).

So "reph", "anusvāra", "i-sign" and "length" are each an independent
dimension in the glyph inventory, whatever the encoding does with them.

## Vedic

- 82 distinct Vedic/annotation units, 55 variants. Every *position* variant
  (`.alt01`–`.alt05`) is a Vedic accent moved out of the way of a reph,
  anusvāra or candrabindu on an i-sign. The accent and the syllable's top
  marks compete for the same space.
- The superscript annotation signs (small digits and letters written above
  the line, `onecomb`, `kacomb`, …) ligate with each other (`one_ra`,
  `two_u`, …): a small writing system of its own above the main line.

## Not graphemic

- 30 `UI` variants (compact forms for tight line spacing) and 4 regional
  styles (Nepali, Marathi, Sanskrit, Santali; 22 glyphs in all) are style,
  not content. Any encoding would leave these to fonts and language tagging.

## Sans vs. Serif

Noto Serif Devanagari (`main`, version string 2.006) has 997 glyphs, 291 of
them variants, which leaves 706 distinct units. 187 of its glyphs are
orphans: nothing in the font produces them.

- **The two fonts agree on almost every reachable unit.** 775 glyph names are
  reachable in both. Among conjuncts that are not variants, only Sans has
  `b_dha`, and only Serif has `l_ta`, `l_ya`, `ny_ca` and `s_ma`. Which
  consonant pairs get a ligature is decided by the designer, and the
  designers mostly agree.
- **Half forms are where the fonts differ.** Serif draws 73 half forms but
  uses only 59. The other 14 are drawn and never produced:
  - ṅ, ṭ, ṭh, ḍ, ḍh and d;
  - their nukta forms;
  - ḍ̦, ḍ̦h, ṛh;
  - `ghh_nuka`.
  
  ङ्क, ट्ट and द्ध are ligatures in both fonts, so those half forms would
  only be needed before some other consonant. There, both fonts show a
  visible virama instead (and so does ZWJ, which asks for a half form:
  द्‍ध → `da halant dha`). Serif's designer drew the half forms anyway,
  which shows that "half form or visible virama" is a decision made by
  the font, not by the text.

- **Serif keeps an older layer.** It still has:
  - a second set of Vedic accent position variants;
  - precomposed nukta letters (`gha_nukta`, `jha_nukta`, …), although the
    shaper composes those from letter + nukta;
  - duplicates under older names (`kadeva`, `rephanusvara`).
  
  None of these is reachable. They are the remains of earlier encodings and
  earlier shaping models.
- **Variants:**
  - Both fonts have exactly 103 length variants. The plain i-sign comes in
    sixteen lengths, and each of its five combinations with reph and the
    bindus in fifteen; the ī-sign and its combinations come in four. The
    i-sign system is identical in the two designs.
  - Serif has 103 position variants against 31 in Sans. 61 of Serif's are
    unreachable, so it has 42 working position variants.
  - Sans has 30 `.UI` variants that Serif lacks.
