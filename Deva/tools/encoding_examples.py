#!/usr/bin/env python3
"""Shape the examples cited in Deva/ANALYSIS.md with both fonts.

Writes Deva/analysis/examples.md: for each example, its code points, Unicode
facts (NFC, canonical combining classes) where relevant, and the glyphs that
HarfBuzz produces with Noto Sans and Noto Serif Devanagari.

    python3 tools/encoding_examples.py            # from Deva/
"""
from __future__ import annotations

import sys
from pathlib import Path

import unicodedata2 as ud

DEVA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DEVA.parent / "tools"))
from shape import Shaper  # noqa: E402

FONTS = [("Sans", DEVA / "noto/fonts/NotoSansDevanagari-Regular.ttf"),
         ("Serif", DEVA / "noto/fonts/NotoSerifDevanagari-Regular.ttf")]
OUT = DEVA / "analysis/examples.md"

ZWJ, ZWNJ = "‍", "‌"

# (id, text, lang, features, note). Grouped by the section of ANALYSIS.md.
SECTIONS: list[tuple[str, list[tuple[str, str, str | None, dict | None, str]]]] = [
    ("1. One virama, three jobs", [
        ("1a", "क्ष", None, None, "virama → conjunct ligature"),
        ("1b", "क्" + ZWJ + "ष", None, None, "virama + ZWJ → half form requested"),
        ("1c", "क्" + ZWNJ + "ष", None, None, "virama + ZWNJ → visible virama requested"),
        ("1d", "क्", None, None, "word-final virama → visible virama"),
        ("1e", "स्त", None, None, "virama → half form (no ligature in either font)"),
        ("1f", "ट्ट", None, None, "virama → ligature in both fonts"),
        ("1g", "ङ्क", None, None, "ligature in both; Serif also draws an unused ṅ half form"),
        ("1h", "द्ध", None, None, "ligature in both; Serif also draws an unused d half form"),
        ("1i", "द्" + ZWJ + "ध", None, None, "ZWJ asks for a half form; there is none, so a virama shows"),
        ("1j", "द्" + ZWNJ + "ध", None, None, "ZWNJ: same result as 1i"),
        ("1k", "क्ष्म", None, None, "kṣ + m"),
        ("1l", "क्" + ZWJ + "ष्म", None, None, "ZWJ breaks kṣ apart"),
        ("1m", "ल्त", None, None, "Serif ligates l+t, Sans uses a half form"),
        ("1n", "ब्ध", None, None, "Sans ligates b+dh, Serif uses a half form"),
    ]),
    ("2. Ra by font magic", [
        ("2a", "र्क", None, None, "ra + virama before a consonant → reph"),
        ("2b", "क्र", None, None, "virama + ra after a consonant → rakār"),
        ("2c", "ट्र", None, None, "rakār after a round-bottomed letter → caret form"),
        ("2d", "र्" + ZWJ + "क", None, None, "ra + virama + ZWJ → eyelash ra"),
        ("2e", "ऱ्क", None, None, "U+0931 + virama → eyelash ra again"),
        ("2f", "रु", None, None, "ra + u-sign → ligature"),
        ("2g", "रू", None, None, "ra + ū-sign → ligature"),
        ("2h", "र्कि", None, None, "reph fused into the i-sign glyph"),
        ("2i", "र्कीं", None, None, "reph + anusvara fused into the ī-sign glyph"),
        ("2j", "र्र", None, None, "reph on ra"),
        ("2k", "श्र", None, None, "ś + rakār → its own ligature"),
    ]),
    ("3. Atomic and spelled-out vowels", [
        ("3a", "आ", None, None, "atomic ā"),
        ("3b", "अा", None, None, "a + ā-sign: refused"),
        ("3c", "ओ", None, None, "atomic o"),
        ("3d", "अो", None, None, "a + o-sign: refused"),
        ("3e", "ऐ", None, None, "atomic ai: drawn as e + e-sign"),
        ("3f", "एे", None, None, "e + e-sign: refused, though the font draws ऐ this way"),
        ("3g", "ऑ", None, None, "candra o: one glyph, but no decomposition either"),
    ]),
    ("4. Nukta letters", [
        ("4a", "क़", None, None, "U+0958 QA (composition-excluded)"),
        ("4b", "क़", None, None, "U+0915 + U+093C, its NFC/NFD form"),
        ("4c", "क़्ष", None, None, "nukta letter as a half form"),
        ("4d", "ज़्र", None, None, "U+095B ZA + rakār"),
    ]),
    ("5. Mark order", [
        ("5a", "कें", None, None, "e-sign then anusvara"),
        ("5b", "कंे", None, None, "anusvara then e-sign: same syllable, refused"),
        ("5c", "किं", None, None, "i-sign then anusvara"),
        ("5d", "कंि", None, None, "anusvara then i-sign: refused"),
        ("5e", "क़ि", None, None, "nukta then i-sign"),
        ("5f", "कि़", None, None, "nukta typed after the i-sign: not reordered, no dotted circle, drawn on the i-sign"),
    ]),
    ("6. Order: logical, visual, glyph", [
        ("6a", "कि", None, None, "i-sign: typed after, drawn before"),
        ("6b", "क्ति", None, None, "i-sign over a two-consonant cluster: longer"),
        ("6c", "स्त्रि", None, None, "i-sign over three consonants"),
        ("6d", "र्क्खिं", None, None, "reph + cluster + i-sign + anusvara → one fused glyph, long"),
    ]),
    ("7. The font has to rebuild clusters", [
        ("7a", "द्य", None, None, "d + ya: `d_y-deva` exists but is unreachable"),
        ("7b", "द्य्", None, None, "d + y + virama"),
        ("7c", "द्य्व", None, None, "d + y + v: `d_y` would be needed, so d gets a visible virama"),
    ]),
    ("8. Invalid text is representable", [
        ("8a", "काा", None, None, "two ā-signs"),
        ("8b", "अि", None, None, "i-sign on a vowel letter"),
        ("8c", "क्ं", None, None, "anusvara on a dead consonant"),
        ("8d", "ंक", None, None, "anusvara with no base"),
    ]),
    ("9. Language tags change the glyphs", [
        ("9a", "क्त", None, None, "default"),
        ("9b", "क्त", "SAN", None, "Sanskrit"),
        ("9c", "ल्र", None, None, "default"),
        ("9d", "ल्र", "MAR", None, "Marathi"),
        ("9e", "झ", None, None, "default"),
        ("9f", "झ", "NEP", None, "Nepali"),
        ("9g", "९", "NEP", None, "Nepali nine without ss01"),
        ("9h", "९", "NEP", {"ss01": True}, "Nepali nine with ss01"),
    ]),
]


