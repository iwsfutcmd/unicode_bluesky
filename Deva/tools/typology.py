#!/usr/bin/env python3
"""Classify every glyph of Noto Sans Devanagari by what it *is*.

This deliberately ignores how Unicode encodes Devanagari. Each glyph is
described by its graphemic content: which consonants, in which form (full,
half, subjoined, superscript), which vowel and which modifier marks it
depicts, and, for variants, why the variant exists (length, stacking
position, regional style, …).

The analysis starts from Noto's systematic glyph names (`k_ss_ra-deva`,
`iMatra_reph_anusvara-deva.10`, `jha-deva.NEP`). It is then checked against
the shaping witness from ../inventory: the consonants a name claims must be
the consonants of the string that actually produces the glyph. Where the
two disagree, the name is wrong and an override below takes precedence.

Outputs (in ../typology/<font>/):
    glyphs.tsv     one row per glyph: type, subtype, composition, value, …
    glyphs.json    the same, plus parsed components
    README.md      the inventory organised by type, with specimen sheets
    sheets/*.svg   one specimen sheet per type

Usage (from Deva/):
    python3 tools/typology.py --font FONT --inventory INVENTORY.json --out typology/NAME
"""

from __future__ import annotations

import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DEVA = HERE.parent
sys.path.insert(0, str(DEVA.parent / "tools"))
import ucd  # noqa: E402

FONT = DEVA / "noto/fonts/NotoSansDevanagari-Regular.ttf"  # defaults; see main()
INVENTORY = DEVA / "inventory/NotoSansDevanagari-Regular.json"
OUT = DEVA / "typology/NotoSansDevanagari"

# ---------------------------------------------------------------------------
# Lexicon: glyph-name tokens → graphemic units, with ISO 15919 values.
# These describe letters and signs as written objects, not as code points.
# ---------------------------------------------------------------------------

# Full consonant letters (with inherent vowel), keyed by Noto name stem.
CONSONANTS: dict[str, tuple[str, str]] = {
    # stem: (ISO 15919 consonant value, group)
    "ka": ("k", "velar"), "kha": ("kh", "velar"), "ga": ("g", "velar"),
    "gha": ("gh", "velar"), "nga": ("ṅ", "velar"),
    "ca": ("c", "palatal"), "cha": ("ch", "palatal"), "ja": ("j", "palatal"),
    "jha": ("jh", "palatal"), "nya": ("ñ", "palatal"),
    "tta": ("ṭ", "retroflex"), "ttha": ("ṭh", "retroflex"), "dda": ("ḍ", "retroflex"),
    "ddha": ("ḍh", "retroflex"), "nna": ("ṇ", "retroflex"),
    "ta": ("t", "dental"), "tha": ("th", "dental"), "da": ("d", "dental"),
    "dha": ("dh", "dental"), "na": ("n", "dental"),
    "pa": ("p", "labial"), "pha": ("ph", "labial"), "ba": ("b", "labial"),
    "bha": ("bh", "labial"), "ma": ("m", "labial"),
    "ya": ("y", "sonorant"), "ra": ("r", "sonorant"), "la": ("l", "sonorant"),
    "va": ("v", "sonorant"), "lla": ("ḷ", "sonorant"),
    "sha": ("ś", "sibilant"), "ssa": ("ṣ", "sibilant"), "sa": ("s", "sibilant"),
    "ha": ("h", "sibilant"),
    # letters drawn as a base letter + nukta dot
    "qa": ("q", "nukta"), "khha": ("ḵh", "nukta"), "ghha": ("ġ", "nukta"),
    "za": ("z", "nukta"), "dddha": ("ṛ", "nukta"), "rha": ("ṛh", "nukta"),
    "nnna": ("ṉ", "nukta"), "fa": ("f", "nukta"), "yya": ("ẏ", "nukta"),
    "rra": ("ṟ", "nukta"), "llla": ("ḻ", "nukta"),
    # additional letters (Sindhi implosives, Kashmiri, Marwari, …)
    "gga": ("g̤", "implosive"), "jja": ("j̤", "implosive"), "ddda": ("ḍ̤", "implosive"),
    "bba": ("b̤", "implosive"), "zha": ("ž", "other"), "yheavya": ("ẏ̄", "other"),
    "marwaridda": ("ḍ̈", "other"), "glottalstop": ("ʔ", "other"),
}
# Noto spells a few full forms irregularly; map them to the canonical stem.
FULL_ALIASES = {"yaheavy": "yheavya"}
# Half (stemless) forms: stem minus final 'a'.
HALF = {k[:-1]: k for k in CONSONANTS if k.endswith("a")}
HALF.update({"yheavy": "yheavya", "ll": "lla"})

