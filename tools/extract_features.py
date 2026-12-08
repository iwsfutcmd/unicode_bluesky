#!/usr/bin/env python3
"""Extract the OpenType feature code from a Glyphs source as a .fea file.

Uses glyphsLib's Glyphs→UFO conversion, i.e. exactly the feature code the
font compiler (fontmake/ufo2ft) receives, so it can be read and grepped
alongside the compiled font. Noto's source glyph names are the same as in
the built fonts.

Not included: features that ufo2ft generates at compile time from anchors
and kerning (mark/mkmk/abvm/blwm positioning, kern). Those are only in the
compiled GPOS table.

Usage:
    python tools/extract_features.py SOURCE.glyphspackage OUT.fea [--check FONT]

With --check, the result is parsed against FONT's glyph set.
"""

import argparse
import logging
from pathlib import Path

from glyphsLib import GSFont, to_ufos


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--check", type=Path, metavar="FONT")
    args = ap.parse_args(argv)

    logging.getLogger("glyphsLib").setLevel(logging.ERROR)
    font = GSFont(str(args.source))
    ufos = to_ufos(font, minimal=True)
    texts = {u.features.text for u in ufos}
    if len(texts) != 1:
        raise SystemExit("feature code differs between masters; not handled")
    header = (
        f"# OpenType feature code of {font.familyName} "
        f"(version {font.versionMajor}.{font.versionMinor:03d}),\n"
        f"# extracted from {args.source.name} by tools/extract_features.py.\n"
        "# Do not edit by hand. Anchor-generated positioning (mark, mkmk, abvm,\n"
        "# blwm) and kerning are added by the compiler and are not shown here.\n\n"
    )
    args.out.write_text(header + texts.pop(), encoding="utf-8")

    if args.check:
        from fontTools.feaLib.parser import Parser
        from fontTools.ttLib import TTFont

        names = TTFont(args.check).getGlyphOrder()
        Parser(str(args.out), glyphNames=names).parse()
        print(f"{args.out}: parses against {args.check.name}")


if __name__ == "__main__":
    main()
