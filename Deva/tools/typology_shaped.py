#!/usr/bin/env python3
"""Classify a Devanagari font's glyphs from shaping evidence, not glyph names.

`typology.py` reads a glyph's meaning off Noto's naming scheme. Other fonts
name their glyphs in other ways (Shobhika `ardhaKaSsa.dv`, Siddhanta `kSa1`),
so this classifier works from the glyph inventory instead:

* An **encoded** glyph means what its code point means. The reading of each
  Devanagari code point is taken from the Noto Sans typology, so values are
  the same across fonts; other code points fall back to Unicode properties.
* A glyph made by a **ligature** substitution means its inputs combined. The
  feature says how: `half` makes half forms, `rphf` reph, `blwf`/`vatu`/
  `rkrf` rakār, `haln` a consonant with a visible virāma, `nukt` a nukta
  letter. A full consonant followed by a virāma and more consonants is a half
  form whatever the feature.
* A glyph made by a **single** substitution is a variant of its input. Why it
  exists is read from the feature (locl → regional style, ss01 → stylistic
  set) and from geometry (a vowel sign that changes width → length; a mark
  that only moves → position; otherwise shape).
* **Multiple** substitutions (decompositions) say nothing about the output's
  content and are ignored.
* Glyphs that none of this reaches (only a private-use code point, or
  nothing at all) are matched by name to a classified glyph, stripping
  variant suffixes such as `1`, `.alt`, `_alt`, `01`; failing that they are
  "unclassified".

Output has the same columns as `typology.py`, so the explorer can show any
font. Run on Noto Sans with `--validate` to compare against the name-based
typology.

    python3 tools/typology_shaped.py --font F --inventory I.json --out typology/NAME
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata as _ud
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

import unicodedata2 as ud
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DEVA = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DEVA.parent / "tools"))
import typology as T  # noqa: E402
from glyph_inventory import is_pua  # noqa: E402

REF = [DEVA / "typology/NotoSansDevanagari/glyphs.json",
       DEVA / "typology/NotoSerifDevanagari/glyphs.json"]
REF_INV = [DEVA / "inventory/NotoSansDevanagari-Regular.json",
           DEVA / "inventory/NotoSerifDevanagari-Regular.json"]

ZWJ, ZWNJ, VIRAMA, NUKTA, RA, RRA = 0x200D, 0x200C, 0x094D, 0x093C, 0x0930, 0x0931
MARK_LABEL = {"ṁ": "anusvāra", "m̐": "candrabindu", "ḥ": "visarga"}


# ---------------------------------------------------------------------------
# Parts: the atoms a glyph's content is made of
# ---------------------------------------------------------------------------
# A part is a dict: role, value (ISO 15919), label (for the composition).
# Roles: cons (full consonant), half, dead (consonant + visible virāma),
# rakar, reph, eyelash, virama, nukta, vowel, vsign, mark (anusvāra etc.),
# vedic, digit, punct, tech, zwj, zwnj, other (non-Devanagari letter/mark).


def reference_table() -> dict[int, dict]:
    """Code point → (type, subtype, value, composition) from the Noto typologies."""
    table: dict[int, dict] = {}
    for typ_path, inv_path in zip(REF, REF_INV):
        glyphs = {g["name"]: g for g in json.loads(typ_path.read_text())}
        for g in json.loads(inv_path.read_text())["glyphs"]:
            t = glyphs.get(g["name"])
            if not t or t["variant"]:
                continue
            for cp in g["codepoints"]:
                table.setdefault(int(cp[2:], 16), t)
    return table


REF_TABLE: dict[int, dict] = {}


def part_for_cp(cp: int) -> dict:
    ch = chr(cp)
    if cp == ZWJ:
        return {"role": "zwj", "value": "", "label": "ZWJ"}
    if cp == ZWNJ:
        return {"role": "zwnj", "value": "", "label": "ZWNJ"}
    if cp == VIRAMA:
        return {"role": "virama", "value": "·", "label": "virāma"}
    if cp == NUKTA:
        return {"role": "nukta", "value": "̦", "label": "nukta"}
    t = REF_TABLE.get(cp)
    if t:
        role = {"consonant": "cons", "vowel": "vowel", "vowel-sign": "vsign", "vedic": "vedic",
                "numeral": "digit", "punctuation": "punct", "technical": "tech"}.get(t["type"])
        if t["type"] == "modifier":
            role = "mark"
        if role:
            return {"role": role, "value": t["value"], "label": t["composition"], "cp": cp,
                    "subtype": t["subtype"]}
    cat = ud.category(ch)
    name = ud.name(ch, f"U+{cp:04X}")
    if 0x1CD0 <= cp <= 0x1CFF or 0xA8E0 <= cp <= 0xA8FF:
        return {"role": "vedic", "value": "", "label": name.title(), "cp": cp}
    if cat[0] == "N":
        return {"role": "digit", "value": "", "label": name.title(), "cp": cp}
    if cat[0] in "PS":
        return {"role": "punct", "value": "", "label": name.title(), "cp": cp}
    if cat[0] in "ZC":
        return {"role": "tech", "value": "", "label": name.title(), "cp": cp}
    return {"role": "other", "value": ch, "label": name.title(), "cp": cp}


def stem(v: str) -> str:
    return v[:-1] if v.endswith("a") else v


def combine(feature_set: set[str], parts: list[dict]) -> list[dict]:
    """Interpret a ligature's input parts under the features that formed it."""
    ps = [dict(p) for p in parts]
    # nukta letters: consonant + nukta → one consonant
    out = []
    for p in ps:
        if p["role"] == "nukta" and out and out[-1]["role"] in ("cons", "half"):
            prev = out[-1]
            comp = _ud.normalize("NFC", chr(prev.get("cp", 0)) + "़") if prev.get("cp") else ""
            letter = REF_TABLE.get(ord(comp)) if len(comp) == 1 else None
            if letter is None:  # composition-excluded letters: look up by decomposition
                letter = next((t for c, t in REF_TABLE.items() if 0x958 <= c <= 0x95F and
                               _ud.normalize("NFD", chr(c)) == chr(prev.get("cp", 0)) + "़"), None)
            v = letter["value"] if letter else prev["value"][:1] + "̦" + prev["value"][1:]
            out[-1] = {**prev, "value": v, "label": v, "nukta": True, "cp": None}
            continue
        out.append(p)
    ps = out
    roles = [p["role"] for p in ps]
    # reph and eyelash ra
    if roles[:2] == ["cons", "virama"] and ps[0].get("cp") in (RA, RRA) and (
            "rphf" in feature_set or len(ps) == 2 and ps[0].get("cp") == RRA):
        if len(ps) == 2 or roles[2] == "zwj":
            kind = "eyelash" if (ps[0].get("cp") == RRA or roles[2:3] == ["zwj"]) else "reph"
            return [{"role": kind, "value": "r", "label": "eyelash ra" if kind == "eyelash" else "reph"}]
    if roles == ["cons", "virama", "zwj"] and ps[0].get("cp") in (RA, RRA):
        return [{"role": "eyelash", "value": "r", "label": "eyelash ra"}]
    # rakār: (ra, virama) alone under blwf/vatu, or virama + ra after a consonant
    if roles == ["cons", "virama"] and ps[0].get("cp") == RA and feature_set & {"blwf", "vatu", "pstf"}:
        return [{"role": "rakar", "value": "r", "label": "rakār"}]
    res: list[dict] = []
    i = 0
    while i < len(ps):
        p = ps[i]
        nxt = ps[i + 1] if i + 1 < len(ps) else None
        nxt2 = ps[i + 2] if i + 2 < len(ps) else None
        if p["role"] == "virama" and nxt and nxt["role"] == "cons" and nxt.get("cp") == RA \
                and res and res[-1]["role"] in ("cons", "half") and (nxt2 is None or nxt2["role"] not in ("virama",)):
            res.append({"role": "rakar", "value": "r", "label": "rakār"})
            i += 2
            continue
        if p["role"] == "cons" and nxt and nxt["role"] == "virama":
            rest = [q for q in ps[i + 2:] if q["role"] not in ("zwj",)]
            if rest and rest[0]["role"] in ("cons", "half", "dead", "rakar") and not (
                    rest[0]["role"] == "cons" and rest[0].get("cp") == RA and "rkrf" not in feature_set
                    and len(rest) == 1 and feature_set & {"blwf", "vatu"}):
                res.append({**p, "role": "half"})
                i += 2
                continue
            if not rest:
                if "haln" in feature_set:
                    res.append({**p, "role": "dead"})
                else:
                    res.append({**p, "role": "half"})
                i += 2
                continue
        if p["role"] == "virama" and i == len(ps) - 1 and res and res[-1]["role"] == "rakar":
            res[-1] = {**res[-1], "half": True}  # (C + rakār) + virāma → half form of the cluster
            i += 1
            continue
        res.append(p)
        i += 1
    # half C + rakār (Shobhika: ardhaKa + Vattu) is the half form of C + rakār:
    # write it like (C + rakār) + virāma, as Noto builds it
    if len(res) >= 2 and res[-1]["role"] == "rakar" and res[-2]["role"] == "half":
        res[-2] = {**res[-2], "role": "cons"}
        res[-1] = {**res[-1], "half": True}
    # a leading virāma joins this glyph to the consonant before it: Siddhanta's
    # stacked forms (akkha = ् + k· + kha, drawn small under a preceding ṅ)
    if len(res) > 1 and res[0]["role"] == "virama":
        res = [{"role": "stack", "value": "", "label": "(stacked)"}] + res[1:]
    return res


