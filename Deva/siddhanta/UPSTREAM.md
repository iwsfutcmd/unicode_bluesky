# Upstream provenance: Siddhanta

**Siddhanta** by Mihail Bayaryn, a Devanagari font for Sanskrit with a very
large conjunct repertoire. License: CC BY-NC-ND 3.0; see
[`LICENSE.md`](LICENSE.md).

- Font version: `Version 1.000 2011 initial release` (head revision 1.0).
- Source of the file: CTAN, package
  [`akshar`](https://ctan.org/pkg/akshar), file `siddhanta.ttf` (dated
  2020-09-06 in the CTAN tree). The author's own download link (a Google
  Sites page linked from svayambhava.blogspot.com) no longer works, and
  svayambhava.org could not be reached with a valid TLS certificate. The
  author also publishes style variants (Calcutta, Bombay, Nepali) as
  separate fonts; they are not included.
- No sources: the font is distributed as a binary only.

| Path | From |
|------|------|
| `fonts/Siddhanta.ttf` | CTAN `macros/latex/contrib/akshar/siddhanta.ttf` |

## Notes for the research

- It is a TrueType font with 2,750 units per em and 1,980 glyphs.
- Its GSUB has only the old `deva` script tag, not `dev2`, so HarfBuzz
  shapes it with the original (pre-2008) Indic model.
- It also gives 1,292 glyphs **private-use code points** (from U+E001), so
  that conjuncts can be typed in software that does not shape. 465 of the
  glyphs shown in the explorer can *only* be reached that way: mostly
  alternate forms with no OpenType feature to select them.

## SHA-256

```
b02605f3813bc821dcd8636e3ef3fa0c457d8bcdbf7e697a2503c3ea56f4958c  fonts/Siddhanta.ttf
```
