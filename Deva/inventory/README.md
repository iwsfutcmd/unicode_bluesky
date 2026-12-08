# Glyph inventory: Noto Sans, Noto Serif, Shobhika, Siddhanta

Generated from [`../noto/`](../noto/), [`../shobhika/`](../shobhika/) and
[`../siddhanta/`](../siddhanta/) by `make` in [`Deva/`](../). Do not
edit these files by hand.

| File | Contents |
|------|----------|
| [`NotoSansDevanagari-Regular.summary.md`](NotoSansDevanagari-Regular.summary.md) | Counts, language-specific glyphs, and glyphs no string produces |
| [`NotoSansDevanagari-Regular.tsv`](NotoSansDevanagari-Regular.tsv) | One row per glyph, in glyph-ID order; for spreadsheets and `grep` |
| [`NotoSansDevanagari-Regular.json`](NotoSansDevanagari-Regular.json) | Same, plus per-code-point Unicode properties, bounding boxes, mark sets, glyf components, and every GSUB source rule |
| [`NotoSansDevanagari.fea`](NotoSansDevanagari.fea) | The font's OpenType feature code (from the Glyphs source) |

The same four files exist for Noto Serif Devanagari (`NotoSerifDevanagari-Regular.*`,
[`NotoSerifDevanagari.fea`](NotoSerifDevanagari.fea)). Shobhika
(`Shobhika-Regular.*`) and Siddhanta (`Siddhanta.*`) have the summary, TSV
and JSON but no `.fea`: Shobhika's feature code is in
[`../shobhika/sources/`](../shobhika/sources/), and Siddhanta has no
published sources.

## How each glyph is reached

Each glyph gets one of six `kind`s:

- **encoded**: some code point maps to it in `cmap`. Private-use code
  points don't count: they are a font's own shortcut, not text.
- **shaped**: not encoded, but HarfBuzz produces it for some string. The
  `witness` column holds the shortest such string found. If the glyph
  only appears under a language system or optional feature,
  `witness_config` says which (e.g. `lang=NEP`, `+ss01`).
- **pua-only**: reachable only through a private-use code point; no
  generated string produces it.
- **gsub-unwitnessed**: a GSUB rule outputs it, but no generated string
  triggered that rule.
- **component-only**: only used as a `glyf` component of other glyphs.
- **orphan**: none of the above.

Witnesses come from shaping about 540,000 generated strings under the
default settings, each language system in the font's GSUB (MAR, NEP, SAN,
SAT) and each optional feature (`ss01`). The strings are built from
Indic_Syllabic_Category: every character alone; clusters of 1 to 4
consonants with virama, nukta, ZWJ and ZWNJ; every dependent vowel, bindu
and visarga on those clusters; reph forms; Vedic and other marks after
vowel signs. A last pass takes each missing glyph's GSUB derivation, and
the witnesses of its GSUB inputs, and retries them with marks, a reph, or
a following consonant added. The derivation catches long clusters that the
generated strings only sample.

`gsub_derivation_glyph_order` expands a glyph's GSUB inputs recursively
down to encoded glyphs. It follows **glyph order**, i.e. the order after
the shaper's reordering, so it is not always valid Unicode. Rakar, for
example, derives as `र्` (ra + virama) although the text is `्र`. The
witness is the string that actually works.

## Columns (`.tsv`)

| Column | Meaning |
|--------|---------|
| `gid`, `name` | Glyph ID and production glyph name |
| `kind` | See above |
| `gdef_class` | GDEF glyph class: `base`, `mark`, `ligature`, `component`, or empty |
| `codepoints`, `unicode_name`, `insc` | cmap code points mapping to the glyph, with their names and Indic_Syllabic_Category |
| `advance` | Advance width in font units (upem 1000) |
| `gsub_features` | GSUB features whose lookups (directly or via contextual lookups) can output this glyph |
| `witness`, `witness_codepoints` | Shortest test string whose shaping produces the glyph |
| `witness_config` | Language system or feature needed for that, if not the default |
| `witness_count` | How many test strings produce the glyph under default settings: a rough measure of how often it is used |
| `gsub_derivation_glyph_order` | See above |

