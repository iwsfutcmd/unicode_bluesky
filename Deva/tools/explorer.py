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
FONTS = [  # (id, label, font file, typology dir, typology by glyph name?)
    ("sans", "Noto Sans", DEVA / "noto/fonts/NotoSansDevanagari-Regular.ttf",
     DEVA / "typology/NotoSansDevanagari", True),
    ("serif", "Noto Serif", DEVA / "noto/fonts/NotoSerifDevanagari-Regular.ttf",
     DEVA / "typology/NotoSerifDevanagari", True),
    ("shobhika", "Shobhika", DEVA / "shobhika/fonts/Shobhika-Regular.otf",
     DEVA / "typology/Shobhika", False),
    ("siddhanta", "Siddhanta", DEVA / "siddhanta/fonts/Siddhanta.ttf",
     DEVA / "typology/Siddhanta", False),
]
REF_SHAPED = DEVA / "typology/NotoSansDevanagari/glyphs.shaped.json"
TEMPLATE = HERE / "explorer_template.html"
OUT = DEVA / "explorer/index.html"

import sys  # noqa: E402

sys.path.insert(0, str(HERE))
from typology import CONSONANTS, NUKTA_LETTER, TYPES  # noqa: E402


def outlines(tt: TTFont) -> dict[str, dict]:
    """SVG path and bounds of every glyph, scaled to 1000 units per em, y down."""
    gs = tt.getGlyphSet()
    k = 1000 / tt["head"].unitsPerEm
    out = {}
    for name in tt.getGlyphOrder():
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
        gs[name].draw(TransformPen(pen, (k, 0, 0, -k, 0, 0)))
        out[name] = {"d": pen.getCommands(),
                     "b": [round(v * k) for v in bp.bounds] if bp.bounds else None}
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


def unit_sig(x: dict) -> str:
    """A font-independent key for what a glyph depicts (from the shaping-based typology)."""
    if not x["parts"]:
        return ""
    # consonants are identified by their reading (so that an encoded nukta letter and
    # one composed by the font match); everything else by its code point
    ps = "+".join(f"{r}:{v if r in ('cons', 'half', 'dead', 'rakar', 'reph', 'eyelash') or cp is None else cp}"
                  for r, v, cp in x["parts"])
    return f"{x['type']}|{x['form']}|{x['value']}|{ps}"


