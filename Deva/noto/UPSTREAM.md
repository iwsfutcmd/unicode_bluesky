# Upstream provenance

Unmodified snapshot of **Noto Sans Devanagari** as of upstream `main` of
[notofonts/devanagari](https://github.com/notofonts/devanagari).
We track `main`, not tagged releases.

- Upstream `main` commit: `7810f785f3e530048852cd14c226e8b3d3b4654f`
  (snapshot taken 2026-12-08; font version 2.007)
- Built fonts: from release
  [`NotoSansDevanagari-v2.007`](https://github.com/notofonts/devanagari/releases/tag/NotoSansDevanagari-v2.007)
  (commit `e123d230c160ebe949d731cc19017cdb354180d1`). `main` has no built
  binaries; its Noto Sans Devanagari sources and build config are
  byte-identical to that release (the only commits since touch the
  `Makefile` and `scripts/read-config.py`), so these binaries are what
  `main` builds to.
- License: SIL Open Font License 1.1 — see [`OFL.txt`](OFL.txt),
  [`AUTHORS.txt`](AUTHORS.txt), [`CONTRIBUTORS.txt`](CONTRIBUTORS.txt)

## Contents

| Path | From |
|------|------|
| `fonts/NotoSansDevanagari[wdth,wght].ttf` | release zip, `unhinted/variable-ttf/` |
| `fonts/NotoSansDevanagari-Regular.ttf` | release zip, `unhinted/ttf/` |
| `fonts/NotoSansDevanagari-Regular.otf` | release zip, `unhinted/otf/` |
| `sources/NotoSansDevanagari.glyphspackage` | repo `sources/` at `main` commit above |
| `sources/config-sans-devanagari.yaml` | repo `sources/` at `main` (gftools-builder config) |

Unhinted builds were chosen because hinting is irrelevant to this research
and the unhinted files are smaller. The UI variant and Noto Serif
Devanagari were not imported.

Regular (static TTF): 845 glyphs, 281 mapped code points, of which 211 are
in Devanagari blocks (Devanagari, Devanagari Extended, Devanagari
Extended-A, Vedic Extensions). The remainder is the GF Latin Core subset
merged in from Noto Sans.

## SHA-256

```
9f82923465ef82fb86c6b99cbdd4947ba832fe3335948de815b18adfd75947c7  fonts/NotoSansDevanagari[wdth,wght].ttf
9c7d935139ea6a1e6ad9dbac4f6d27ece1e04bca8123c8888d00a0f9df4724cd  fonts/NotoSansDevanagari-Regular.ttf
5f7aa01bf11eee437e1ac0d94b4bc4fb118be4b0ed4f66a18b3a0f64603457c8  fonts/NotoSansDevanagari-Regular.otf
```

## Refreshing from `main`

When upstream `main` changes the Noto Sans Devanagari sources, re-copy
`sources/NotoSansDevanagari.glyphspackage` and
`sources/config-sans-devanagari.yaml`, rebuild the fonts (or take them
from a newer release if one matches `main`), and update the commit and
checksums above.