# A letter whose base form is drawn with the nukta dot, keyed by base stem.
NUKTA_LETTER = {"ka": "qa", "kha": "khha", "ga": "ghha", "ja": "za", "dda": "dddha",
                "ddha": "rha", "na": "nnna", "pha": "fa", "ya": "yya", "ra": "rra",
                "lla": "llla"}

# Vowel letters (independent vowels).
VOWELS = {
    "a": "a", "aa": "ā", "i": "i", "ii": "ī", "u": "u", "uu": "ū",
    "rVocalic": "r̥", "rrVocalic": "r̥̄", "lVocalic": "l̥", "llVocalic": "l̥̄",
    "e": "e", "ai": "ai", "o": "o", "au": "au",
    "aCandra": "ê", "eCandra": "ê", "oCandra": "ô",
    "aShort": "ă", "eShort": "ĕ", "oShort": "ŏ",
    "ue": "ü", "uue": "ǖ", "oe": "ö", "ooe": "ȫ", "ay": "ay", "aw": "aw",
}
# Vowel signs: vowel value and where the sign sits relative to the consonant.
VOWEL_SIGNS = {
    "aaMatra": ("ā", "right"), "iMatra": ("i", "left"), "iiMatra": ("ī", "right"),
    "uMatra": ("u", "below"), "uuMatra": ("ū", "below"),
    "rVocalicMatra": ("r̥", "below"), "rrVocalicMatra": ("r̥̄", "below"),
    "lVocalicMatra": ("l̥", "below"), "llVocalicMatra": ("l̥̄", "below"),
    "eMatra": ("e", "above"), "aiMatra": ("ai", "above"),
    "oMatra": ("o", "right"), "auMatra": ("au", "right"),
    "eCandraMatra": ("ê", "above"), "oCandraMatra": ("ô", "right"),
    "eShortMatra": ("ĕ", "above"), "oShortMatra": ("ŏ", "right"),
    "ueMatra": ("ü", "below"), "uueMatra": ("ǖ", "below"),
    "oeMatra": ("ö", "above"), "ooeMatra": ("ȫ", "right"),
    "ayMatra": ("ay", "above"), "awMatra": ("aw", "right"),
    "prishthaMatraE": ("e", "left (pṛṣṭhamātrā)"), "eLongCandra": ("ē̂", "above"),
}
# Marks with a phonological or orthographic function.
MARKS = {
    "anusvara": ("ṁ", "nasalisation (anusvāra)"),
    "candraBindu": ("m̐", "nasalisation (candrabindu)"),
    "visarga": ("ḥ", "visarga"),
    "halant": ("·", "vowel killer (virāma)"),
    "nukta": ("\u0326", "nukta dot"),
    "reph": ("r", "superscript ra (reph)"),
    "eyelashReph": ("r", "eyelash ra"),
    "rakar": ("r", "subscript ra (rakār)"),
}

MARK_SHORT = {"anusvara": "anusvāra", "candraBindu": "candrabindu", "visarga": "visarga",
              "halant": "virāma", "nukta": "nukta", "reph": "reph", "eyelashReph": "eyelash ra",
              "rakar": "rakār"}

# Glyphs whose names misdescribe their content (found by the witness check).
OVERRIDES: dict[str, list[tuple[str, str]]] = {
    # ॸ्ॸ: Marwari DDA doubled, not Marwari DDA + DDA
    "marwaridd_dda-deva": [("cons", "marwaridda:half"), ("cons", "marwaridda:full")],
}

TECHNICAL = {".notdef", "NULL", "CR", "space", "nbspace", "zerowidthspace",
             "zerowidthnonjoiner", "zerowidthjoiner", "dottedCircle", "NullMark"}

# Types, in presentation order: (id, title, description)
TYPES = [
    ("consonant", "Consonant letters",
     "A single consonant. *Full* forms carry the inherent vowel and the vertical stem; "
     "*half* forms are stemless and join to a following consonant."),
    ("conjunct", "Conjuncts",
     "Two or more consonants fused into one glyph, without intervening vowels."),
    ("consonant+vowel", "Consonant–vowel-sign ligatures",
     "A consonant (or conjunct) fused with its vowel sign, where the sign changes shape "
     "or attaches unusually (ru, rū, hu, hr̥, …)."),
    ("ra-form", "Positional forms of ra",
     "Ra written not as a letter but as a stroke above (reph), below (rakār) or as an "
     "eyelash, in clusters."),
    ("vowel", "Vowel letters", "Vowels written as letters in their own right (syllable-initial)."),
    ("vowel-sign", "Vowel signs", "Vowels written as a sign attached to a consonant."),
    ("mark-cluster", "Fused mark clusters",
     "Two or more marks that occur together over or under a consonant, drawn as one "
     "glyph so they don't collide (i-sign + reph + anusvāra, rakār + u-sign, …)."),
    ("modifier", "Syllable modifiers",
     "Signs that modify the whole syllable: nasalisation, visarga, the virāma "
     "(vowel killer), nukta."),
    ("vedic", "Vedic and annotation marks",
     "Accent marks for Vedic recitation, Vedic variants of anusvāra/visarga, and "
     "small letters and digits written above the line as annotations."),
    ("numeral", "Numerals and number signs", "Digits, fractions and other numeric signs."),
    ("punctuation", "Punctuation and symbols",
     "Daṇḍa, abbreviation, oṃ, avagraha and other script-specific signs, plus general "
     "punctuation."),
    ("other-script", "Other scripts",
     "Letters and marks of other scripts (Latin, Cyrillic, …) that the font also covers."),
    ("unclassified", "Unclassified",
     "Glyphs that no code point, substitution rule or glyph name links to anything else."),
    ("technical", "Technical glyphs",
     "Glyphs with no written meaning: notdef, spaces, joiners, dotted circle, and an "
     "empty mark used internally by the font's rules."),
]
TYPE_IDS = [t[0] for t in TYPES]


