# Where the Unicode encoding of Devanagari fails

Observations from the glyph inventories and typologies of Noto Sans
Devanagari 2.007 and Noto Serif Devanagari (`main`), shaped with HarfBuzz
15.0.0. The aim is to list the places where the current encoding (Unicode,
inherited from ISCII-88) pushes writing-system structure into font logic,
and what a clean-slate encoding has to decide instead.

Every example is cited by number. The numbers point to
[`analysis/examples.md`](analysis/examples.md), which
[`tools/encoding_examples.py`](tools/encoding_examples.py) generates. It
lists each example's code points, its Unicode normalization and combining
classes, and the glyphs each font produces. Values are ISO 15919.
"Unreachable" means no input produces the glyph (see
[`inventory/`](inventory/)).

## Summary

| # | Problem | What the encoding does | What a new encoding has to decide |
|---|---------|------------------------|-----------------------------------|
| 1 | One virama, three jobs | U+094D kills the vowel, triggers conjuncts, and shows as a visible sign; ZWJ/ZWNJ adjust it | Whether "no vowel" and "how to join" are separate things |
| 2 | Ra by font magic | Reph, rakār, eyelash ra and the ra + u ligatures come only from shaping | Whether reph and rakār are units of the script |
| 3 | Vowel letters vs. signs | Separate atomic letters; spelling them out is refused, with no equivalence | One vowel inventory or two |
| 4 | Nukta letters | Two encodings, normalized to the decomposed one; fonts treat them as letters | Letter or letter + diacritic |
| 5 | Mark order | Most marks have ccc 0, so order is not normalized; wrong order is refused | A fixed slot order, or marks as properties of a syllable |
| 6 | Logical vs. visual vs. glyph order | i-sign drawn before, reph drawn after, glyphs fused across both | Whether the akṣara is the unit |
| 7 | No cluster structure | The font rebuilds clusters with greedy lookups, and some rules can never fire | Explicit cluster boundaries |
| 8 | Invalid text | Sequences the script never uses can be encoded; the shaper flags only some | A grammar of well-formed syllables |
| 9 | Language tags | Ligature vs. half form, letter shapes and digits depend on a tag | Which differences are identity and which are style |
| 10 | Font vs. script | Two fonts give a different answer for the same text | Which units are fixed by the script |
| 11 | Conjunct repertoire | Shobhika draws over six times as many conjuncts as Noto Sans, and hide some glyphs behind private-use code points | Whether conjunct shapes are units at all, or always composed |

## 1. One virama, three jobs

U+094D DEVANAGARI SIGN VIRAMA is used for three unrelated things:

1. **Phonology:** the consonant has no vowel.
2. **Rendering request:** join this consonant to the next one. The font
   then picks a ligature (1a क्ष → `k_ssa`) or a half form (1e स्त →
   `s ta`).
3. **Visible sign:** the virama stroke itself, word-finally (1d क्) or
   wherever the font has nothing else to draw.

The writer cannot choose between 2 and 3. They can only add hints:

- ZWJ after the virama asks for a half form. 1b क्‍ष gives `k ssa`, so it
  breaks the kṣ ligature.
- ZWNJ asks for a visible virama (1c).

Both are format characters with no meaning of their own, and neither
guarantees anything:

- **ZWJ silently turns into a visible virama.** Neither font has a d half
  form, so द्‍ध with ZWJ gives `da halant dha` (1i). That is the same as
  the ZWNJ request (1j).
- **The same sequence renders as a half form in one font and a ligature in
  the other.**
  - ल्त is `l ta` in Sans but `l_ta` in Serif (1m).
  - ब्ध is `b_dha` in Sans but `b.alt dha` in Serif (1n).
- **The result changes when a consonant is added.** द्य is the ligature
  `d_ya` (7a), but द्य्व becomes `da halant y va` (7c): the d is now shown
  with a visible virama. See §7.

The fonts show the effect on the glyph inventory:

- 131 half-form glyphs in Sans and 135 in Serif are reachable, all from
  the same U+094D.
- Serif also draws half forms of ṅ, ṭ, ṭh, ḍ, ḍh and d that no input
  produces. Its designer expected them to be used; the shaping logic
  decided otherwise.

So whether a stem is half, ligated or killed is not stored in the text. It
comes out of the font's coverage.

