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

The files under `noto/` are an unmodified upstream snapshot and are
licensed under the SIL OFL 1.1, not MIT. Anything we derive from them
should live outside `noto/`.