def value_of(parts: list[dict]) -> str:
    cons = ""
    tail = ""
    for i, p in enumerate(parts):
        r = p["role"]
        later = any(q["role"] in ("cons", "half", "dead") for q in parts[i + 1:])
        if r in ("half", "dead", "cons"):
            v = stem(p["value"]) if r != "cons" else p["value"]
            # ISO 15919: g + h is "g:h", not "gh" (which is the aspirate)
            if cons and cons[-1] in "kgcjṭḍtdpb" and v.startswith("h"):
                cons += ":"
            cons += v
        elif r == "rakar":
            cons = stem(cons) + "r" + ("" if p.get("half") or later else "a")
        elif r == "reph":
            cons = "r" + cons
        elif r == "vsign" and cons.endswith("a"):
            cons = cons[:-1] + p["value"]
        elif r == "mark":
            tail += p["value"]
        elif r == "vowel":
            cons += p["value"]
    return cons + tail if cons else ""


def label_of(p: dict) -> str:
    r = p["role"]
    if r == "half":
        return stem(p["value"]) + "·"
    if r == "dead":
        return stem(p["value"]) + " + virāma"
    if r in ("cons", "vowel"):
        return p["value"] if r == "cons" else f"vowel {p['value']}"
    if r == "vsign":
        return f"{p['value']}-sign"
    if r == "mark":
        return MARK_LABEL.get(p["value"], p["label"])
    return p["label"]


