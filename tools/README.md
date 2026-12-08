# tools

Script-agnostic Python tools. Install dependencies from the repository root:

```bash
python3 -m pip install -r requirements.txt
```

HarfBuzz comes from [`uharfbuzz`](https://github.com/harfbuzz/uharfbuzz),
which bundles its own HarfBuzz build (currently 15.0.0). No system
HarfBuzz or `hb-shape` binary is needed, and results are the same on every
platform. Unicode properties come from `unicodedata2` (Unicode 18.0) plus
the UCD files in [`data/ucd/`](../data/ucd/).

| Tool | What it does |
|------|--------------|
| `shape.py` | Shape a string and show the glyphs, clusters and positions. `--trace` prints the buffer after every reordering step and GSUB/GPOS lookup that changed it, labelled with its feature. `--svg` renders the result (`--direction ttb` for vertical). |
| `glyph_inventory.py` | Dump every glyph in a font with its cmap mapping, GDEF class, GSUB provenance, and a *shaping witness*: the shortest generated string that HarfBuzz actually turns into that glyph. Private-use code points are recorded but don't count as encoding a glyph. |
| `extract_features.py` | Extract the OpenType feature code from a Glyphs source as a `.fea` file, exactly as the compiler sees it. |
| `restore_glyph_names.py` | Put the source's glyph names back into a font built by gftools/fontmake, which renames them in `post`. Changes only the `post` table, and checks each glyph against the source and the cmap before renaming. |
| `ucd.py` | Shared Unicode property lookups (Indic_Syllabic_Category, Indic_Positional_Category, Script_Extensions, …). |

## `shape.py` examples

```bash
python3 tools/shape.py Deva/noto/fonts/NotoSansDevanagari-Regular.ttf "र्क्षिं" --trace
```

```text
trace:
  end preprocess-text           U+0930=0 | U+094D=0 | U+0915=2 | U+094D=2 | U+0937=4 | U+093F=4 | U+0902=4
  end reordering indic initial  ra-deva=0 | halant-deva=0 | iMatra-deva=4 | ka-deva=2 | halant-deva=2 | ssa-deva=4 | anusvara-deva=4
  GSUB lookup 101 [akhn]        ra-deva=0 | halant-deva=0 | iMatra-deva=4 | k_ssa-deva=2 | anusvara-deva=2
  GSUB lookup 103 [rphf]        reph-deva=0 | iMatra-deva=4 | k_ssa-deva=2 | anusvara-deva=2
  end reordering indic final    iMatra-deva=0 | k_ssa-deva=0 | reph-deva=0 | anusvara-deva=0
  GSUB lookup  38 [pres]        iMatra-deva=0 | k_ssa-deva=0 | reph_anusvara-deva=0
  GSUB lookup  45 [pres]        iMatra-deva.10=0 | k_ssa-deva=0 | reph_anusvara-deva=0
  GSUB lookup 141 [abvs]        iMatra_reph_anusvara-deva.10=0 | k_ssa-deva=0 | NullMark=0
```

Each entry is `glyph=cluster`; the cluster is the index of the first input
code point the glyph came from.

Other options:

```bash
python3 tools/shape.py FONT "U+091D" --lang NEP              # OpenType language tag or BCP 47
python3 tools/shape.py FONT "९" --features ss01              # features: 'ss01,-abvs'
python3 tools/shape.py "FONT[wdth,wght].ttf" "क" --variations wght=900,wdth=62.5
python3 tools/shape.py FONT "क्षि" --svg out.svg --direction ttb
```

Notes:

- Use the **static** Regular font when you want glyph names. The variable
  TTF has no glyph names (`post` table format 3), so names show up as
  `uniXXXX` or `gidN`.
- `--direction ttb` shows HarfBuzz's literal vertical output. Devanagari
  has no vertical metrics and is normally rotated in vertical text
  (UAX #50 `Vertical_Orientation=R`), so for Devanagari this mainly tests
  the tooling.