@dataclass
class Glyph:
    gid: int
    name: str
    type: str = ""
    subtype: str = ""
    form: str = ""  # full / half / mark / spacing / n.a.
    value: str = ""  # ISO 15919 reading of the graphemic content
    composition: str = ""  # human-readable parts
    variant: str = ""  # why this is a variant, if it is one
    variant_of: str = ""
    parts: list = field(default_factory=list)
    witness: str = ""
    kind: str = ""  # reach kind from the inventory
    advance: int = 0
    check: str = ""  # result of the witness cross-check


# ---------------------------------------------------------------------------
# Name parsing
# ---------------------------------------------------------------------------

SUFFIX = re.compile(r"^(?P<base>.*?)(?:-(?P<script>deva|vedic|cinf))?(?:\.(?P<var>\w+))?$")
VARIANT_REASON = [
    (re.compile(r"^\d\d$"), "length: matches the width of the following consonant(s)"),
    (re.compile(r"^alt0?\d$"), "position: shifted to clear marks it stacks with"),
    (re.compile(r"^ii(candra|reph|rephc)?$"), "position: shifted to clear marks it stacks with"),
    (re.compile(r"^short$"), "shape: contextual alternate"),
    (re.compile(r"^alt$"), "shape: contextual alternate"),
    (re.compile(r"^(NEP|MAR|SAN|sat)$"), "regional style"),
    (re.compile(r"^UI$"), "UI: compact form for tight line spacing"),
]
REGION = {"NEP": "Nepali", "MAR": "Marathi", "SAN": "Sanskrit", "sat": "Santali"}


LEGACY_TOKENS = {"rephanusvara": "reph_anusvara", "rephCandrabindu": "reph_candraBindu",
                 "rephcandrabindu": "reph_candraBindu", "candrabindu": "candraBindu",
                 "nuka": "nukta"}


def normalize_name(name: str) -> tuple[str, str]:
    """Bring irregular glyph names (common in Noto Serif) to the regular scheme.

    Returns (normalized name, note). The note records what was irregular.
    """
    notes = []
    n = name
    if "-" not in n and re.search(r"[a-z]deva(\.\w+)?$", n) and "_" in n:
        n = re.sub(r"deva(?=$|\.)", "-deva", n)  # one_radeva → one_ra-deva
        notes.append("legacy duplicate name")
    if n == "two_karshana":
        n = "two_karshana-deva"
    m = SUFFIX.match(n)
    base = m.group("base")
    toks = [LEGACY_TOKENS.get(t, t) for t in base.split("_")]
    nb = "_".join(toks)
    if nb != base:
        n = n.replace(base, nb, 1)
        notes.append("irregular spelling")
    return n, "; ".join(notes)


def parse_name(name: str):
    """Return (tokens, variant_label, variant_of) for a Noto Devanagari glyph name."""
    m = SUFFIX.match(name)
    base, var = m.group("base"), m.group("var") or ""
    tokens = base.split("_")
    extra = []
    if "UI" in tokens:
        tokens.remove("UI")
        extra.append("UI")
    if "Narrow" in tokens:
        tokens.remove("Narrow")
        extra.append("Narrow")
    if tokens[-1] == "heavy":  # y_heavy, y_ra_heavy, y_r_heavy
        tokens = ["yheavy" if t == "y" else t for t in tokens[:-1]]
    tokens = [FULL_ALIASES.get(t, t) for t in tokens]
    labels = []
    for v in [var] + extra:
        if not v:
            continue
        if re.fullmatch(r"\d\d", v) and not base.startswith(("iMatra", "iiMatra")):
            labels.append(f"numbered alternate #{int(v)}")
            continue
        for rx, why in VARIANT_REASON:
            if rx.match(v):
                num = re.search(r"\d+$", v)
                tag = f" #{int(num.group())}" if num else f" ({v})" if v.startswith("ii") else ""
                labels.append(why + (f" ({REGION[v]})" if v in REGION else "")
                              + (tag if why.startswith(("length", "position")) else ""))
                break
        else:
            labels.append("narrow: fits under a narrow consonant" if v == "Narrow" else v)
    variant_of = ""
    if var or extra:
        variant_of = re.sub(r"\.\w+$", "", name).replace("_UI", "").replace("_Narrow", "")
    return tokens, "; ".join(labels), variant_of


