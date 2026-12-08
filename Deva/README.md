# Deva — Devanagari

Clean-slate encoding research for Devanagari (ISO 15924 `Deva`).

## Basis

Our working basis is **Noto Sans Devanagari** as of upstream `main`
(currently font version 2.007), in [`noto/`](noto/). We compare it
with three other designs: **Noto Serif Devanagari** (also from `main`), and
two conjunct-heavy Sanskrit fonts, **Shobhika** (IIT Bombay, OFL) in
[`shobhika/`](shobhika/) and **Siddhanta** (Mihail Bayaryn,
CC BY-NC-ND, used here for non-commercial research) in
[`siddhanta/`](siddhanta/). Glyphs that only one design has, or that one design draws but
never uses, show which units are properties of the writing system and
which are choices made by a font.
Its glyph repertoire and shaping logic (GSUB/GPOS) give us a concrete
inventory of the visual units a renderer actually has to produce today —
a useful starting point for asking which of those units a novel encoding
should treat as atomic, which as composed, and which not at all.

See [`noto/UPSTREAM.md`](noto/UPSTREAM.md) for exact provenance.

## Contents

| Path | What |
|------|------|
| [`ANALYSIS.md`](ANALYSIS.md) | Where the Unicode encoding fails, with shaping evidence from the fonts ([`analysis/examples.md`](analysis/examples.md)); how each font draws every two-consonant cluster ([`analysis/conjunct_forms.md`](analysis/conjunct_forms.md)) |
| [`proposals/`](proposals/) | Design of a new encoding: decisions, open questions, and a prototype converter |
| [`noto/`](noto/) | Upstream snapshot: Sans and Serif fonts, and their Glyphs sources (OFL) |
| [`shobhika/`](shobhika/), [`siddhanta/`](siddhanta/) | The two conjunct-heavy comparison fonts, with provenance and licenses |
| [`inventory/`](inventory/) | Generated glyph inventory of each font, with a shaping witness for each glyph, and each font's feature code |
| [`typology/`](typology/) | Glyphs of each font sorted by what they depict (ignoring Unicode), with specimen sheets; [`NOTES.md`](typology/NOTES.md) has observations |
| [`explorer/`](explorer/) | Interactive explorer of all four typologies, switchable between fonts, with a Compare view that lines the fonts up by written unit: open `explorer/index.html` in a browser (self-contained, works offline apart from web fonts) |
| [`tools/`](tools/) | Devanagari-specific tools (`typology.py`, `typology_shaped.py`, `explorer.py`, `encoding_examples.py`, `conjunct_forms.py`) |
| `Makefile` | `make` regenerates `inventory/`, `typology/`, `explorer/` and `analysis/` for all four fonts, and tests the proposal prototype |

To study how a particular string is shaped:

```bash
python3 ../tools/shape.py noto/fonts/NotoSansDevanagari-Regular.ttf "र्क्षिं" --trace
```

The files under `noto/` and `shobhika/` are unmodified upstream snapshots,
licensed under the SIL OFL 1.1, not MIT. `siddhanta/` is under CC BY-NC-ND 3.0
(see [`siddhanta/LICENSE.md`](siddhanta/LICENSE.md)). Anything we derive from them
should live outside those folders.