def cps(s: str) -> str:
    return " ".join(f"U+{ord(c):04X}" for c in s)


def unicode_facts(s: str) -> str:
    facts = []
    n = ud.normalize("NFC", s)
    if n != s:
        facts.append(f"NFC → `{cps(n)}`")
    ccc = [ud.combining(c) for c in s]
    if any(ccc):
        facts.append("ccc " + " ".join(str(c) for c in ccc))
    return "; ".join(facts)


def glyphs(sh: Shaper, text: str, lang, feats) -> str:
    buf, _ = sh.shape(text, script="Deva", lang=lang, features=feats)
    names = [sh.glyph_name(i.codepoint).removesuffix("-deva") for i in buf.glyph_infos]
    return " ".join(names)


def main() -> None:
    shapers = [(label, Shaper(path)) for label, path in FONTS]
    lines = [
        "# Shaping examples for ANALYSIS.md",
        "",
        "Generated by [`../tools/encoding_examples.py`](../tools/encoding_examples.py); do not edit by hand.",
        "HarfBuzz output for each example, with Noto Sans Devanagari 2.007 and Noto Serif",
        "Devanagari (`main`). Glyph names drop the `-deva` suffix. `dottedCircle`",
        "means the shaper treated the sequence as invalid. `ccc` lists each code",
        "point's Canonical_Combining_Class.",
        "",
    ]
    for title, rows in SECTIONS:
        lines += [f"## {title}", "", "| # | Text | Code points | Settings | Sans | Serif | Note |",
                  "|---|------|-------------|----------|------|-------|------|"]
        for ex_id, text, lang, feats, note in rows:
            settings = ", ".join(filter(None, [f"lang={lang}" if lang else "",
                                               *(f"+{k}" for k in (feats or {}))]))
            outs = [glyphs(sh, text, lang, feats) for _, sh in shapers]
            facts = unicode_facts(text)
            lines.append(f"| {ex_id} | {text} | `{cps(text)}` | {settings} | "
                         + " | ".join(f"`{o}`" for o in outs)
                         + f" | {note}{'; ' + facts if facts else ''} |")
        lines.append("")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(OUT, file=sys.stderr)


if __name__ == "__main__":
    main()
