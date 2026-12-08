# Notes on the typology

Hand-written observations on [`README.md`](README.md) (which is generated).
Figures are for Noto Sans Devanagari 2.007.

## Size of the inventory

- 845 glyphs, of which **222 are variants** of another glyph (same content,
  different shape). That leaves **623 distinct graphemic units**.
- Of the 623: 184 conjuncts, 112 consonant letters (full and half), 82 Vedic
  and annotation marks, 65 punctuation and symbols, 65 fused mark clusters,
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