## Findings so far: Sans (v2.007)

- **845 glyphs**: 281 encoded, 534 reachable only through shaping, 20
  GSUB outputs that no string reaches, 1 used only as a component, 9
  orphans.
- Of the 534 shaped glyphs, 350 come from ligature substitutions
  (conjuncts, half forms, rakar forms, nukta forms). The other 178 come
  only from single substitutions: contextual variants such as the sixteen
  i-matra lengths, reph/bindu combinations, and Vedic accent positions.
- `pres` (210 glyphs), `abvs` (146), `half` (128) and `blws` (128) produce
  the most.
- 20 glyphs need a language system: Nepali `jha` and digits, Marathi `la`
  and `sha`, Sanskrit `k_ra` and `k_ta`, Santali nukta. The Nepali
  `nine-deva.NEP` is reached **only** with `ss01`, not with `lang=NEP`.
- **Dead rule:** `d_y-deva` (lookup 113, `half`) needs `da halant y-deva`,
  but `y-deva` is made by that same lookup further along the line, so the
  rule can never fire.
- The `.UI` glyphs (combining digits and letters, some Vedic signs) are
  only used by the UI variant of the font, but the non-UI build includes
  them anyway.
- Several witnesses are long. For example `iMatra_reph_anusvara-deva.15`
  needs `र्क्खिं` (7 code points): one visual unit, decided by the width
  of the whole conjunct.

## Findings so far: Serif (`main`, version string 2.006)

- **997 glyphs**: 282 encoded, 518 reachable only through shaping, 7 GSUB
  outputs that no string reaches, 3 used only as components, **187
  orphans**. So about one glyph in five can never appear in text.
- The orphans are mostly glyphs drawn for a design that the feature code
  does not use:
  - half forms of ṅ, ṭ, ṭh, ḍ, ḍh and d;
  - rakār forms such as `tt_ra`, `ng_ra` and `ch_ra`;
  - precomposed nukta letters (`gha_nukta`, `cha_nukta`, …);
  - an older set of Vedic accent position variants (`.alt1`–`.alt3`, `.ii*`);
  - duplicates under older glyph names, e.g. `rephanusvara`, `kadeva` and
    the misspelling `ghh_nuka`.
- `d_y-deva` is dead here as well (lookup 109). The `.alt` forms of the
  e-matra (`rclt`, lookup 177) are never reached either.
- Exactly the same 20 language-specific glyphs as Sans. `nine-deva.NEP` is
  reached only with `ss01` here as well.

## Findings so far: Shobhika (1.050)

- **2,500 glyphs**, 505 of them Latin and Cyrillic. 811 encoded, 1,443
  reached only through shaping, 95 only through a private-use code point,
  100 GSUB outputs that no generated string reaches, 51 orphans.
- `pres` alone produces 1,200 of the non-encoded glyphs: Shobhika draws
  conjuncts of up to five consonants as single glyphs.
- Most of the 100 unwitnessed glyphs are long conjuncts and mark
  combinations whose context the test strings don't supply.

## Findings so far: Siddhanta (1.000)

- **1,980 glyphs**, 472 of them Latin and Cyrillic.
- **1,237 glyphs have a private-use code point**, and **471 are reachable
  only that way**: numbered alternates (`jha1`, `kSa1`, `nava2`, `i16`) and
  half forms (`ardhajh1`) that no OpenType feature selects.
- Its GSUB has only the old `deva` script tag, so HarfBuzz uses the old
  Indic model. Many rules begin with a virāma: they build small **stacked**
  forms that hang under the preceding consonant, so vertical Sanskrit
  conjuncts are assembled from pieces. The typology counts 433 of them.