def classify_tokens(tokens: list[str]):
    """Turn name tokens into typed parts: (role, value) tuples."""
    parts = []
    for i, t in enumerate(tokens):
        if i > 0 and t in ("ra", "r") and parts and parts[-1][0] == "cons":
            parts.append(("cons", f"ra:sub-{'full' if t == 'ra' else 'half'}"))
        elif t in CONSONANTS:
            parts.append(("cons", f"{t}:full"))
        elif t in HALF:
            parts.append(("cons", f"{HALF[t]}:half"))
        elif t == "nukta" and parts and parts[0][0] == "cons" and len(tokens) > 1 and i > 0:
            # nukta in a consonant name applies to the first consonant
            stem, form = parts[0][1].split(":")
            parts[0] = ("cons", f"{NUKTA_LETTER.get(stem, stem + '+nukta')}:{form}")
        elif t in VOWEL_SIGNS:
            parts.append(("vsign", t))
        elif t in MARKS:
            parts.append(("mark", t))
        elif t in VOWELS:
            parts.append(("vowel", t))
        else:
            parts.append(("other", t))
    return parts


def cons_value(part: str) -> tuple[str, str]:
    stem, form = part.split(":")
    if stem.endswith("+nukta"):
        # No ISO 15919 value: comma below on the first letter (g̦h, ț), a mark
        # ISO 15919 doesn't otherwise use, so it can't be misread as retroflex.
        base = CONSONANTS[stem[:-6]][0]
        v = base[0] + "\u0326" + base[1:]
    else:
        v = CONSONANTS[stem][0]
    return v, form


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