def systems_by_unit(glyphs: list[dict], shapes: dict) -> dict:
    """The Noto Sans system grids, filled with this font's glyphs for the same units."""
    ref = json.loads(REF_SHAPED.read_text())
    ref_sig = {x["name"]: unit_sig(x) for x in ref}
    ref_names = {x["name"] for x in ref}
    sans = systems(ref_names, json.loads((DEVA / "typology/NotoSansDevanagari/glyphs.json").read_text()))
    by_sig: dict[str, str] = {}
    for x in glyphs:
        if not x["variant"] and x["type"] not in ("unclassified", "technical"):
            by_sig.setdefault(unit_sig(x), x["name"])
    variants: dict[str, list[dict]] = {}
    for x in glyphs:
        if x["variant_of"]:
            variants.setdefault(x["variant_of"], []).append(x)

    def m(name):
        return by_sig.get(ref_sig.get(name)) if name else None

    def width(n):
        b = shapes[n]["b"]
        return b[2] - b[0] if b else 0

    # consonant grid: look each cell up by its reading, so that units Noto lacks still show
    ref_val = {x["name"]: x["value"] for x in ref}
    by_val: dict[tuple, str] = {}
    for x in glyphs:
        if not x["variant"] and x["type"] in ("consonant", "conjunct"):
            by_val.setdefault((x["type"], x["form"], x["value"]), x["name"])
    cons = []
    for r in sans["consonants"]:
        full = ref_val.get(r["cells"][0], "")
        nuk = ref_val.get(r["cells"][4]) or (full[:1] + "\u0326" + full[1:] if full else "")
        cells = []
        for v in (full, nuk):
            st = v[:-1] if v.endswith("a") else v
            cells += [by_val.get(("consonant", "full", v)), by_val.get(("consonant", "half", st)),
                      by_val.get(("conjunct", "full", st + "ra")), by_val.get(("conjunct", "half", st + "r"))]
        cells = [cells[0], cells[1], cells[2], cells[3], cells[4], cells[5], cells[6], cells[7]]
        cons.append({**r, "cells": cells})
    above = []
    for r in sans["above"]:
        row = []
        for ls in r["cells"]:
            base = m(ls[0])
            if not base:
                row.append([None])
                continue
            longer = sorted((x["name"] for x in variants.get(base, []) if x["variant"].startswith("length")),
                            key=width)
            row.append([base] + longer)
        above.append({"label": r["label"], "cells": row})
    below = [{**r, "cells": [m(c) for c in r["cells"]]} for r in sans["below"]]
    vedic = []
    for r in sans["vedic"]:
        base = m(r["cells"][0])
        pos = [x["name"] for x in variants.get(base, []) if x["variant"].startswith("position")] if base else []
        vedic.append({"label": r["label"], "cells": ([base] + pos + [None] * 5)[:6]})
    pairs = []
    for x in glyphs:
        if x["type"] != "conjunct" or x["variant"]:
            continue
        ps = [p for p in x["parts"] if p[0] in ("half", "cons", "dead")]
        if len(ps) != 2 or len(x["parts"]) != 2 or ps[0][0] != "half":
            continue
        a, b = (p[1][:-1] if p[1].endswith("a") else p[1] for p in ps)
        pairs.append({"a": a, "b": b, "form": "half" if ps[1][0] == "half" else "full", "g": x["name"]})
    return {"consonants": cons, "pairs": pairs, "above": above, "below": below, "vedic": vedic}


def font_data(fid: str, label: str, font_path: Path, typ_dir: Path, by_name: bool) -> dict:
    tt = TTFont(font_path)
    glyphs = json.loads((typ_dir / "glyphs.json").read_text())
    shaped = glyphs if not by_name else json.loads((typ_dir / "glyphs.shaped.json").read_text())
    sig = {x["name"]: unit_sig(x) for x in shaped if not x["variant"]}
    shapes = outlines(tt)
    names = {x["name"] for x in glyphs}
    rows = []
    n_other = 0
    for x in glyphs:
        if x["type"] == "other-script":  # Latin, Cyrillic …: counted, not drawn
            n_other += 1
            continue
        sh = shapes[x["name"]]
        rows.append({
            "i": x["gid"], "n": x["name"], "t": x["type"], "s": x["subtype"], "f": x["form"],
            "v": x["value"], "c": x["composition"], "va": x["variant"], "vo": x["variant_of"],
            "k": x["kind"], "w": x["witness"], "a": round(x["advance"] * 1000 / tt["head"].unitsPerEm),
            "b": sh["b"], "d": sh["d"],
            **({"u": sig[x["name"]]} if sig.get(x["name"]) and x["type"] not in ("unclassified", "technical") else {}),
        })
    name = tt["name"].getDebugName(1)
    version = tt["name"].getDebugName(5).replace("Version ", "").split(";")[0].split(" ")[0]
    return {"id": fid, "label": label, "font": f"{name} {version}", "glyphs": rows,
            "other": n_other, "byName": by_name, "total": len(glyphs),
            "systems": systems(names, glyphs) if by_name else systems_by_unit(glyphs, shapes)}


def main() -> None:
    data = {
        "types": [{"id": t, "title": ti, "desc": de} for t, ti, de in TYPES],
        "order": [v[0] for v in CONSONANTS.values()],  # traditional consonant order, for the pair grid
        "fonts": [font_data(*f) for f in FONTS],
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", blob)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT}: {len(html) / 1024:.0f} KiB", file=sys.stderr)


if __name__ == "__main__":
    main()
