#!/usr/bin/env python3
"""Survey how each font draws every two-consonant cluster C1 + virāma + C2.

For each pair of basic consonants (ra excluded: reph and rakār are separate
units in the proposal) and each font, shape the cluster with HarfBuzz and
classify what comes out, using the shaped typology of that font:

* ligature   one glyph holds both consonants, drawn side by side
* stacked    C2 sits under C1: one glyph that reaches well below the
             baseline, or C1 followed by a stacked lower form (Siddhanta)
* half       C1 as a half form, then C2
* virama     C1 with a visible virāma, then C2 (also a "half form" glyph that
             keeps the whole letter and has the virāma fused under it)
* near-full  the "half form" is all but the full letter (same box, at least
             95% of its ink): C1 + virāma + C2 is hard to tell from C1 + C2
* other      anything else (listed in the report)

Writes analysis/conjunct_forms.tsv (one row per pair) and
analysis/conjunct_forms.md (counts, agreement, examples).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.ttLib import TTFont

DEVA = Path(__file__).resolve().parent.parent

FONTS = [  # (label, font file, typology json with parts, inventory json)
    ("Noto Sans", "noto/fonts/NotoSansDevanagari-Regular.ttf",
     "typology/NotoSansDevanagari/glyphs.shaped.json", "inventory/NotoSansDevanagari-Regular.json"),
    ("Noto Serif", "noto/fonts/NotoSerifDevanagari-Regular.ttf",
     "typology/NotoSerifDevanagari/glyphs.shaped.json", "inventory/NotoSerifDevanagari-Regular.json"),
    ("Shobhika", "shobhika/fonts/Shobhika-Regular.otf",
     "typology/Shobhika/glyphs.json", "inventory/Shobhika-Regular.json"),
    ("Siddhanta", "siddhanta/fonts/Siddhanta.ttf",
     "typology/Siddhanta/glyphs.json", "inventory/Siddhanta.json"),
]

VIRAMA = "्"
RA = "र"
# basic consonants: U+0915–U+0939 without the precomposed nukta letters and ra
CONSONANTS = [chr(c) for c in range(0x0915, 0x093A) if chr(c) not in "ऩरऱऴ"]
FORMS = ["ligature", "stacked", "half", "virama", "near-full", "other"]
STACK_DEPTH = 0.18  # em below the lower of the two consonants' own bottoms


class Font:
    def __init__(self, label: str, path: str, typ: str, inv: str):
        self.label = label
        blob = hb.Blob.from_file_path(DEVA / path)
        self.hb = hb.Font(hb.Face(blob))
        tt = TTFont(DEVA / path)
        self.order = tt.getGlyphOrder()
        self.upm = tt["head"].unitsPerEm
        self.typ = {g["name"]: g for g in json.loads((DEVA / typ).read_text())}
        self.bbox = {g["name"]: g.get("bbox") for g in json.loads((DEVA / inv).read_text())["glyphs"]}
        cmap = tt.getBestCmap()
        self.full = {c: cmap.get(ord(c)) for c in CONSONANTS}
        self.adv = {n: tt["hmtx"][n][0] for n in self.order}
        self.glyphset = tt.getGlyphSet()
        self.ymin = {c: (self.bbox.get(cmap.get(ord(c))) or [0, 0, 0, 0])[1] / self.upm for c in CONSONANTS}

    def shape(self, text: str) -> list[str]:
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        hb.shape(self.hb, b, {})
        return [self.order[i.codepoint] for i in b.glyph_infos]

    def classify(self, c1: str, c2: str) -> tuple[str, list[str]]:
        names = self.shape(c1 + VIRAMA + c2)
        gs = [self.typ.get(n) or {} for n in names]
        # zero-width helpers (NullMark and the like) carry no content
        keep = [(n, g) for n, g in zip(names, gs) if g.get("type") not in ("technical",)]
        roles = [[p[0] for p in g.get("parts") or []] for _, g in keep]
        if any("virama" in r and "half" not in r for r in roles) or any(g.get("form") == "dead" for _, g in keep):
            return "virama", names
        if len(keep) == 1:
            n, g = keep[0]
            bb = self.bbox.get(n)
            if g.get("form") == "stacked" or (bb and bb[1] / self.upm < min(self.ymin[c1], self.ymin[c2]) - STACK_DEPTH):
                return "stacked", names
            return "ligature", names
        if len(keep) == 2:
            (n1, g1), (n2, g2) = keep
            if g2.get("form") == "stacked" or (roles[1] and roles[1][0] == "stack"):
                return "stacked", names
            if g1.get("form") == "half" or (roles[0] and roles[0][-1] == "half"):
                return self.half_or_dead(c1, n1), names
        return "other", names


def _half_or_dead(self, c1: str, half: str) -> str:
    """A "half form" as wide as the full letter keeps the whole body: with a
    virāma fused under it (Shobhika's ardhaNga.dv) it is a dead form."""
    full = self.full[c1]
    if self.same_drawing(half, full):
        return "near-full"
    if self.adv[half] < 0.95 * self.adv[full]:
        return "half"
    hb_, fb = self.bbox.get(half), self.bbox.get(full)
    if hb_ and fb and (fb[1] - hb_[1]) / self.upm > 0.15:
        return "virama"
    return "half"


def _same_drawing(self, a: str, b: str) -> bool:
    """Nearly the same ink: same box (within 1% em), area within 5%, same centroid."""
    ba, bb = self.bbox.get(a), self.bbox.get(b)
    if not ba or not bb or any(abs(x - y) > self.upm / 100 for x, y in zip(ba, bb)):
        return False
    st = []
    for n in (a, b):
        pen = StatisticsPen(glyphset=self.glyphset)
        self.glyphset[n].draw(pen)
        st.append((abs(pen.area), pen.meanX, pen.meanY))
    (ar1, x1, y1), (ar2, x2, y2) = st
    return abs(ar1 - ar2) <= 0.05 * max(ar1, ar2) and abs(x1 - x2) < self.upm / 100 and abs(y1 - y2) < self.upm / 100


Font.same_drawing = _same_drawing


Font.half_or_dead = _half_or_dead


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DEVA / "analysis")
    args = ap.parse_args(argv)

    fonts = [Font(*f) for f in FONTS]
    rows = []
    for c1 in CONSONANTS:
        for c2 in CONSONANTS:
            res = [f.classify(c1, c2) for f in fonts]
            rows.append((c1 + VIRAMA + c2, res))

    with open(args.out / "conjunct_forms.tsv", "w", encoding="utf-8") as fh:
        fh.write("cluster\t" + "\t".join(f"{f.label}\t{f.label} glyphs" for f in fonts) + "\n")
        for text, res in rows:
            fh.write(text + "\t" + "\t".join(f"{form}\t{' '.join(names)}" for form, names in res) + "\n")

    n = len(rows)
    L = ["# How fonts draw two-consonant clusters",
         "",
         "Generated by `tools/conjunct_forms.py`; do not edit by hand. Per-pair data:",
         "[`conjunct_forms.tsv`](conjunct_forms.tsv).",
         "",
         f"Every pair of the {len(CONSONANTS)} basic consonants (क–ह without ra and without the",
         f"precomposed nukta letters), {n:,} clusters in all, written C1 + virāma + C2",
         "and shaped with HarfBuzz under default settings. Ra is left out because",
         "reph and rakār are separate units in the proposal.",
         "",
         "- **ligature**: one glyph, consonants side by side",
         f"- **stacked**: C2 under C1, as one glyph reaching at least {STACK_DEPTH} em below the",
         "  consonants' own bottoms, or as C1 plus a stacked lower form",
         "- **half**: C1 as a half form, then C2",
         "- **virama**: C1 with a visible virāma, then C2. Includes glyphs that a font",
         "  names as half forms but that keep the whole letter with the virāma fused",
         "  under it (Shobhika's `ardhaNga.dv` and others)",
         "- **near-full**: the font's half form is all but the full letter (same",
         "  box, at least 95% of its ink), so C1 + virāma + C2 is hard to tell from",
         "  C1 + C2. Noto's half cha lacks only the joint under the headline, so",
         "  छ्क looks like छक",
         "",
         "## Forms per font",
         "",
         "| Form | " + " | ".join(f.label for f in fonts) + " |",
         "|---|" + "--:|" * len(fonts)]
    for form in FORMS:
        L.append(f"| {form} | " + " | ".join(f"{sum(r[1][i][0] == form for r in rows):,}" for i in range(len(fonts))) + " |")

    agree = Counter(len({fm for fm, _ in res}) for _, res in rows)
    L += ["", "## Agreement", "",
          "Number of different forms the four fonts use for the same cluster:", "",
          "| Forms | Clusters |", "|--:|--:|"]
    L += [f"| {k} | {agree[k]:,} |" for k in sorted(agree)]
    same = Counter(res[0][0] for _, res in rows if len({fm for fm, _ in res}) == 1)
    L += ["", "Where all four agree: " + ", ".join(f"{k} {v:,}" for k, v in same.most_common()) + "."]

    nn = Counter((res[0][0], res[1][0]) for _, res in rows)
    L += ["", "## Noto Sans against Noto Serif", "",
          "Same project, same shaping model, same naming. Rows: Sans; columns: Serif.", "",
          "| Sans \\ Serif | " + " | ".join(FORMS) + " |", "|---|" + "--:|" * len(FORMS)]
    for a in FORMS:
        L.append(f"| {a} | " + " | ".join(str(nn[(a, b)] or "") for b in FORMS) + " |")

    L += ["", "## Examples: clusters drawn three or more ways", ""]
    four = [(t, res) for t, res in rows if len({fm for fm, _ in res}) >= 3]
    L += ["| Cluster | " + " | ".join(f.label for f in fonts) + " |", "|---|" + "---|" * len(fonts)]
    for t, res in four[:25]:
        L.append(f"| {t} | " + " | ".join(fm for fm, _ in res) + " |")
    L.append(f"\n{len(four)} clusters get three or more different forms.")

    other = [(t, f.label, names) for t, res in rows for f, (fm, names) in zip(fonts, res) if fm == "other"]
    if other:
        L += ["", "## Unclassified results", "", f"{len(other)} results fit none of the forms, e.g.:", ""]
        L += [f"- {t} {lab}: `{' '.join(names)}`" for t, lab, names in other[:15]]
    (args.out / "conjunct_forms.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