def classify(g: Glyph, inv: dict) -> None:
    name, note = normalize_name(g.name)
    tokens, variant, variant_of = parse_name(name)
    if "legacy duplicate" in note:
        variant, variant_of = "; ".join(filter(None, ["unused duplicate (legacy name)", variant])), name
    g.variant, g.variant_of = variant, variant_of
    parts = OVERRIDES.get(name) or classify_tokens(tokens)
    g.parts = parts
    roles = [r for r, _ in parts]
    script = SUFFIX.match(name).group("script")
    cps = inv["codepoints"]

    if name in TECHNICAL:
        g.variant = g.variant_of = ""
        g.type, g.form = "technical", "n/a"
        g.subtype = {"NullMark": "internal placeholder", "dottedCircle": "placeholder base",
                     ".notdef": "missing glyph"}.get(name, "space or format control")
        g.composition = name
        return

    if name == "eshortvowelsignrephanusvarade":  # unused duplicate of eShortMatra_reph_anusvara
        parts = g.parts = [("vsign", "eShortMatra"), ("mark", "reph"), ("mark", "anusvara")]
        roles = ["vsign", "mark", "mark"]
        g.variant, g.variant_of = "unused duplicate", "eShortMatra_reph_anusvara-deva"

    # --- Non-Devanagari (Latin/common) glyphs: no script suffix, not Vedic ---
    if script is None and not name.startswith(("visarga_", "asteriskabovecomb")) and \
            name != "eshortvowelsignrephanusvarade":
        g.form = "spacing"
        if re.fullmatch(r"zero|one|two|three|four|five|six|seven|eight|nine", name):
            g.type, g.subtype, g.value = "numeral", "European digit", str(
                "zero one two three four five six seven eight nine".split().index(name))
        elif name == "rupeeIndian":
            g.type, g.subtype = "punctuation", "currency"
        elif name in ("multiply", "divide", "minus", "plus", "equal", "less", "greater",
                      "percent", "numbersign", "asciicircum", "asciitilde", "bar"):
            g.type, g.subtype = "punctuation", "common symbol"
        else:
            g.type, g.subtype = "punctuation", "common punctuation"
        g.composition = ucd.name(int(cps[0][2:], 16)).lower() if cps else name
        return

    # --- Numerals ---
    digit = re.fullmatch(r"(zero|one|two|three|four|five|six|seven|eight|nine)", tokens[0])
    if script == "cinf":
        g.type, g.form = ("numeral", "spacing")
        g.subtype = "North Indic fraction" if tokens[0].startswith("fraction") else "North Indic number sign"
        g.composition = re.sub(r"(?<!^)([A-Z])", r" \1", tokens[0]).lower()
        return
    if digit and len(tokens) == 1 and script == "deva":
        g.type, g.subtype, g.form = "numeral", "Devanagari digit", "spacing"
        g.value = str("zero one two three four five six seven eight nine".split().index(tokens[0]))
        g.composition = f"digit {g.value}"
        return

    # --- Vedic and annotation marks ---
    vedic_deva = {"udatta", "anudatta", "grave", "acute", "invertedCandrabindu"}
    comb = re.fullmatch(r"(\w+)comb", tokens[0])
    if script == "vedic" or tokens[0] in vedic_deva or name.startswith("visarga_svarita") or comb \
            or name.startswith("asteriskabovecomb") or (digit and len(tokens) > 1) or \
            tokens == ["vi", "ra"] or tokens[0] in ("candrabinduhalant", "doublecandrabinduhalant",
                                                     "candrabindutwo", "candrabinduthree",
                                                     "candrabinduavagraha"):
        g.type, g.form = "vedic", "mark"
        t0 = tokens[0]
        if comb or name.startswith("asteriskabovecomb"):
            g.subtype = "superscript annotation sign"
            g.composition = f"small {comb.group(1) if comb else 'asterisk'} above"
        elif len(tokens) > 1:
            g.subtype = "ligated annotation signs"
            g.composition = " + ".join(f"small {t}" for t in tokens) + " above"
        elif re.search(r"anusvara|Anusvara|visarga|Visarga|ardhavisarga|Ardhavisarga|tiryak|"
                       r"jihvamuliya|upadhmaniya|candrabindu|Candrabindu", t0):
            g.subtype = "Vedic sign (nasal/visarga variant)"
            g.composition = re.sub(r"(?<!^)([A-Z])", r" \1", t0).lower()
        elif t0 in ("karshana", "shara", "prenkha", "nihshvasa"):
            g.subtype = "Vedic sign (recitation)"
            g.composition = t0
        else:
            g.subtype = f"Vedic accent ({_vpos(inv['bbox'])})"
            g.composition = re.sub(r"(?<!^)([A-Z])", r" \1", t0).lower()
        return

    # --- Independent vowels ---
    if roles == ["vowel"]:
        g.type, g.form, g.subtype = "vowel", "spacing", "vowel letter"
        g.value = VOWELS[parts[0][1]]
        g.composition = f"vowel {g.value}"
        if parts[0][1] in ("aCandra", "eCandra", "oCandra", "aShort", "eShort", "oShort"):
            g.subtype = "vowel letter (additional)"
        elif parts[0][1] in ("ue", "uue", "oe", "ooe", "ay", "aw"):
            g.subtype = "vowel letter (Kashmiri, Bihari)"
        return

    # --- Things containing consonants ---
    cons = [p for r, p in parts if r == "cons"]
    if cons:
        vals = [cons_value(c) for c in cons]
        final_form = vals[-1][1]
        half = final_form.endswith("half")
        g.form = "half" if half else "full"
        reading = "".join(v for v, _ in vals)
        vsigns = [p for r, p in parts if r == "vsign"]
        marks = [p for r, p in parts if r == "mark"]
        if vsigns:
            g.type = "consonant+vowel"
            g.subtype = f"with {VOWEL_SIGNS[vsigns[0]][1]} vowel sign"
            g.value = reading + VOWEL_SIGNS[vsigns[0]][0]
            g.composition = " + ".join(_describe(c) for c in cons) + " + " + \
                f"{VOWEL_SIGNS[vsigns[0]][0]}-sign"
            if any(c.startswith(tuple(NUKTA_LETTER.values())) or "+nukta" in c for c in cons):
                g.subtype += ", nukta"
            return
        if len(cons) == 1:
            g.type = "consonant"
            stem = cons[0].split(":")[0]
            group = "nukta" if stem.endswith("+nukta") else CONSONANTS[stem][1]
            g.subtype = {"nukta": "nukta letter", "implosive": "additional letter",
                         "other": "additional letter"}.get(group, "basic letter")
            g.subtype += f", {'half' if half else 'full'} form"
            g.value = reading + ("" if half else "a")
            g.composition = _describe(cons[0])
            return
        g.type = "conjunct"
        has_rakar = any(c.startswith("ra:sub") for c in cons)
        n = len(cons)
        g.subtype = (f"{n} consonants" + (", with rakār" if has_rakar else "")
                     + f", {'half' if half else 'full'} form")
        g.value = reading + ("" if half else "a")
        g.composition = " + ".join(_describe(c) for c in cons)
        return

    # --- Ra forms ---
    if roles == ["mark"] and parts[0][1] in ("reph", "rakar", "eyelashReph"):
        g.type, g.form = "ra-form", "mark"
        g.subtype = MARKS[parts[0][1]][1]
        g.value = "r"
        g.composition = MARKS[parts[0][1]][1]
        return

    # --- Vowel signs and mark clusters ---
    if roles == ["vsign"]:
        v, pos = VOWEL_SIGNS[parts[0][1]]
        g.type, g.form, g.subtype = "vowel-sign", "mark", f"{pos}"
        g.value, g.composition = v, f"{v}-sign"
        return
    if all(r in ("vsign", "mark") for r in roles) and len(parts) > 1:
        names = [p for _, p in parts]
        g.type, g.form = "mark-cluster", "mark"
        below = {"rakar", "nukta", "halant"} | {k for k, (_, pos) in VOWEL_SIGNS.items() if pos == "below"}
        if all(n in below for n in names):
            g.subtype = "below the consonant"
        elif any(n in VOWEL_SIGNS for n in names):
            pos = next(VOWEL_SIGNS[n][1] for n in names if n in VOWEL_SIGNS)
            g.subtype = f"{pos} vowel sign + marks above"
        else:
            g.subtype = "above the consonant"
        g.composition = " + ".join(
            f"{VOWEL_SIGNS[n][0]}-sign" if n in VOWEL_SIGNS else MARK_SHORT[n] for n in names)
        return

    if roles == ["mark"]:
        g.type, g.form = "modifier", "mark"
        m = parts[0][1]
        g.subtype = {"anusvara": "nasalisation", "candraBindu": "nasalisation",
                     "visarga": "visarga", "halant": "virāma", "nukta": "nukta"}[m]
        g.value, g.composition = MARKS[m][0], MARKS[m][1]
        return

    # --- Remaining Devanagari signs ---
    t0 = tokens[0]
    g.type, g.form = "punctuation", "spacing"
    signs = {
        "danda": "daṇḍa (sentence end)", "dbldanda": "double daṇḍa (verse end)",
        "abbreviation": "abbreviation sign", "om": "oṃ", "avagraha": "avagraha (elided a)",
        "highspacingdot": "high spacing dot", "spacingcandrabindu": "spacing candrabindu",
        "pushpika": "puṣpikā (end of section)", "gapfiller": "gap filler", "caret": "caret",
        "headstroke": "head stroke", "siddham": "siddham sign", "jainom": "Jain oṃ",
    }
    if t0 in signs:
        g.subtype = "Devanagari sign" if t0 not in ("danda", "dbldanda") else "Devanagari punctuation"
        g.composition = signs[t0]
    elif t0.startswith(("headMark", "sign")):
        g.subtype = "Devanagari Extended-A sign (head marks, bhale)"
        g.composition = re.sub(r"(?<!^)([A-Z])", r" \1", t0).lower()
    else:
        g.subtype, g.composition = "unclassified", t0