def classify_parts(parts: list[dict]) -> tuple[str, str, str]:
    """(type, subtype, form) from a part list."""
    if parts and parts[0]["role"] == "stack":
        t, sub, _ = classify_parts(parts[1:])
        return t, sub + ", stacked under the preceding consonant", "stacked"
    roles = [p["role"] for p in parts]
    rs = set(roles)
    ncons = sum(r in ("cons", "half", "dead") for r in roles) + roles.count("rakar")
    if not parts or rs <= {"tech", "zwj", "zwnj"}:
        return "technical", "space or format control", "n/a"
    if "other" in rs:
        return "other-script", "letter or mark of another script", "spacing"
    if rs <= {"digit"}:
        return "numeral", parts[0].get("subtype") or "digit", "spacing"
    if rs <= {"punct"}:
        return "punctuation", parts[0].get("subtype") or "punctuation or symbol", "spacing"
    if rs & {"cons", "half", "dead"}:
        form = {"cons": "full", "half": "half", "dead": "dead"}[
            next(r for r in reversed(roles) if r in ("cons", "half", "dead", "rakar") and r != "rakar")
            if any(r in ("cons", "half", "dead") for r in roles) else "cons"]
        if roles[-1] == "rakar":
            form = "half" if parts[-1].get("half") else "full"
        if "vsign" in rs:
            return "consonant+vowel", "consonant + vowel sign", "full"
        nuk = any(p.get("nukta") for p in parts)
        if ncons == 1:
            sub = ("nukta letter" if nuk else "basic letter") + {
                "full": ", full form", "half": ", half form", "dead": ", with visible virāma"}[form]
            return "consonant", sub, form
        sub = f"{ncons} consonants" + (", with rakār" if "rakar" in rs else "") + \
            {"full": ", full form", "half": ", half form", "dead": ", with visible virāma"}[form]
        if "reph" in rs:
            sub += ", with reph"
        return "conjunct", sub, form
    if rs <= {"reph", "rakar", "eyelash"} and len(parts) == 1:
        return "ra-form", {"reph": "superscript ra (reph)", "rakar": "subscript ra (rakār)",
                           "eyelash": "eyelash ra"}[roles[0]], "mark"
    if "vowel" in rs:
        return "vowel", "vowel letter" if len(parts) == 1 else "vowel letter + sign", "spacing"
    if "vedic" in rs:
        return "vedic", "Vedic sign" if len(parts) == 1 else "Vedic sign cluster", "mark"
    if rs == {"vsign"} and len(parts) == 1:
        return "vowel-sign", parts[0].get("subtype") or "vowel sign", "mark"
    if len(parts) == 1 and roles[0] in ("mark", "virama", "nukta"):
        return "modifier", {"virama": "virāma", "nukta": "nukta"}.get(
            roles[0], parts[0].get("subtype") or "sign"), "mark"
    return "mark-cluster", "fused marks", "mark"