**Decision for a new encoding.** Separate the phonological fact (a
consonant without a vowel, inside a cluster) from the rendering. If the
visible virama is meaningful, encode it as its own thing. It is: Sanskrit
halanta at the end of a word, and explicit virama in transliterated or
pedagogical text.

## 2. Ra by font magic

Ra has more contextual forms than any other consonant, and none of them is
encoded:

- **Reph:** ra + virama before a consonant (2a र्क → `ka reph`). It is
  encoded first and drawn last, above the end of the cluster.
- **Rakār:** virama + ra after a consonant (2b क्र → `k_ra`). After a
  round-bottomed letter it becomes a caret, which is a separate glyph (2c
  ट्र → `tta rakar`).
  - It occurs in 126 of the 194 reachable conjunct glyphs in Sans (125 of
    195 in Serif).
  - Some rakār conjuncts are their own ligatures (2k श्र → `sh_ra`).
- **Eyelash ra** (Marathi, Nepali) has two encodings that give the same
  glyph:
  - र्‍क, ra + virama + ZWJ (2d);
  - ऱ्क, U+0931 + virama (2e).

  U+0931 RRA was encoded for transliterating the Dravidian ṟa.
- **Ra + u/ū ligatures** (2f रु, 2g रू): the vowel sign attaches beside
  the ra instead of below it.
- **Reph fused into vowel signs.** The reph is a consonant, but 75 glyphs
  in each font fuse it into the i- or ī-sign, often together with a nasal
  sign:
  - 2h र्कि → `iMatra_reph.04 ka`;
  - 2i र्कीं → `ka iiMatra_reph_anusvara.03`.

  The fonts differ here. 6d र्क्खिं gives Sans
  `iMatra_reph_anusvara.15 k kha`, but Serif
  `iMatra.15 k kha reph_anusvara`.

A writer sees reph, rakār and eyelash ra as distinct written signs, but
the encoding offers only "ra + virama + position". Which form appears
depends on what is adjacent, on ZWJ, and, for eyelash ra, on which of two
code points was typed.

**Decision for a new encoding.**
- Reph and rakār are traditional graphemes with fixed behaviour. Either
  encode them, or define ra-in-cluster precisely enough that every
  renderer must produce the same form.
- Eyelash ra must have one encoding.

## 3. Vowel letters and vowel signs

Each vowel exists twice: as an independent letter and as a dependent
sign. Unicode encodes both, and treats the obvious spelled-out form as
**invalid, not equivalent**:

- अ + ा (3b) is not canonically equivalent to आ (3a), and HarfBuzz
  inserts a dotted circle: `a dottedCircle aaMatra`.
- The same happens for अ + ो (3d) vs. ओ (3c).
- Yet the fonts *draw* ऐ as `e eMatra` (3e), which is exactly the
  sequence they refuse when it is typed (3f एे →
  `e dottedCircle eMatra`).

The two encodings are not unified by normalization. They are kept apart
by the shaper refusing one of them, which leaves two ways to write the
same vowel, one of them marked as an error.

**Decision for a new encoding.** Choose one model:
- one vowel inventory, with the independent form derived from position
  (no consonant before it); or
- two inventories that genuinely cannot be confused.

## 4. Nukta letters

क़ (qa) can be encoded as U+0958, or as U+0915 + U+093C (क + nukta).
They are canonically equivalent. Because U+0958 is excluded from
composition, NFC turns it *into* the decomposed form (4a), so normalized
text never contains the precomposed letter.

The fonts treat nukta letters as letters with their own half and rakār
forms:
- 4c क़्ष → `q ssa`;
- 4d ज़्र → `z_ra`.

Serif also keeps unreachable precomposed glyphs (`gha_nukta`,
`jha_nukta`, …) from an older model.

Nukta has ccc 7, but the vowel signs have ccc 0, so canonical ordering
never moves a nukta back to its consonant. Typed after the i-sign (5f कि़,
vs. 5e क़ि), it stays there: the shaper places it on the i-sign glyph,
with no dotted circle. The two orders are different text that looks
almost the same, and neither is flagged.

**Decision for a new encoding.** Choose whether ka with nukta is a letter
(as Urdu and Persian loanwords, and Sindhi, treat it) or a letter plus a
diacritic. Then allow one encoding.

## 5. Mark order is not normalized

