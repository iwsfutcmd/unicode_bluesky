# Glyph typology

Every glyph of each font, sorted by **what it depicts**, not by how Unicode
encodes it. See [`NOTES.md`](NOTES.md) for hand-written observations.

Two classifiers produce the same columns:

- [`../tools/typology.py`](../tools/typology.py) reads a glyph's meaning off
  its name. It works for the Noto fonts, which follow Noto's naming scheme.
- [`../tools/typology_shaped.py`](../tools/typology_shaped.py) works from
  shaping evidence instead: the code point or substitution rule that
  produces each glyph, the feature it belongs to, and whether shaping a
  string with and without a mark makes the glyph appear. It is used for
  fonts that name glyphs their own way (Shobhika, Siddhanta).
  - Checked against the name-based typology of Noto Sans, it agrees on
    99.9% of reachable glyphs' types, 99.9% of values and 99.3% of variant
    flags.
  - On Noto Serif it agrees on 99.6% of reachable glyphs' types. Its
    unreachable glyphs carry no shaping evidence at all, so this classifier
    leaves them unclassified.
  - It also runs on the Noto fonts (`glyphs.shaped.json`), so that all
    four fonts' glyphs can be matched by written unit in the explorer.

| Font | Classified by | Glyphs | Variants | Distinct | Unreachable | Private-use only | Other scripts | Unclassified |
|------|---------------|-------:|---------:|---------:|------------:|-----------------:|--------------:|-------------:|
| [Noto Sans Devanagari](NotoSansDevanagari/README.md) 2.007 | name | 845 | 222 | 623 | 30 | 0 | 0 | 0 |
| [Noto Serif Devanagari](NotoSerifDevanagari/README.md) `main` | name | 997 | 301 | 696 | 197 | 0 | 0 | 0 |
| [Shobhika](Shobhika/README.md) 1.050 | shaping | 2,500 | 148 | 2,352 | 151 | 95 | 505 | 134 |
| [Siddhanta](Siddhanta/README.md) 1.000 | shaping | 1,980 | 463 | 1,517 | 13 | 471 | 472 | 67 |

"Private-use only": the glyph has a private-use code point, and no
shaping rule produces it. "Unclassified": nothing (code point, rule,
name or identical outline) links the glyph to a written unit. Most are
private-use glyphs without readable names.

Each folder holds `README.md` (tables by type), `glyphs.tsv`,
`glyphs.json` and `sheets/` (one SVG specimen sheet per type). The
[explorer](../explorer/index.html) shows all four fonts, and its Compare
view lines them up by written unit.