# ---------------------------------------------------------------------------
# Glyph content from the inventory
# ---------------------------------------------------------------------------

SUFFIXES = re.compile(r"(?:[._-]?(?:alt|ALT|Alt)\d*|\.\d+|_?\d+|\.[A-Za-z][A-Za-z0-9]*)$")


def name_base(name: str, names: set[str]) -> str | None:
    n = name
    while True:
        m = SUFFIXES.search(n)
        if not m or m.start() == 0:
            return None
        n = n[:m.start()]
        if n in names:
            return n
        # Shobhika keeps the script suffix after the variant: matraI01.dv
        for suf in (".dv",):
            if name.endswith(suf) and n + suf in names:
                return n + suf


def build(tt: TTFont, inv: list[dict]):
    by_name = {g["name"]: g for g in inv}
    names = set(by_name)
    content: dict[str, list[dict] | None] = {}
    how: dict[str, tuple] = {}  # name → ("encoded"|"ligature"|"single"|"name", detail)

    def get(name: str, stack: frozenset = frozenset()) -> list[dict] | None:
        if name in content:
            return content[name]
        if name in stack:
            return None
        g = by_name[name]
        stack = stack | {name}
        real = [int(c[2:], 16) for c in g["codepoints"] if not is_pua(c)]
        if real:
            content[name] = [part_for_cp(real[0])]
            how[name] = ("encoded", chr(real[0]))
            return content[name]
        best = None
        for src in g["gsub_sources"] or []:
            if src["type"] == 4:
                ps = [get(i, stack) for i in src["inputs"]]
                if any(p is None for p in ps):
                    continue
                flat = [q for p in ps for q in p]
                cand = combine(set(src["features"]), flat)
                key = (0, len(flat))
                if best is None or key < best[0]:
                    best = (key, cand, ("ligature", src))
            elif src["type"] == 1 and len(src["inputs"]) == 1:
                p = get(src["inputs"][0], stack)
                if p is None:
                    continue
                key = (1, 0)
                if best is None or key < best[0]:
                    best = (key, p, ("single", src))
        if best:
            content[name] = best[1]
            how[name] = best[2]
            return content[name]
        return None

    for g in inv:
        get(g["name"])
    # unreached glyphs: match by name to a classified glyph
    for g in inv:
        if content.get(g["name"]) is None:
            base = name_base(g["name"], names)
            if base and content.get(base) is not None:
                content[g["name"]] = content[base]
                how[g["name"]] = ("name", base)
    return content, how


