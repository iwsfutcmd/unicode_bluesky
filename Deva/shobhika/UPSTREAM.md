# Upstream provenance: Shobhika

**Shobhika**, a Devanagari font for Sanskrit and scholarly text, developed
at IIT Bombay (SandHI / CISTS and IDC). Its Devanagari builds on
Yashomudra (Rājya Marāṭhī Vikās Saṃsthā), its Latin on PT Serif
(ParaType). License: SIL Open Font License 1.1; see [`OFL.txt`](OFL.txt),
[`AUTHORS.txt`](AUTHORS.txt), [`CONTRIBUTORS.txt`](CONTRIBUTORS.txt) and
[`Copyright.txt`](Copyright.txt).

- Repository: [Sandhi-IITBombay/Shobhika](https://github.com/Sandhi-IITBombay/Shobhika),
  `master` at commit `41d0f67b88bb8cf2982b0b9927498418f4a977f4`
  (2019-02-27), font version 1.050.
- Fonts: the `v1.05` release (`Shobhika-1.05.zip`). The repository holds
  no built fonts, and its sources are at the same version (1.050), so the
  release binaries are what it builds to. The same files are on CTAN
  (`fonts/shobhika`), byte-identical.
- Sources: FontLab 5 `.vfb` files plus the feature code (`GSUB`, `GPOS`,
  `GDEF`, `Groups`, `features`, `tables`, `version`) and
  `GlyphOrderAndAliasDB`, for Regular and Bold. `docs/Shobhika.pdf` (3 MB)
  was not copied.

| Path | From |
|------|------|
| `fonts/Shobhika-Regular.otf`, `fonts/Shobhika-Bold.otf` | release `v1.05` |
| `sources/Regular/`, `sources/Bold/`, `sources/tables`, `sources/version` | repository at the commit above |
| `sources/README.upstream.md` | the repository's `README.md` |

## Notes for the research

- It is CFF-based (OTF) with 1,000 units per em and 2,500 glyphs, 505 of
  them Latin and Cyrillic.
- Its GSUB has both `deva` and `dev2` script tags, and a `HIN` language
  system.
- It gives 95 glyphs private-use code points; 92 of the glyphs shown in
  the explorer can only be reached that way.

## SHA-256

```
bde48974337ea665b930d956c26d0b3884f1bc0549769bfb7d82caa3e0af181f  fonts/Shobhika-Regular.otf
107dbfae2a50a45891615b797ab1a446f936e401f81bcb7fa4b937ec9eb31026  fonts/Shobhika-Bold.otf
```
