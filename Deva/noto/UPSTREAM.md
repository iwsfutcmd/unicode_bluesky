# Upstream provenance

Unmodified snapshot of **Noto Sans Devanagari v2.007** from
[notofonts/devanagari](https://github.com/notofonts/devanagari).

- Release: [`NotoSansDevanagari-v2.007`](https://github.com/notofonts/devanagari/releases/tag/NotoSansDevanagari-v2.007)
- Source commit: `e123d230c160ebe949d731cc19017cdb354180d1`
  (sources for Noto Sans Devanagari are identical at upstream `main`
  as of 2026-12-08, commit `7810f785f3e530048852cd14c226e8b3d3b4654f`)
- License: SIL Open Font License 1.1 — see [`OFL.txt`](OFL.txt),
  [`AUTHORS.txt`](AUTHORS.txt), [`CONTRIBUTORS.txt`](CONTRIBUTORS.txt)

## Contents

| Path | From |
|------|------|
| `fonts/NotoSansDevanagari[wdth,wght].ttf` | release zip, `unhinted/variable-ttf/` |
| `fonts/NotoSansDevanagari-Regular.ttf` | release zip, `unhinted/ttf/` |
| `fonts/NotoSansDevanagari-Regular.otf` | release zip, `unhinted/otf/` |
| `sources/NotoSansDevanagari.glyphspackage` | repo `sources/` at the commit above |
| `sources/config-sans-devanagari.yaml` | repo `sources/` (gftools-builder config) |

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