def outline_signatures(tt: TTFont) -> dict[str, str]:
    """Glyph name → a hash of its outline, after flattening components."""
    import hashlib

    from fontTools.pens.recordingPen import DecomposingRecordingPen
    gs = tt.getGlyphSet()
    out = {}
    for name in tt.getGlyphOrder():
        pen = DecomposingRecordingPen(gs)
        gs[name].draw(pen)
        if pen.value:
            out[name] = hashlib.sha1(repr(pen.value).encode()).hexdigest()
    return out


def absorbed_marks(font_path: Path, glyphs: list[T.Glyph], inv: dict[str, dict], content, how) -> int:
    """Find single-substitution glyphs that swallowed a neighbouring mark.

    Some fonts fuse a mark into a vowel sign by a contextual *single*
    substitution, and blank the mark itself (Noto: iMatra.01 → iMatra_anusvara.01,
    anusvara → NullMark). The rule then shows no trace of the mark. Shaping
    does: if dropping the mark from the witness makes the glyph disappear, and
    the full output holds an empty glyph, the glyph has absorbed the mark.
    """
    import uharfbuzz as hb
    blob = hb.Blob.from_file_path(str(font_path))
    font = hb.Font(hb.Face(blob))
    order = TTFont(font_path).getGlyphOrder()

    def shape(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {})
        return [order[i.codepoint] for i in buf.glyph_infos]

    empty = {n for n, g in inv.items() if not g.get("bbox") and not g["advance"]}
    n_fixed = 0
    for g in glyphs:
        if how.get(g.name, ("",))[0] != "single" or not g.witness or g.type not in ("vowel-sign", "mark-cluster", "ra-form", "vedic", "modifier"):
            continue
        out = shape(g.witness)
        if g.name not in out or not (set(out) & empty):
            continue
        extra = []
        w = g.witness
        # a reph: ra + virama at the start
        if w[:2] == "\u0930\u094d" and "reph" not in [p[0] for p in g.parts] and g.name not in shape(w[2:]):
            extra.append({"role": "reph", "value": "r", "label": "reph"})
        for i, ch in enumerate(w):
            p = part_for_cp(ord(ch))
            if p["role"] in ("mark", "vedic") and g.name not in shape(w[:i] + w[i + 1:]):
                extra.append(p)
        if extra:
            ps = list(content[g.name]) + extra
            g.type, g.subtype, g.form = classify_parts(ps)
            g.composition = " + ".join(label_of(p) for p in ps)
            g.parts = [(p["role"], p["value"], p.get("cp")) for p in ps]
            g.value = value_of(ps)
            n_fixed += 1
    return n_fixed