def _vpos(bbox) -> str:
    """Vertical position of a mark from its ink (font units; x-height ≈ 540)."""
    if not bbox:
        return "no ink"
    ymin, ymax = bbox[1], bbox[3]
    if ymin >= 450:
        return "above"
    if ymax <= 50:
        return "below"
    return "beside"


def _describe(c: str) -> str:
    stem, form = c.split(":")
    if stem == "ra" and form.startswith("sub"):
        return "rakār"
    v = cons_value(c)[0]
    return f"{v}{'a' if form == 'full' else '·'}"  # · marks a half (stemless) form


# ---------------------------------------------------------------------------
# Witness cross-check
# ---------------------------------------------------------------------------


def check(g: Glyph, witness: str) -> str:
    """Do the consonants claimed by the name appear, in order, in the witness?"""
    cons = [p for r, p in g.parts if r == "cons"]
    if g.type not in ("consonant", "conjunct", "consonant+vowel") or not cons or not witness:
        return ""
    import unicodedata2 as ud

    letters = []
    for ch in witness:
        n = ud.name(ch, "")
        if ucd.indic_syllabic_category(ord(ch)) == "Consonant":
            letters.append(ud.normalize("NFD", ch))
        elif n == "DEVANAGARI SIGN NUKTA" and letters:
            letters[-1] += ch
    want = []
    for c in cons:
        stem = c.split(":")[0]
        if stem.startswith("ra:") or (stem == "ra"):
            want.append("र")
            continue
        base_stem = stem[:-6] if stem.endswith("+nukta") else stem
        glyph = f"{base_stem}-deva"
        want.append(STEM_CHAR.get(base_stem, "?") + ("़" if stem.endswith("+nukta") else ""))
    want = [ud.normalize("NFD", w) for w in want]
    # the glyph's consonants must be a contiguous run in the witness
    for i in range(len(letters) - len(want) + 1):
        if letters[i:i + len(want)] == want:
            return "ok"
    return f"MISMATCH: name says {'+'.join(want)}, witness has {'+'.join(letters)}"


STEM_CHAR: dict[str, str] = {}


# ---------------------------------------------------------------------------
# Specimen sheets
# ---------------------------------------------------------------------------


