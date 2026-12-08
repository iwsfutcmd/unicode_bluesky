#!/usr/bin/env python3
"""Give a compiled TTF the glyph names of its Glyphs source.

Some Noto build pipelines rename glyphs on export (e.g. `a-deva` becomes
`uni0905`, `ayMatra-deva` becomes `ayMatradeva`). The names carry the
designer's analysis of each glyph, which the research tools rely on, so this
puts the source names back.

Only the `post` table changes: every other table refers to glyphs by ID, so
outlines, metrics, cmap and layout are byte-for-byte untouched. Before
renaming, the script checks that the binary's glyph order matches the
source's exported glyphs one-to-one (by Glyphs' production name, by name with hyphens
removed, or by the code point a `uniXXXX` name encodes), and refuses if anything disagrees.

Usage:
    python tools/restore_glyph_names.py SOURCE.glyphspackage IN.ttf OUT.ttf
"""

import logging
import re
import sys

from fontTools.ttLib import TTFont
from glyphsLib import GSFont
from glyphsLib.glyphdata import get_glyph


def main(src: str, inp: str, out: str) -> None:
    logging.getLogger("glyphsLib").setLevel(logging.ERROR)
    exported = [g for g in GSFont(src).glyphs if g.export]
    tt = TTFont(inp)
    order = tt.getGlyphOrder()  # decompiles only 'post'
    if len(order) != len(exported):
        sys.exit(f"glyph count differs: binary {len(order)}, source {len(exported)}")
    bad = []
    for b, g in zip(order, exported):
        uni = {int(u, 16) for u in (g.unicodes or [])}
        m = re.fullmatch(r"uni([0-9A-F]{4,6})|u([0-9A-F]{5,6})", b)
        prod = get_glyph(g.name, unicodes=list(uni) or None).production_name
        # a ".1" suffix disambiguates two source glyphs with the same production name
        bb = re.sub(r"\.\d+$", "", b)
        if {b, bb} & {g.name, g.name.replace("-", ""), g.production, prod}:
            continue
        if m and int(m.group(1) or m.group(2), 16) in uni:
            continue
        bad.append((b, g.name))
    if bad:
        sys.exit(f"{len(bad)} glyphs don't line up, e.g. {bad[:5]}")
    tt.setGlyphOrder([g.name for g in exported])
    if tt["post"].formatType != 2.0:
        sys.exit("expected post table format 2")
    tt["post"].extraNames = []
    tt["post"].mapping = {}
    tt.save(out)
    # verify: same glyph IDs behind every code point
    a, b = TTFont(inp).getBestCmap(), TTFont(out).getBestCmap()
    ga, gb = TTFont(inp).getGlyphOrder(), TTFont(out).getGlyphOrder()
    assert {k: ga.index(v) for k, v in a.items()} == {k: gb.index(v) for k, v in b.items()}
    print(f"{out}: {len(order)} glyphs renamed from source")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