def variant_reason(g: dict, base: dict, src: dict, typ: str) -> str:
    feats = set(src["features"]) if src else set()
    if feats & {"locl"} or (g.get("witness_config") or "").startswith("lang="):
        lang = (g.get("witness_config") or "").removeprefix("lang=")
        return f"regional style ({T.REGION.get(lang, lang)})" if lang else "regional style"
    if any(f.startswith("ss") or f in ("salt", "cv01") for f in feats):
        return "stylistic set"
    b1, b0 = g.get("bbox"), base.get("bbox")
    if typ in ("vowel-sign", "mark-cluster") and b1 and b0:
        w1, w0 = b1[2] - b1[0], b0[2] - b0[0]
        if abs(w1 - w0) > 40:
            return "length: fits the width of the consonant(s) it spans"
    if typ in ("vowel-sign", "mark-cluster", "vedic", "modifier", "ra-form") and b1 and b0:
        if (abs((b1[3] - b1[1]) - (b0[3] - b0[1])) < 20 and abs((b1[2] - b1[0]) - (b0[2] - b0[0])) < 20
                and (abs(b1[1] - b0[1]) > 20 or abs(b1[0] - b0[0]) > 20)):
            return "position: shifted to fit its context"
    return "shape: contextual alternate"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--font", type=Path, required=True)
    ap.add_argument("--inventory", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json-only", type=Path, metavar="PATH",
                    help="write only the glyph list as JSON (for fonts whose typology comes from names)")
    ap.add_argument("--validate", type=Path, metavar="TYPOLOGY_JSON",
                    help="compare with a name-based typology of the same font")
    args = ap.parse_args(argv)

    REF_TABLE.update(reference_table())
    tt = TTFont(args.font)
    inv = json.loads(args.inventory.read_text())["glyphs"]
    content, how = build(tt, inv)
    by_name = {g["name"]: g for g in inv}

    glyphs: list[T.Glyph] = []
    for gi in inv:
        g = T.Glyph(gi["gid"], gi["name"])
        g.witness = gi["witness"] or ""
        g.advance = gi["advance"]
        real = [c for c in gi["codepoints"] if not is_pua(c)]
        g.kind = "encoded" if real else ("shaped" if g.witness else "pua" if gi["codepoints"] else "unreachable")
        ps = content.get(gi["name"])
        h = how.get(gi["name"], ("", None))
        if gi["name"] in (".notdef", ".null", "NULL", "nonmarkingreturn", "space") or (
                ps is None and not gi.get("bbox") and not gi["codepoints"]):
            g.type, g.subtype, g.form, g.composition = "technical", "empty or control glyph", "n/a", gi["name"]
        elif ps is None:
            g.type, g.subtype, g.form = "unclassified", "no code point, rule or name links it", "?"
        else:
            g.type, g.subtype, g.form = classify_parts(ps)
            g.value = value_of(ps)
            g.composition = " + ".join(label_of(p) for p in ps)
            g.parts = [(p["role"], p["value"], p.get("cp")) for p in ps]
        if h[0] == "single":
            base = h[1]["inputs"][0]
            g.variant = variant_reason(gi, by_name[base], h[1], g.type)
            g.variant_of = base
        elif h[0] == "name":
            g.variant_of = h[1]
            g.variant = "alternate: no rule produces it" + (
                " (private-use code point only)" if gi["codepoints"] else "")
        glyphs.append(g)

    # a glyph that only a language system produces, from the very text that
    # produces another glyph by default (ल्र: la + rakār, but half la + ra under
    # MAR), is that language's style of the same unit, whatever its parts say
    default_of: dict[str, str] = {}
    for g in glyphs:
        cfgs = by_name[g.name].get("witness_configs") or []
        if g.witness and not g.variant and "default" in cfgs:
            default_of.setdefault(g.witness, g.name)
    n_lang = 0
    for g in glyphs:
        cfgs = by_name[g.name].get("witness_configs") or []
        base = default_of.get(g.witness)
        if (not g.variant and base and base != g.name and cfgs
                and all(c.startswith("lang=") for c in cfgs)):
            langs = ", ".join(c[5:] for c in cfgs)
            g.variant, g.variant_of = f"regional style ({langs})", base
            n_lang += 1
    print(f"language-only glyphs made regional variants: {n_lang}", file=sys.stderr)

    # two non-variant glyphs for the same unit: the later one is an alternate
    def unit(g):
        return (g.type, g.form, g.value, tuple(
            (p[0], p[1] if p[0] in ("cons", "half", "dead", "rakar", "reph", "eyelash") or p[2] is None else p[2])
            for p in g.parts))
    first_of: dict = {}
    for g in sorted(glyphs, key=lambda g: (g.kind != "encoded", g.kind != "shaped", g.gid)):
        if g.variant or g.type in ("unclassified", "technical") or not g.parts:
            continue
        k = unit(g)
        if k in first_of:
            g.variant, g.variant_of = "alternate: another glyph for the same unit", first_of[k]
        else:
            first_of[k] = g.name

    # unclassified glyphs whose outline is identical to a classified glyph's
    sig = outline_signatures(tt)
    first: dict = {}
    for g in glyphs:
        if g.type not in ("unclassified", "technical") and sig.get(g.name):
            first.setdefault(sig[g.name], g)
    n_dup = 0
    for g in glyphs:
        twin = first.get(sig.get(g.name)) if g.type == "unclassified" else None
        if twin and twin.name != g.name:
            for f in ("type", "subtype", "form", "value", "composition", "parts"):
                setattr(g, f, getattr(twin, f))
            g.variant, g.variant_of = "duplicate: same outline", twin.name
            n_dup += 1
    print(f"outline duplicates matched: {n_dup}", file=sys.stderr)

    n_abs = absorbed_marks(args.font, glyphs, by_name, content, how)
    print(f"absorbed marks found in {n_abs} glyphs", file=sys.stderr)

    # the variant_of chain should end in a non-variant glyph
    var = {g.name: g for g in glyphs}
    for g in glyphs:
        seen = set()
        while g.variant_of in var and var[g.variant_of].variant_of and g.variant_of not in seen:
            seen.add(g.variant_of)
            g.variant_of = var[g.variant_of].variant_of

    c = Counter(g.type for g in glyphs)
    print(dict(c), file=sys.stderr)
    print("how:", dict(Counter(how.get(g.name, ("none",))[0] for g in glyphs)), file=sys.stderr)

    if args.validate:
        ref = {g["name"]: g for g in json.loads(args.validate.read_text())}
        agree_t = agree_v = agree_var = n = 0
        diffs = Counter()
        examples = defaultdict(list)
        for g in glyphs:
            r = ref.get(g.name)
            if not r or r["type"] == "technical":
                continue
            n += 1
            agree_t += g.type == r["type"]
            agree_v += (g.value == r["value"]) or g.type not in ("consonant", "conjunct", "consonant+vowel", "vowel")
            agree_var += bool(g.variant) == bool(r["variant"])
            if g.type != r["type"]:
                diffs[(r["type"], g.type)] += 1
                examples[(r["type"], g.type)].append(g.name)
            elif g.value != r["value"] and g.type in ("consonant", "conjunct", "consonant+vowel", "vowel"):
                diffs[("value", r["type"])] += 1
                examples[("value", r["type"])].append(f"{g.name}: {g.value} vs {r['value']}")
        print(f"validated on {n} glyphs: type {agree_t / n:.1%}, value {agree_v / n:.1%}, "
              f"variant flag {agree_var / n:.1%}", file=sys.stderr)
        live = [g for g in glyphs if g.kind != "unreachable" and g.name in ref and ref[g.name]["type"] != "technical"]
        lt = sum(g.type == ref[g.name]["type"] for g in live)
        print(f"  reachable glyphs only ({len(live)}): type {lt / len(live):.1%}", file=sys.stderr)
        for k, v in diffs.most_common(20):
            print(f"  {k}: {v}  e.g. {examples[k][:5]}", file=sys.stderr)

    if args.out:
        write(args.out, glyphs, tt)
    if args.json_only:
        args.json_only.write_text(json.dumps([asdict(g) for g in glyphs], ensure_ascii=False, indent=1) + "\n",
                                  encoding="utf-8")