def sheet_svg(glyphs: list[Glyph], gset, upem: int, cols: int = 10) -> str:
    cell_w, cell_h, label_h = 1300, 1500, 420
    rows = (len(glyphs) + cols - 1) // cols
    W, H = cols * cell_w, rows * (cell_h + label_h)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           f'width="{W // 13}" height="{H // 13}" font-family="sans-serif">',
           '<rect width="100%" height="100%" fill="#fff"/>']
    for i, g in enumerate(glyphs):
        cx, cy = (i % cols) * cell_w, (i // cols) * (cell_h + label_h)
        bp = BoundsPen(gset)
        gset[g.name].draw(bp)
        out.append(f'<rect x="{cx + 20}" y="{cy + 20}" width="{cell_w - 40}" '
                   f'height="{cell_h + label_h - 40}" fill="none" stroke="#ddd" stroke-width="8"/>')
        if bp.bounds:
            xmin, ymin, xmax, ymax = bp.bounds
            # Fixed baseline and scale so sizes compare across cells; only
            # glyphs too wide for the cell are scaled down (and centred).
            k = min(1.0, (cell_w - 160) / (xmax - xmin))
            ox = cx + cell_w / 2 - k * (xmin + xmax) / 2
            baseline = cy + 1050
            pen = SVGPathPen(gset)
            gset[g.name].draw(TransformPen(pen, (k, 0, 0, -k, ox, baseline)))
            out.append(f'<line x1="{cx + 60}" x2="{cx + cell_w - 60}" y1="{baseline}" '
                       f'y2="{baseline}" stroke="#cde" stroke-width="6"/>')
            out.append(f'<path d="{pen.getCommands()}" fill="#000"/>')
        lab1 = html.escape(g.name)
        lab2 = html.escape(g.value or g.composition)
        fs = 95 if len(lab1) < 22 else int(95 * 22 / len(lab1))
        fs2 = 120 if len(lab2) < 17 else int(120 * 17 / len(lab2))
        out.append(f'<text x="{cx + cell_w / 2}" y="{cy + cell_h + 90}" font-size="{fs}" '
                   f'text-anchor="middle" fill="#333">{lab1}</text>')
        out.append(f'<text x="{cx + cell_w / 2}" y="{cy + cell_h + 230}" font-size="{fs2}" '
                   f'text-anchor="middle" fill="#06c">{lab2}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv=None) -> None:
    import argparse

    global OUT
    ap = argparse.ArgumentParser(description="Classify a Noto Devanagari font's glyphs.")
    ap.add_argument("--font", type=Path, default=FONT)
    ap.add_argument("--inventory", type=Path, default=INVENTORY,
                    help="JSON from tools/glyph_inventory.py for the same font")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    OUT = args.out
    STEM_CHAR.clear()
    tt = TTFont(args.font)
    inv = {g["name"]: g for g in json.loads(args.inventory.read_text())["glyphs"]}
    cmap = tt.getBestCmap()
    for cp, gname in cmap.items():
        m = SUFFIX.match(gname)
        if m.group("script") == "deva" and not m.group("var"):
            STEM_CHAR.setdefault(FULL_ALIASES.get(m.group("base"), m.group("base")), chr(cp))
    # nukta letters are composed in the witness: give them base + nukta
    for base, letter in NUKTA_LETTER.items():
        if base in STEM_CHAR:
            STEM_CHAR[letter] = STEM_CHAR[base] + "़"

    glyphs = []
    for gid, name in enumerate(tt.getGlyphOrder()):
        g = Glyph(gid, name)
        classify(g, inv[name])
        g.witness = inv[name]["witness"] or ""
        g.kind = inv[name]["codepoints"] and "encoded" or (
            "shaped" if g.witness else "unreachable")
        g.advance = inv[name]["advance"]
        g.check = check(g, g.witness)
        glyphs.append(g)

    # an irregularly spelled glyph whose regular spelling also exists is a duplicate
    real = {g.name for g in glyphs}
    for g in glyphs:
        norm, note = normalize_name(g.name)
        if note == "irregular spelling" and norm in real and not g.variant:
            g.variant, g.variant_of = "unused duplicate (irregular spelling)", norm

    # suffixed glyphs whose base glyph doesn't exist (k_ta-deva.SAN with no
    # k_ta-deva; iMatra_reph-deva.01–.15 with no iMatra_reph-deva): the first
    # of them stands for the unit, the others are its variants
    heads: dict[str, str] = {}
    for g in glyphs:
        base = g.variant_of
        if base and base not in real:
            if base not in heads:
                heads[base] = g.name
                g.variant = g.variant_of = ""
            else:
                g.variant_of = heads[base]
    if heads:
        print(f"suffixed glyphs standing in for a missing base: {', '.join(heads.values())}",
              file=sys.stderr)

    unclassified = [g.name for g in glyphs if not g.type or g.subtype == "unclassified"]
    mismatches = [(g.name, g.check) for g in glyphs if g.check.startswith("MISMATCH")]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sheets").mkdir(exist_ok=True)
    cols = ["gid", "name", "type", "subtype", "form", "value", "composition", "variant",
            "variant_of", "kind", "witness", "advance"]
    with open(OUT / "glyphs.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for g in sorted(glyphs, key=lambda g: (TYPE_IDS.index(g.type), g.subtype, g.gid)):
            w.writerow([getattr(g, c) for c in cols])
    (OUT / "glyphs.json").write_text(
        json.dumps([asdict(g) for g in glyphs], ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")

    gset = tt.getGlyphSet()
    by_type: dict[str, list[Glyph]] = defaultdict(list)
    for g in glyphs:
        by_type[g.type].append(g)
    for t in TYPE_IDS:
        if not by_type[t]:
            continue
        gs = sorted(by_type[t], key=lambda g: (g.subtype, g.gid))
        (OUT / "sheets" / f"{t}.svg").write_text(sheet_svg(gs, gset, tt["head"].unitsPerEm),
                                                 encoding="utf-8")

    family = tt["name"].getDebugName(1)
    (OUT / "README.md").write_text(readme(glyphs, by_type, family), encoding="utf-8")

    print(Counter(g.type for g in glyphs), file=sys.stderr)
    if unclassified:
        print("UNCLASSIFIED:", unclassified, file=sys.stderr)
    for m in mismatches:
        print(*m, file=sys.stderr)


def readme(glyphs: list[Glyph], by_type, family: str) -> str:
    n = len(glyphs)
    variants = sum(1 for g in glyphs if g.variant)
    L = [
        f"# Glyph typology: {family}",
        "",
        "Generated by [`tools/typology.py`](../../tools/typology.py); do not edit by hand.",
        "See [`../NOTES.md`](../NOTES.md) for observations.",
        "",
        "Every glyph in the font, sorted by **what it depicts**, not by how Unicode",
        "encodes it. Each glyph is analysed into graphemic parts: consonants in a given",
        "form, a vowel, modifier marks. Glyphs that differ only in shape are tagged as",
        "*variants*, with the reason they exist.",
        "",
        "- **value**: ISO 15919 reading of the glyph's content. Half forms have no",
        "  vowel (`k`, `kṣ`); full forms end in the inherent `a`.",
        "- **composition**: the parts. `kṣ·` means a half (stemless) form, `rakār` is",
        "  the subscript ra stroke.",
        "- **kind**: `encoded` (has its own code point), `shaped` (only produced by",
        "  shaping), `unreachable` (no input produces it in this font).",
        "",
        "Full data: [`glyphs.tsv`](glyphs.tsv), [`glyphs.json`](glyphs.json).",
        "",
        "## Overview",
        "",
        f"{n} glyphs, {variants} of them variants of another glyph.",
        "",
        "| Type | Glyphs | Encoded | Shaped only | Unreachable | Variants |",
        "|------|-------:|--------:|------------:|------------:|---------:|",
    ]
    for tid, title, _ in TYPES:
        gs = by_type[tid]
        if not gs:
            continue
        k = Counter(g.kind for g in gs)
        L.append(f"| [{title}](#{_anchor(title)}) | {len(gs)} | {k['encoded']} | {k['shaped']} | "
                 f"{k['unreachable']} | {sum(1 for g in gs if g.variant)} |")

    vc = Counter(g.variant.split(":")[0].split(" #")[0] for g in glyphs if g.variant)
    L += ["", "### Why variants exist", "", "| Reason | Glyphs |", "|--------|------:|"]
    for reason, c in vc.most_common():
        L.append(f"| {reason} | {c} |")

    for tid, title, desc in TYPES:
        gs = by_type[tid]
        if not gs:
            continue
        L += ["", f"## {title}", "", desc, "", f"![{title}](sheets/{tid}.svg)", ""]
        subs = Counter(g.subtype for g in gs)
        L += ["| Subtype | Glyphs |", "|---------|------:|"]
        for s, c in sorted(subs.items()):
            L.append(f"| {s} | {c} |")
        L += ["", "<details><summary>All glyphs</summary>", "",
              "| Glyph | Value | Composition | Variant | Kind | Example |",
              "|-------|-------|-------------|---------|------|---------|"]
        for g in sorted(gs, key=lambda g: (g.subtype, g.gid)):
            L.append(f"| `{g.name}` | {g.value} | {g.composition} | {g.variant} | {g.kind} | "
                     f"{g.witness if g.type != 'technical' else ''} |")
        L += ["", "</details>"]
    return "\n".join(L) + "\n"


def _anchor(title: str) -> str:
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


if __name__ == "__main__":
    main()