Anusvara, candrabindu, visarga and all vowel signs have Canonical
Combining Class 0. So canonical ordering never reorders them, and the
same syllable typed in two orders gives two different texts. The shaper
accepts one order and refuses the other:

- कें (5a, e-sign then anusvara) → `ka eMatra_anusvara`;
- कंे (5b, anusvara then e-sign) → `ka anusvara dottedCircle eMatra`;
- किं vs. कंि (5c vs. 5d): the same.

Only nukta (7), virama (9) and the Vedic accents (220/230) have non-zero
classes. Canonical ordering is therefore useless for exactly the marks
that are most often typed out of order.

**Decision for a new encoding.** A syllable has a fixed set of slots:
- cluster;
- nukta;
- vowel;
- nasalization (anusvara or candrabindu);
- visarga;
- Vedic accents.

Either the encoding enforces that slot order, or the marks become
properties of the syllable, not separate characters.

## 6. Logical, visual and glyph order

- **The i-sign** is typed after its consonant and drawn before it (6a
  कि → `iMatra.04 ka`).
  - Its length depends on the **whole cluster** it reaches over. There
    are sixteen lengths in each font (`iMatra`, `.01`–`.15`), and the
    fonts choose different lengths for the same text:
    - 6b क्ति: Sans `.14`, Serif `.15`;
    - 6c स्त्रि: Sans `.12`, Serif `.14`.
  - One glyph's witness is seven code points long (6d र्क्खिं).
- **Reph** is typed first and drawn last (§2).
- **Fused glyphs mix both.** A glyph like `iMatra_reph_anusvara` combines
  the first-drawn sign (i), the last-drawn sign (reph) and a mark that
  was typed last (anusvara). In glyph order it comes *before* the
  consonants. So a consonant ends up inside a vowel's glyph, and neither
  logical nor visual order puts the parts of that glyph next to each
  other.

None of this is wrong for rendering: it is how Devanagari is written. But
it means the smallest unit that can be rendered on its own is the whole
akṣara (orthographic syllable), not a character.

**Decision for a new encoding.**
- Encode in phonological order. That is already true, and it is right.
- Make the akṣara explicit, because the renderer needs it anyway (§7).

## 7. Clusters are not encoded

The text is a flat sequence, and the font rebuilds the cluster structure
with ordered, greedy lookups. That can fail:

- `d_y` is the half-form ligature that द्य्व needs. It exists in both
  fonts but is **unreachable**: the lookup that makes it needs
  `da halant y-deva`, and `y-deva` is produced by that same lookup later
  in the line.
- So द्य gives `d_ya` (7a), but द्य्व gives `da halant y va` (7c): a
  visible virama in the middle of a word.

The shaper also has to find akṣara boundaries itself. Its rules decide,
for example:
- where a misplaced nukta goes (5f);
- that a mark with no base gets a dotted circle (8d).

**Decision for a new encoding.** Mark where an akṣara starts and ends,
explicitly or by an unambiguous grammar, so that renderers don't each
infer it.

## 8. Text the script doesn't allow is encodable

The encoding is a free sequence of code points. Validity is enforced, if
at all, by the shaper inserting dotted circles, and it does so
inconsistently:

- No dotted circle for two ā-signs (8a काा → `ka aaMatra aaMatra`).
- No dotted circle for an i-sign on a vowel letter (8b अि →
  `iMatra a`).
- No dotted circle for an anusvara on a dead consonant (8c क्ं).
- No dotted circle for a nukta after a vowel sign (5f).
- A dotted circle for an anusvara with no base (8d).

Spoofing, search and collation all have to work around sequences that no
writer intends.

**Decision for a new encoding.** Define the well-formed syllable, so that
validation is a property of the encoding rather than of one shaper.

## 9. Language tags change what the text says

The same code points give different glyphs depending on the
language-system tag:

- **Conjunct structure:**
  - क्त is a half form by default (9a `k ta`) and a ligature for
    Sanskrit (9b `k_ta.SAN`);
  - ल्र (9c/9d) and श्ल differ for Marathi.
- **Letter shape:** झ differs for Nepali (9e/9f); ल and श differ for
  Marathi.
- **Digits:** the Nepali nine is reached **only** with `ss01`, not with
  the Nepali language tag (9g/9h). Serif's source on `main` moved it from
  `locl` to `ss01`, so this is deliberate.

