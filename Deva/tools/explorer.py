#!/usr/bin/env python3
"""Build the glyph typology explorer: one self-contained HTML page.

Reads each font's ../typology/<font>/glyphs.json and its Regular font, draws every glyph from
its outlines (so unencoded variants can be shown individually), assembles
the cross-product "system" grids, and writes ../explorer/index.html from
explorer_template.html.

Usage (from Deva/):
    python3 tools/explorer.py
"""

from __future__ import annotations

import json
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DEVA = HERE.parent
FONTS = [  # (id, label, font file, typology dir)
    ("sans", "Sans", DEVA / "noto/fonts/NotoSansDevanagari-Regular.ttf",
     DEVA / "typology/NotoSansDevanagari"),
    ("serif", "Serif", DEVA / "noto/fonts/NotoSerifDevanagari-Regular.ttf",
     DEVA / "typology/NotoSerifDevanagari"),
]
TEMPLATE = HERE / "explorer_template.html"
OUT = DEVA / "explorer/index.html"

import sys  # noqa: E402

sys.path.insert(0, str(HERE))
from typology import CONSONANTS, NUKTA_LETTER, TYPES  # noqa: E402


def outlines(tt: TTFont) -> dict[str, dict]:
    gs = tt.getGlyphSet()
    out = {}
    for name in tt.getGlyphOrder():
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
        gs[name].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))  # y down
        out[name] = {"d": pen.getCommands(),
                     "b": [round(v) for v in bp.bounds] if bp.bounds else None}
    return out


def systems(names: set[str], glyphs: list[dict]) -> dict:
    def g(n):
        return n if n in names else None

    # 1. Consonant × form
    cons_rows = []
    for stem in CONSONANTS:
        if stem in ("glottalstop",) or CONSONANTS[stem][1] == "nukta":
            continue
        full = {"yheavya": "yaheavy"}.get(stem, stem)
        half = {"yheavya": "y_heavy"}.get(stem, stem[:-1])
        nl = NUKTA_LETTER.get(stem)
        nf = g(f"{nl}-deva") if nl else None
        nh = (g(f"{nl[:-1]}-deva") if nl else None) or g(f"{half}_nukta-deva")
        rak_f, rak_h = g(f"{half}_ra-deva"), g(f"{half}_r-deva")
        if stem == "yheavya":
            rak_f, rak_h = g("y_ra_heavy-deva"), g("y_r_heavy-deva")
        nrak_f = (g(f"{nl[:-1]}_ra-deva") if nl else None) or g(f"{half}_ra_nukta-deva")
        nrak_h = (g(f"{nl[:-1]}_r-deva") if nl else None) or g(f"{half}_r_nukta-deva")
        cons_rows.append({
            "label": CONSONANTS[stem][0], "group": CONSONANTS[stem][1],
            "cells": [g(f"{full}-deva"), g(f"{half}-deva"), rak_f, rak_h, nf, nh, nrak_f, nrak_h],
        })

    # 2. Which consonant pairs ligate (2-consonant conjuncts without rakār)
    pairs = []
    for x in glyphs:
        if x["type"] != "conjunct" or x["variant"]:
            continue
        cons = [p[1] for p in x["parts"] if p[0] == "cons"]
        if len(cons) != 2 or any(c.startswith("ra:sub") for c in cons):
            continue
        a, b = (c.split(":")[0] for c in cons)
        pairs.append({"a": CONSONANTS[a][0], "b": CONSONANTS[b][0],
                      "form": cons[1].split(":")[1], "g": x["name"]})

    # 3. Marks above: vowel sign × {∅, ṁ, m̐, reph, reph+ṁ, reph+m̐} × length
    above_rows = [("eMatra", "e"), ("aiMatra", "ai"), ("ayMatra", "ay"), ("eCandraMatra", "ê"),
                  ("eShortMatra", "ĕ"), ("oeMatra", "ö"), ("iiMatra", "ī"), ("iMatra", "i")]
    above_cols = ["", "anusvara", "candraBindu", "reph", "reph_anusvara", "reph_candraBindu"]
    above = []
    for tok, label in above_rows:
        row = []
        for col in above_cols:
            stem = f"{tok}_{col}-deva" if col else f"{tok}-deva"
            lengths = [g(stem)] + [g(f"{stem}.{i:02d}") for i in range(1, 16)]
            row.append(lengths)
        above.append({"label": label, "cells": row})

    # 4. Marks below: {∅, nukta} × {∅, rakār} × below sign
    below_rows = [("uMatra", "u"), ("uuMatra", "ū"), ("rVocalicMatra", "r̥"),
                  ("rrVocalicMatra", "r̥̄"), ("lVocalicMatra", "l̥"), ("llVocalicMatra", "l̥̄"),
                  ("ueMatra", "ü"), ("uueMatra", "ǖ"), ("halant", "virāma"), (None, "(none)")]
    below = []
    for tok, label in below_rows:
        cells = []
        for pre in ("", "nukta_", "rakar_", "nukta_rakar_"):
            if tok is None:
                cells.append(g(f"{pre[:-1]}-deva") if pre else None)
            else:
                cells.append(g(f"{pre}{tok}-deva"))
        below.append({"label": label, "cells": cells})

    # 5. Vedic accents above: default + 5 positions
    vedic = []
    for tok, label in [("udatta-deva", "udātta"), ("doubleSvarita-vedic", "double svarita"),
                       ("ringAbove-vedic", "ring above"), ("doubleRingAbove-vedic", "double ring above")]:
        vedic.append({"label": label,
                      "cells": [g(tok)] + [g(f"{tok}.alt{i:02d}") for i in range(1, 6)]})

    return {"consonants": cons_rows, "pairs": pairs, "above": above, "below": below,
            "vedic": vedic}


def font_data(fid: str, label: str, font_path: Path, typ_dir: Path) -> dict:
    tt = TTFont(font_path)
    glyphs = json.loads((typ_dir / "glyphs.json").read_text())
    shapes = outlines(tt)
    names = {x["name"] for x in glyphs}
    rows = []
    for x in glyphs:
        sh = shapes[x["name"]]
        rows.append({
            "i": x["gid"], "n": x["name"], "t": x["type"], "s": x["subtype"], "f": x["form"],
            "v": x["value"], "c": x["composition"], "va": x["variant"], "vo": x["variant_of"],
            "k": x["kind"], "w": x["witness"], "a": x["advance"], "b": sh["b"], "d": sh["d"],
        })
    name = tt["name"].getDebugName(1)
    version = tt["name"].getDebugName(5).replace("Version ", "").split(";")[0]
    return {"id": fid, "label": label, "font": f"{name} {version}", "glyphs": rows,
            "systems": systems(names, glyphs)}


def main() -> None:
    data = {
        "types": [{"id": t, "title": ti, "desc": de} for t, ti, de in TYPES],
        "fonts": [font_data(*f) for f in FONTS],
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", blob)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT}: {len(html) / 1024:.0f} KiB", file=sys.stderr)


if __name__ == "__main__":
    main()
