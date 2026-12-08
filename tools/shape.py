#!/usr/bin/env python3
"""Shape text with HarfBuzz and show what happened.

A small, cross-platform stand-in for ``hb-shape`` built on uharfbuzz, with
extras for studying complex-script shaping:

* ``--trace``: print the glyph buffer after every shaping stage and GSUB/GPOS
  lookup that changed it, labelled with the feature it belongs to;
* ``--svg FILE``: render the shaped run to SVG (horizontal or vertical);
* code points, clusters, glyph names, advances and offsets in a table.

Examples:
    python tools/shape.py FONT "क्षि"
    python tools/shape.py FONT "र्क्षिं" --trace
    python tools/shape.py FONT "झ" --lang NEP
    python tools/shape.py FONT "U+0915 U+094D U+0937" --svg out.svg
    python tools/shape.py FONT "क्षि" --direction ttb --svg out.svg
    python tools/shape.py FONT "क" --variations wght=900,wdth=62.5
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ucd  # noqa: E402

_CP = re.compile(r"^(?:U\+|u\+|\\u|0x)?([0-9A-Fa-f]{4,6})$")


def parse_text(arg: str) -> str:
    """Accept literal text, or whitespace-separated code points (U+0915 …)."""
    tokens = arg.split()
    if tokens and all(_CP.match(t) for t in tokens) and any(t[:2].lower() in ("u+", "0x") for t in tokens):
        return "".join(chr(int(_CP.match(t).group(1), 16)) for t in tokens)
    return arg


def parse_features(spec: str | None) -> dict[str, bool | int]:
    feats: dict[str, bool | int] = {}
    for item in filter(None, (spec or "").split(",")):
        item = item.strip()
        if item.startswith("-"):
            feats[item[1:]] = False
        elif "=" in item:
            k, v = item.split("=", 1)
            feats[k.lstrip("+")] = int(v)
        else:
            feats[item.lstrip("+")] = True
    return feats


def parse_variations(spec: str | None) -> dict[str, float]:
    out = {}
    for item in filter(None, (spec or "").split(",")):
        k, v = item.split("=", 1)
        out[k.strip()] = float(v)
    return out


class Shaper:
    def __init__(self, font_path: Path, variations: dict[str, float] | None = None):
        self.path = font_path
        blob = hb.Blob.from_file_path(str(font_path))
        self.face = hb.Face(blob)
        self.font = hb.Font(self.face)
        if variations:
            self.font.set_variations(variations)
        self.tt = TTFont(font_path)
        self._lookup_features = self._map_lookups_to_features()

    def _map_lookups_to_features(self) -> dict[tuple[str, int], set[str]]:
        """(table, lookup index) → feature tags that reference it directly."""
        out: dict[tuple[str, int], set[str]] = {}
        for table in ("GSUB", "GPOS"):
            if table not in self.tt:
                continue
            for fr in self.tt[table].table.FeatureList.FeatureRecord:
                for li in fr.Feature.LookupListIndex:
                    out.setdefault((table, li), set()).add(fr.FeatureTag)
        return out

    def glyph_name(self, gid: int) -> str:
        return self.font.get_glyph_name(gid) or f"gid{gid}"

    def make_buffer(self, text, script, lang, direction) -> hb.Buffer:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if script:
            buf.set_script_from_ot_tag(script.lower()) if len(script) == 4 and script.islower() else setattr(buf, "script", script)
        if lang:
            if lang.isupper() or len(lang) == 4:
                buf.set_language_from_ot_tag(lang.ljust(4))
            else:
                buf.language = lang
        if direction:
            buf.direction = direction
        return buf

    def shape(self, text, *, script=None, lang=None, direction=None, features=None, trace=False):
        buf = self.make_buffer(text, script, lang, direction)
        steps: list[tuple[str, str]] = []
        if trace:
            table = {"v": None, "mapped": False}

            def on_message(msg: str):
                # Messages look like "start lookup 12 feature 'half'" or
                # "end table GSUB script tag 'dev2'"; record buffer after each.
                m = re.match(r"start table (\w+)", msg)
                if m:
                    table["v"] = m.group(1)
                    table["mapped"] = True  # code points are glyph IDs from here on
                if msg.startswith(("end lookup", "end table", "end preprocess")) or (
                    msg.startswith("end ") and "reorder" in msg
                ):
                    snap = self.serialize(buf, glyphs=table["mapped"])
                    if not steps or steps[-1][1] != snap:
                        steps.append((self._label(msg, table["v"]), snap))
                return True

            buf.set_message_func(on_message)
        hb.shape(self.font, buf, features or {})
        return buf, steps

    def _label(self, msg: str, table: str | None) -> str:
        m = re.match(r"end lookup (\d+)(?: feature '(\w+)')?", msg)
        if m:
            li = int(m.group(1))
            feat = m.group(2) or ",".join(sorted(self._lookup_features.get((table, li), set()))) or "-"
            return f"{table} lookup {li:>3} [{feat}]"
        return msg

    def serialize(self, buf: hb.Buffer, glyphs: bool = True) -> str:
        parts = []
        for info in buf.glyph_infos:
            parts.append(f"{self.glyph_name(info.codepoint) if glyphs else f'U+{info.codepoint:04X}'}={info.cluster}")
        return " | ".join(parts)


def render_svg(sh: Shaper, buf: hb.Buffer, path: Path, size: int = 200) -> None:
    upem = sh.face.upem
    vertical = buf.direction == "ttb"
    extents = sh.font.get_font_extents("ttb" if vertical else "ltr")
    asc, desc = extents.ascender, extents.descender
    paths, x, y = [], 0, 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = SVGPathPen(None)
        gx, gy = x + pos.x_offset, y + pos.y_offset
        sh.font.draw_glyph_with_pen(info.codepoint, TransformPen(pen, (1, 0, 0, -1, gx, -gy)))
        paths.append(f'<path d="{pen.getCommands()}"/>')
        x += pos.x_advance
        y += pos.y_advance
    margin = upem // 10
    if vertical:
        width = (asc - desc) if asc > 0 else upem
        vb = (-width // 2 - margin, -margin, width + 2 * margin, -y + 2 * margin)
    else:
        vb = (-margin, -asc - margin, x + 2 * margin, asc - desc + 2 * margin)
    scale = size / upem
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(str, vb))}" '
        f'width="{vb[2] * scale:.0f}" height="{vb[3] * scale:.0f}">'
        f'<g fill="currentColor">{"".join(paths)}</g></svg>\n'
    )
    path.write_text(svg, encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("Examples:")[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font", type=Path)
    ap.add_argument("text", help="text, or code points like 'U+0915 U+094D'")
    ap.add_argument("--script", help="ISO 15924 (Deva) or OpenType tag (dev2); default: guessed")
    ap.add_argument("--lang", help="BCP 47 (mr) or OpenType language tag (MAR)")
    ap.add_argument("--direction", choices=["ltr", "rtl", "ttb", "btt"])
    ap.add_argument("--features", help="e.g. 'ss01,-abvs,aalt=2'")
    ap.add_argument("--variations", help="e.g. 'wght=700,wdth=75'")
    ap.add_argument("--trace", action="store_true", help="show buffer after each lookup")
    ap.add_argument("--svg", type=Path, help="write rendering to this SVG file")
    args = ap.parse_args(argv)

    text = parse_text(args.text)
    sh = Shaper(args.font, parse_variations(args.variations))
    buf, steps = sh.shape(text, script=args.script, lang=args.lang, direction=args.direction,
                          features=parse_features(args.features), trace=args.trace)

    print(f"input:  {text}   ({ucd.fmt_cps(text)})")
    for i, ch in enumerate(text):
        cp = ord(ch)
        print(f"  [{i}] U+{cp:04X} {ucd.name(cp):<45} InSC={ucd.indic_syllabic_category(cp)}"
              f" InPC={ucd.indic_positional_category(cp)}")
    print(f"props:  script={buf.script} language={buf.language} direction={buf.direction}  "
          f"HarfBuzz {hb.version_string()}")
    if steps:
        print("\ntrace:")
        w = max(len(label) for label, _ in steps)
        for label, snap in steps:
            print(f"  {label:<{w}}  {snap}")
    print("\noutput:")
    print(f"  {'gid':>4}  {'glyph':<32} {'cl':>3} {'x_adv':>6} {'y_adv':>6} {'x_off':>6} {'y_off':>6}")
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        print(f"  {info.codepoint:>4}  {sh.glyph_name(info.codepoint):<32} {info.cluster:>3} "
              f"{pos.x_advance:>6} {pos.y_advance:>6} {pos.x_offset:>6} {pos.y_offset:>6}")
    if args.svg:
        render_svg(sh, buf, args.svg)
        print(f"\nwrote {args.svg}")


if __name__ == "__main__":
    main()