Some of these are style (the Marathi la is the same letter drawn
differently). Others change the structure the reader sees: ligature vs.
half form is the same choice as in §1, now made by a language tag instead
of by the font's coverage.

**Decision for a new encoding.** Separate:
- regional letter-shape styles, which are not identity;
- conjunct conventions: whether a convention is fixed by the writing
  system, the language, or the typeface.

## 10. What comparing two fonts shows

The two Noto designs come from the same project, the same glyph-naming
scheme and the same shaping model, so the differences between them are
the design choices a single encoding leaves to fonts:

- **They agree on most units.** 775 glyph names are reachable in both.
  Among non-variant conjuncts, only `b_dha` is Sans-only, and only
  `l_ta`, `l_ya`, `ny_ca` and `s_ma` are Serif-only.
- **They agree on the i-sign system:** 103 length variants each, the
  same sixteen lengths.
- **They disagree on:**
  - which consonant pairs ligate (§1);
  - whether reph fuses into the vowel sign (6d);
  - which i-sign length a cluster gets (6b, 6c);
  - contextual alternates: Sans has `.alt` forms of eight full
    consonants, Serif has `.alt` half forms and `.short` forms.
- **Serif carries leftovers.** 187 of its glyphs are orphans: unused half
  and rakār forms, precomposed nukta letters, an older Vedic positioning
  scheme, and duplicates under older names. They are evidence of earlier
  encodings and shaping models that the font outlived.

Everything the two designs share is a candidate for an encoded unit.
Everything on which they disagree, for the same input, is a rendering
choice the encoding currently cannot express or constrain. The
explorer's Compare view ([`explorer/index.html`](explorer/index.html),
`#compare`) shows each glyph name side by side.

## 11. What conjunct-heavy fonts show

Adding two fonts made for Sanskrit, Shobhika and Siddhanta, changes the
picture from §10. Their glyphs are matched to the Noto ones by written
unit (consonants, rakār, reph, marks), not by glyph name; see
[`typology/README.md`](typology/README.md) for how.

| | Noto Sans | Noto Serif | Shobhika | Siddhanta |
|---|--:|--:|--:|--:|
| Devanagari glyphs | 845 | 997 | 1,995 | 1,508 |
| Distinct units | 615 | 605 | 1,718 | 975 |
| Conjunct units | 187 | 226 | 1,214 | 547 |
| Ligated two-consonant pairs | 59 | 62 | 574 | 159 |
| Most consonants in one conjunct glyph | 3 | 3 | 5 | 4 |
| Reached only by a private-use code point | 0 | 0 | 92 | 465 |
| Units no other font has | 12 | 2 | 1,090 | 372 |

- **The fonts agree on the system, not on the conjuncts.** 338 of the
  2,300 units appear in all four fonts, but only 79 of the 1,596 conjunct
  units do. Every font has the same consonants, half forms, rakār, reph
  and vowel signs; which clusters become one ligature is a design choice.
- **The same text has two structures.** Shobhika draws a conjunct such as
  a five-consonant cluster as one glyph. Siddhanta builds vertical
  conjuncts from small stacked pieces that hang under the preceding
  consonant (433 such glyphs). Noto uses half forms. All three are correct
  renderings of the same character sequence, so the encoding cannot say
  whether a cluster is horizontal, stacked or ligated (§1, §7).
- **Private-use code points are a second, older encoding layer.**
  Siddhanta has 471 glyphs, and Shobhika 95, that no Unicode text
  reaches: alternate letter shapes, numbered conjunct variants and half
  forms. Users who want them type private-use characters, which is the
  same problem §9 describes for language tags, with worse consequences:
  the text no longer means anything without that font.

An encoding cannot list every conjunct a font might draw: nearly four in
five of the conjunct units here exist in only one font. What it can fix is the
structure underneath them (which consonants form the cluster, and where
the vowel and the marks go), and leave the drawing to the font.

## Not part of the writing system

Some glyphs exist only to make the shaping engine work:

- `NullMark`: an empty, zero-width mark left behind after a fused glyph absorbs a
  reph or a nasal sign (2h, 5c);
- `dottedCircle`;
- the `.alt` e-sign forms that are never reached in Serif;
- the UI-height variants that Sans ships in its non-UI build.

They are useful as evidence of where the model strains. They are not
units of the script, and the [typology](typology/) puts them under
*Technical glyphs*.