def write(out: Path, glyphs: list[T.Glyph], tt: TTFont) -> None:
    import csv
    types = T.TYPE_IDS
    out.mkdir(parents=True, exist_ok=True)
    (out / "sheets").mkdir(exist_ok=True)
    cols = ["gid", "name", "type", "subtype", "form", "value", "composition", "variant",
            "variant_of", "kind", "witness", "advance"]
    key = lambda g: (types.index(g.type) if g.type in types else 99, g.subtype, g.gid)  # noqa: E731
    with open(out / "glyphs.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for g in sorted(glyphs, key=key):
            w.writerow([getattr(g, c) for c in cols])
    (out / "glyphs.json").write_text(
        json.dumps([asdict(g) for g in glyphs], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gset = tt.getGlyphSet()
    by_type: dict[str, list[T.Glyph]] = defaultdict(list)
    for g in glyphs:
        by_type[g.type].append(g)
    for t in types:
        if by_type[t]:
            gs = sorted(by_type[t], key=lambda g: (g.subtype, g.gid))
            (out / "sheets" / f"{t}.svg").write_text(T.sheet_svg(gs, gset, tt["head"].unitsPerEm),
                                                     encoding="utf-8")
    family = tt["name"].getDebugName(1)
    text = T.readme(glyphs, by_type, family)
    text = text.replace("Generated by [`tools/typology.py`](../../tools/typology.py)",
                        "Generated by [`tools/typology_shaped.py`](../../tools/typology_shaped.py) "
                        "(classified from shaping evidence, not glyph names)")
    (out / "README.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
