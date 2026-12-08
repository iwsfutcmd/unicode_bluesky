# Deva — Devanagari

Clean-slate encoding research for Devanagari (ISO 15924 `Deva`).

## Basis

Our working basis is **Noto Sans Devanagari** as of upstream `main`
(currently font version 2.007), in [`noto/`](noto/).
Its glyph repertoire and shaping logic (GSUB/GPOS) give us a concrete
inventory of the visual units a renderer actually has to produce today —
a useful starting point for asking which of those units a novel encoding
should treat as atomic, which as composed, and which not at all.

See [`noto/UPSTREAM.md`](noto/UPSTREAM.md) for exact provenance.

## Contents

| Path | What |
|------|------|
| [`noto/`](noto/) | Upstream snapshot: fonts, Glyphs sources (OFL) |
| [`inventory/`](inventory/) | Generated glyph inventory, with a shaping witness for each glyph, and the font's feature code |
| [`typology/`](typology/) | Glyphs sorted by what they depict (ignoring Unicode), with specimen sheets; [`NOTES.md`](typology/NOTES.md) has observations |
| [`explorer/`](explorer/) | Interactive explorer of the typology: open `explorer/index.html` in a browser (self-contained, works offline apart from web fonts) |
| [`tools/`](tools/) | Devanagari-specific tools (`typology.py`, `explorer.py`) |
| `Makefile` | `make` regenerates `inventory/` |

To study how a particular string is shaped:

```bash
python3 ../tools/shape.py noto/fonts/NotoSansDevanagari-Regular.ttf "र्क्षिं" --trace
```

The files under `noto/` are an unmodified upstream snapshot and are
licensed under the SIL OFL 1.1, not MIT. Anything we derive from them
should live outside `noto/`.
