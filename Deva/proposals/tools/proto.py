#!/usr/bin/env python3
"""Prototype: convert Unicode Devanagari to the units of the proposal and back.

The proposal's new units have no code points yet. Here they are given
placeholder code points in Plane 15 private use (U+F0D00 …), so converted
text is still an ordinary string that can be searched, diffed and counted.
They are a testing device, not a code point proposal.

Decided units (see ../01-ra.md and ../02-virama.md):

  REPH       ra before a consonant or vocalic r in the same akṣara (र्क)
  RAKAR      ra after a consonant in the same akṣara (क्र)
  EYELASH    the Marathi/Nepali half ra (र्‍य, ऱ्य)
  VIRAMA     visible vowel killer; ends the akṣara (जगत्, क्‌ष)
  CONJOINER  joins two consonants into one akṣara, drawn however the font
             draws that cluster (क्ष, स्त, द्ध)

Not a settled unit, but needed so that no ZWJ or ZWNJ survives (goal 6):

  HALFREQ    today's ZWJ after a virāma, asking for a half form (क्‍ष). It is
             option B's form request (02-virama.md); options that treat the
             form as presentation drop it. Before a full ra (क्‍र) the ZWJ is
             absorbed: CONJOINER र already means a full ra joined to the
             cluster, as opposed to RAKAR.

Any other ZWJ or ZWNJ requested nothing and is dropped. The model never
contains either.

Usage:
  proto.py "कर्म क्रम वाऱ्याने"        show the conversion
  proto.py --test                      run the unit tests
  proto.py --roundtrip OUT.md          round-trip every inventory witness
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DEVA = Path(__file__).resolve().parents[2]

REPH, RAKAR, EYELASH, VIRAMA, CONJOINER, HALFREQ = (chr(0xF0D00 + i) for i in range(6))
NAMES = {REPH: "REPH", RAKAR: "RAKAR", EYELASH: "EYELASH", VIRAMA: "VIRAMA", CONJOINER: "CONJOINER",
         HALFREQ: "HALFREQ"}

RA, RRA, NUKTA, VIR, ZWJ, ZWNJ = "र", "ऱ", "़", "्", "‍", "‌"
VOCALIC_R = "ऋॠ"  # ऋ ॠ: the vowel letters that take reph in today's fonts


def is_consonant(c: str) -> bool:
    return "क" <= c <= "ह" or "क़" <= c <= "य़" or "ॸ" <= c <= "ॿ"


def to_model(text: str) -> str:
    """Unicode Devanagari → proposal units."""
    s = unicodedata.normalize("NFC", text).replace(RRA + VIR, RA + VIR + ZWJ)  # ऱ् is eyelash ra
    s = s.replace(RA + ZWJ + VIR, RA + VIR + ZWJ)  # so is र‍्, the older ZWJ-first spelling
    out: list[str] = []
    i, n = 0, len(s)
    in_cluster = False  # the previous unit was a consonant that can take a following one
    while i < n:
        c = s[i]
        nxt = s[i + 1] if i + 1 < n else ""
        nxt2 = s[i + 2] if i + 2 < n else ""
        if c == RA and nxt == VIR and not (out and out[-1] in (CONJOINER,)):
            # ra + virāma at the start of an akṣara
            if nxt2 == ZWJ:
                out.append(EYELASH)
                i += 3
                in_cluster = True
                continue
            if is_consonant(nxt2) or (nxt2 and nxt2 in VOCALIC_R):
                out.append(REPH)
                i += 2
                in_cluster = False
                continue
        if c == VIR:
            if nxt == RA and in_cluster:
                out.append(RAKAR)  # क्र: ra after a consonant
                i += 2
                continue
            if nxt == ZWNJ:
                out.append(VIRAMA)  # explicit visible virāma
                i += 2
                in_cluster = False
                continue
            if nxt == ZWJ:
                out.append(CONJOINER)
                if nxt2 != RA:
                    out.append(HALFREQ)  # क्‍ष: half form requested
                i += 2  # before a full ra the ZWJ is absorbed: क्‍र = क CONJOINER र
                continue
            if is_consonant(nxt):
                out.append(CONJOINER)
                i += 1
                continue
            out.append(VIRAMA)  # nothing to join: a dead consonant
            i += 1
            in_cluster = False
            continue
        if c in (ZWJ, ZWNJ):
            i += 1  # requested nothing: dropped (goal 6)
            continue
        out.append(c)
        in_cluster = is_consonant(c) or (c == NUKTA and in_cluster) or c == EYELASH
        i += 1
    return "".join(out)


def to_unicode(model: str) -> str:
    """Proposal units → Unicode Devanagari (the canonical spelling of each unit)."""
    out: list[str] = []
    for j, c in enumerate(model):
        nxt = model[j + 1] if j + 1 < len(model) else ""
        if c == REPH:
            out.append(RA + VIR)
        elif c == RAKAR:
            out.append(VIR + RA)
        elif c == EYELASH:
            out.append(RA + VIR + ZWJ)
        elif c == VIRAMA:
            out.append(VIR + (ZWNJ if is_consonant(nxt) or nxt == RA else ""))
        elif c == HALFREQ:
            out.append(ZWJ)
        elif c == CONJOINER:
            # a full ra after the conjoiner must not turn into rakār: क्‍र
            out.append(VIR + (ZWJ if nxt == RA else ""))
        else:
            out.append(c)
    return unicodedata.normalize("NFC", "".join(out))


def show(model: str) -> str:
    return " ".join(NAMES.get(c, c) for c in model)


# (Unicode input, expected units). Units written with the names above.
TESTS = [
    ("कर्म", "क REPH म"),
    ("क्रम", "क RAKAR म"),
    ("प्रकार", "प RAKAR क ा र"),
    ("धर्म", "ध REPH म"),
    ("वाऱ्याने", "व ा EYELASH य ा न े"),
    ("वार्‍याने", "व ा EYELASH य ा न े"),
    ("वार्याने", "व ा REPH य ा न े"),
    ("वार‍्याने", "व ा EYELASH य ा न े"),
    ("निर्ऋति", "न ि REPH ऋ त ि"),
    ("क्त्र", "क CONJOINER त RAKAR"),
    ("क्र्य", "क RAKAR CONJOINER य"),
    ("र्क्र", "REPH क RAKAR"),
    ("र्र", "REPH र"),
    ("क़्र", "क ़ RAKAR"),
    ("क्ष", "क CONJOINER ष"),
    ("विद्या", "व ि द CONJOINER य ा"),
    ("जगत्", "ज ग त VIRAMA"),
    ("जगत् ", "ज ग त VIRAMA  "),
    ("क्‌ष", "क VIRAMA ष"),
    ("क्‍ष", "क CONJOINER HALFREQ ष"),
    ("क्‍र", "क CONJOINER र"),
    ("क्‍", "क CONJOINER HALFREQ"),
    ("र्", "र VIRAMA"),
    ("पर्", "प र VIRAMA"),
    ("र्इ", "र VIRAMA इ"),
    ("रु", "र ु"),
    ("श्री", "श RAKAR ी"),
    ("कृष्ण", "क ृ ष CONJOINER ण"),
    ("आर्द्र", "आ REPH द RAKAR"),
    ("र्त्स्न्य", "REPH त CONJOINER स CONJOINER न CONJOINER य"),
]


def run_tests() -> int:
    fails = 0
    rev = {v: k for k, v in NAMES.items()}
    for text, want in TESTS:
        got = show(to_model(text))
        back = to_unicode(to_model(text))
        ok_model = got == want
        ok_back = back == unicodedata.normalize("NFC", text).replace(RRA + VIR, RA + VIR + ZWJ).replace(RA + ZWJ + VIR, RA + VIR + ZWJ)
        if not (ok_model and ok_back):
            fails += 1
            print(f"FAIL {text!r}: got [{got}] want [{want}]; back {back!r}")
        # units → Unicode → units is the identity
        m = "".join(rev.get(t, t) for t in want.split(" ")) if want.strip() == want else to_model(text)
        if to_model(to_unicode(m)) != m:
            fails += 1
            print(f"FAIL units {want!r} do not survive Unicode: {to_unicode(m)!r}")
    print(f"{len(TESTS) - fails}/{len(TESTS)} tests pass")
    return fails


def roundtrip(out: Path) -> None:
    corpus: dict[str, str] = {}
    for inv in sorted((DEVA / "inventory").glob("*.json")):
        for g in json.loads(inv.read_text())["glyphs"]:
            w = g.get("witness")
            if w and any("ऀ" <= c <= "ॿ" for c in w):
                corpus.setdefault(w, inv.stem)
    units = Counter()
    bad = []
    changed = Counter()
    for w in corpus:
        m = to_model(w)
        units.update(c for c in m if c in NAMES)
        back = to_unicode(m)
        if to_model(back) != m:
            bad.append((w, show(m), back))
        if back != unicodedata.normalize("NFC", w):
            changed[_why(w, back)] += 1
    L = ["# Round trip: Unicode → proposal units → Unicode", "",
         "Generated by `proposals/tools/proto.py --roundtrip`; do not edit by hand.", "",
         f"Corpus: the {len(corpus):,} distinct shaping witnesses in [`../inventory/`](../inventory/),",
         "i.e. a shortest string for every glyph that the four fonts can produce.", "",
         "No ZWJ or ZWNJ remains in the units (goal 6): "
         f"**{sum(1 for w in corpus if ZWJ in to_model(w) or ZWNJ in to_model(w))}** strings contain one.", "",
         "## New units used", "", "| Unit | Occurrences |", "|---|--:|"]
    L += [f"| {NAMES[k]} | {units[k]:,} |" for k in NAMES]
    L += ["", "## Stability", "",
          f"- Units → Unicode → units gives the same units for **{len(corpus) - len(bad):,} of {len(corpus):,}** strings."]
    if bad:
        L += ["- Failures:", ""] + [f"  - `{w}` → {m} → `{b}`" for w, m, b in bad[:20]]
    L += [f"- Unicode → units → Unicode returns a different string for **{sum(changed.values()):,}** strings,",
          "  each a spelling that the proposal treats as the same text:", ""]
    L += [f"  - {k}: {v:,}" for k, v in changed.most_common()]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    if bad:
        sys.exit(1)


def _why(w: str, back: str) -> str:
    if RA + ZWJ + VIR in w:
        return "र‍् (ra + ZWJ + virāma, the older spelling) written as र्‍: both are eyelash ra"
    if RRA + VIR in w:
        return "ऱ् (U+0931 + virāma) written as र्‍ (ra + virāma + ZWJ): both are eyelash ra"
    if ZWNJ in w and ZWNJ not in back:
        return "ZWNJ that requested nothing (not between virāma and a consonant) dropped"
    if ZWJ in w and ZWJ not in back:
        return "ZWJ that requested nothing (not after a virāma) dropped"
    if ZWNJ in back and ZWNJ not in w:
        return "ZWNJ added after a visible virāma before a consonant"
    return "other"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("text", nargs="*")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--roundtrip", type=Path, metavar="OUT.md")
    a = ap.parse_args(argv)
    if a.test:
        sys.exit(1 if run_tests() else 0)
    if a.roundtrip:
        roundtrip(a.roundtrip)
        return
    for t in a.text:
        m = to_model(t)
        print(f"{t}\t{show(m)}\t{to_unicode(m)}")


if __name__ == "__main__":
    main()
