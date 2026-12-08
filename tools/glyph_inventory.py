#!/usr/bin/env python3
"""Dump the glyph inventory of a font, with how each glyph is reached.

For every glyph in the font this records:

* static facts: glyph ID, name, advance width, bounding box, GDEF class,
  mark-filtering-set membership, glyf components, and any code points that
  map to it in ``cmap``;
* GSUB provenance: which features (and lookups) can output the glyph, and
  from which input glyph sequences (ligature components, single/multiple/
  alternate substitution sources). Lookups reached only through contextual
  lookups are attributed to the features of the contextual lookup;
* a *GSUB derivation*: the shortest sequence of encoded characters obtained
  by recursively expanding the glyph's GSUB inputs down to cmap'd glyphs.
  This is in **glyph order** — the order after the shaper has reordered
  the syllable — so it is not necessarily the Unicode (logical) order and
  may not be a valid input string (rakar derives as र् , not ्र );
* a *shaping witness*: the shortest string in a generated test set that,
  when shaped by HarfBuzz, actually produces the glyph — with the language
  system and optional features needed, if any. Glyphs with no witness are
  either unreachable by shaping (components, unused alternates) or need
  context the test set doesn't generate.

The test set is generated from Indic_Syllabic_Category, so it works for any
Indic script, not just Devanagari: every encoded character on its own;
consonant clusters of 1–3 consonants (with nukta, ZWJ, ZWNJ, final virama);
clusters with each dependent vowel and bindu/visarga; reph forms; and each
base with one or two other marks.

Usage:
    python tools/glyph_inventory.py FONT --script Deva --out-dir DIR
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ucd  # noqa: E402

ZWJ, ZWNJ = "‍", "‌"
GDEF_CLASSES = {1: "base", 2: "ligature", 3: "mark", 4: "component"}
# GSUB features that are off by default and must be requested explicitly.
OPTIONAL_FEATURE_PREFIXES = ("ss", "cv")
OPTIONAL_FEATURES = {"salt", "hist", "dlig", "aalt", "swsh", "titl"}


# --------------------------------------------------------------------------
# GSUB graph
# --------------------------------------------------------------------------


@dataclass
class Edge:
    lookup: int
    lookup_type: int
    inputs: tuple[str, ...]
    output: str


def _unwrap(lookup) -> list:
    """Return a lookup's subtables, unwrapping Extension (type 7) subtables."""
    out = []
    for st in lookup.SubTable:
        if getattr(st, "LookupType", None) == 7 or hasattr(st, "ExtSubTable"):
            st = st.ExtSubTable
        out.append(st)
    return out


def _nested_lookup_indices(obj, seen=None) -> set[int]:
    """Find every LookupListIndex referenced by a contextual subtable."""
    seen = set() if seen is None else seen
    found: set[int] = set()
    if id(obj) in seen:
        return found
    seen.add(id(obj))
    if hasattr(obj, "LookupListIndex") and isinstance(obj.LookupListIndex, int):
        found.add(obj.LookupListIndex)
    if isinstance(obj, (list, tuple)):
        for x in obj:
            found |= _nested_lookup_indices(x, seen)
    elif hasattr(obj, "__dict__"):
        for k, v in vars(obj).items():
            if k in ("Coverage", "ClassDef", "BacktrackCoverage", "LookAheadCoverage", "InputCoverage"):
                continue
            if isinstance(v, (list, tuple)) or hasattr(v, "__dict__"):
                found |= _nested_lookup_indices(v, seen)
    return found


def analyse_gsub(tt: TTFont, script_tags: set[str]):
    """Return (edges, lookup→features map, feature→lookups map)."""
    if "GSUB" not in tt:
        return [], {}, {}
    gsub = tt["GSUB"].table
    lookups = gsub.LookupList.Lookup

    # Features reachable from the requested scripts (all language systems).
    feature_indices: set[int] = set()
    for sr in gsub.ScriptList.ScriptRecord:
        if sr.ScriptTag not in script_tags:
            continue
        langsys = [sr.Script.DefaultLangSys] if sr.Script.DefaultLangSys else []
        langsys += [l.LangSys for l in sr.Script.LangSysRecord]
        for ls in langsys:
            feature_indices.update(ls.FeatureIndex)
            if ls.ReqFeatureIndex != 0xFFFF:
                feature_indices.add(ls.ReqFeatureIndex)

    feat_lookups: dict[str, set[int]] = defaultdict(set)
    for fi in feature_indices:
        fr = gsub.FeatureList.FeatureRecord[fi]
        feat_lookups[fr.FeatureTag].update(fr.Feature.LookupListIndex)

    nested: dict[int, set[int]] = {}
    for i, lk in enumerate(lookups):
        if lk.LookupType in (5, 6) or any(
            getattr(st, "LookupType", 0) in (5, 6) for st in _unwrap(lk)
        ):
            nested[i] = _nested_lookup_indices(_unwrap(lk))

    lookup_feats: dict[int, set[str]] = defaultdict(set)

    def visit(li: int, tag: str, stack: frozenset):
        if li in stack:
            return
        lookup_feats[li].add(tag)
        for child in nested.get(li, ()):
            visit(child, tag, stack | {li})

    for tag, lis in feat_lookups.items():
        for li in lis:
            visit(li, tag, frozenset())

    edges: list[Edge] = []
    for i, lk in enumerate(lookups):
        for st in _unwrap(lk):
            t = getattr(st, "LookupType", lk.LookupType)
            if t == 1:
                for a, b in st.mapping.items():
                    edges.append(Edge(i, t, (a,), b))
            elif t == 2:
                for a, bs in st.mapping.items():
                    for b in bs:
                        edges.append(Edge(i, t, (a,), b))
            elif t == 3:
                for a, bs in st.alternates.items():
                    for b in bs:
                        edges.append(Edge(i, t, (a,), b))
            elif t == 4:
                for first, ligs in st.ligatures.items():
                    for lig in ligs:
                        edges.append(Edge(i, t, (first, *lig.Component), lig.LigGlyph))
            elif t == 8:
                for a, b in zip(st.Coverage.glyphs, st.Substitute):
                    edges.append(Edge(i, t, (a,), b))
    return edges, lookup_feats, feat_lookups


def static_derivations(edges: list[Edge], encoded: dict[str, str]) -> dict[str, str]:
    """Shortest Unicode string each glyph can be derived from via GSUB inputs."""
    deriv = dict(encoded)
    changed = True
    while changed:
        changed = False
        for e in edges:
            if e.output in encoded:
                continue
            if all(g in deriv for g in e.inputs):
                cand = "".join(deriv[g] for g in e.inputs)
                cur = deriv.get(e.output)
                if cur is None or (len(cand), cand) < (len(cur), cur):
                    deriv[e.output] = cand
                    changed = True
    return deriv


# --------------------------------------------------------------------------
# Test-set generation (Indic, driven by Indic_Syllabic_Category)
# --------------------------------------------------------------------------


def indic_classes(chars: list[int]) -> dict[str, list[str]]:
    """Group a script's characters by their role in an Indic syllable."""
    import unicodedata2 as ud

    by_cat: dict[str, list[str]] = defaultdict(list)
    for cp in chars:
        by_cat[ucd.indic_syllabic_category(cp)].append(chr(cp))
    consonants = by_cat["Consonant"]
    plain = [c for c in consonants if not ud.decomposition(c)]
    matras = by_cat["Vowel_Dependent"]
    finals = by_cat["Bindu"] + by_cat["Visarga"]
    other_marks = [
        chr(cp) for cp in chars
        if ud.category(chr(cp)) in ("Mn", "Mc") and chr(cp) not in matras + finals
        and ucd.indic_syllabic_category(cp) not in ("Virama", "Nukta", "Invisible_Stacker")
    ]
    return {
        "consonants": consonants,
        "plain": plain,  # consonants without a canonical decomposition
        "viramas": by_cat["Virama"] + by_cat["Invisible_Stacker"],
        "nuktas": by_cat["Nukta"],
        "matras": matras,
        # matras that sit left of or above the base interact with reph/bindu
        "matras_left_top": [
            m for m in matras
            if any(p in ucd.indic_positional_category(ord(m)) for p in ("Left", "Top"))
        ],
        "finals": finals,
        "vowels": by_cat["Vowel_Independent"],
        "other_marks": other_marks,
        "ra": [c for c in plain if ud.name(c).endswith("LETTER RA")],
    }


def indic_test_set(chars: list[int]) -> list[str]:
    import unicodedata2 as ud

    k = indic_classes(chars)
    consonants, plain, nuktas = k["consonants"], k["plain"], k["nuktas"]
    matras, finals, vowels = k["matras"], k["finals"], k["vowels"]
    marks = [chr(cp) for cp in chars if ud.category(chr(cp)) in ("Mn", "Mc")]
    viramas = k["viramas"]
    ra = k["ra"][0] if k["ra"] else None

    out: list[str] = [chr(cp) for cp in chars]
    if not viramas:
        return out
    h = viramas[0]

    singles = consonants + [c + n for c in plain for n in nuktas]
    out += singles
    clusters2 = [a + h + b for a in singles for b in singles]
    out += clusters2
    for a, b in itertools.product(plain, repeat=2):
        out += [a + h + ZWJ + b, a + h + ZWNJ + b, a + ZWJ + h + b]
    out += [a + h for a in singles] + [a + h + ZWJ for a in plain] + [a + h + ZWNJ for a in plain]
    out += [a + h + b + h for a, b in itertools.product(plain, repeat=2)]
    out += [a + h + b + h + c for a, b, c in itertools.product(plain, repeat=3)]

    # 4-consonant clusters ending in a half form (e.g. क्ष्र्क)
    out += [a + h + b + h + c + h + plain[0] for a, b, c in itertools.product(plain, repeat=3)]
    out += [a + h + b + h + plain[0] for a in singles for b in plain]

    syllable_bases = singles + [a + h + b for a, b in itertools.product(plain, repeat=2)]
    if ra:  # nukta consonant + rakar
        syllable_bases += [a + h + ra for a in singles if len(a) > 1]
        syllable_bases += [a + h + ra + n for a in plain for n in nuktas]
    out += [x + m for x in syllable_bases for m in matras]
    out += [x + f for x in singles for f in finals]
    out += [x + m + f for x in singles for m in matras for f in finals]
    out += [x + m + f for x in syllable_bases for m in k["matras_left_top"] for f in finals]
    # matra followed by other marks (Vedic accents etc.), with and without a final
    out += [x + m + o for x in syllable_bases[: len(singles)] for m in matras for o in k["other_marks"]]
    out += [x + m + f + o for x in consonants[:3] for m in k["matras_left_top"]
            for f in finals for o in k["other_marks"]]
    if ra:
        reph = ra + h
        out += [reph + x for x in singles]
        out += [reph + x + m for x in singles for m in matras]
        out += [reph + x + f for x in singles for f in finals]
        out += [reph + x + m + f for x in singles for m in matras for f in finals]
        out += [reph + x + m + f + o for x in consonants[:3] for m in k["matras_left_top"]
                for f in [""] + finals for o in k["other_marks"]]
        out += [a + h + ra + m + o for a in plain for m in matras for o in k["other_marks"]]
        out += [reph + a + h + b for a, b in itertools.product(plain, repeat=2)]
        out += [ra + ZWJ + h + x for x in plain]  # eyelash ra
    bases = sorted(set(consonants[:3] + vowels + [c + m for c in consonants[:3] for m in matras]))
    out += [b + m for b in bases + vowels for m in marks]
    out += [b + m1 + m2 for b in consonants[:2] for m1 in marks for m2 in marks]
    out += [v + f for v in vowels for f in finals + nuktas]

    seen: set[str] = set()
    unique = [s for s in out if not (s in seen or seen.add(s))]
    return sorted(unique, key=len)  # stable: shortest witnesses first


# --------------------------------------------------------------------------
# Shaping
# --------------------------------------------------------------------------


@dataclass
class Config:
    language: str | None = None  # OpenType language system tag
    features: dict[str, bool] = field(default_factory=dict)

    def label(self) -> str:
        parts = []
        if self.language:
            parts.append(f"lang={self.language.strip()}")
        parts += [f"+{k}" if v else f"-{k}" for k, v in self.features.items()]
        return " ".join(parts)


def shape_gids(font: hb.Font, text: str, script: str, cfg: Config) -> list[int]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.set_script_from_ot_tag(script.lower())
    if cfg.language:
        buf.set_language_from_ot_tag(cfg.language)
    hb.shape(font, buf, cfg.features)
    return [i.codepoint for i in buf.glyph_infos]


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def build_inventory(font_path: Path, script: str) -> dict:
    data = font_path.read_bytes()
    tt = TTFont(font_path)
    face = hb.Face(data)
    font = hb.Font(face)
    order = tt.getGlyphOrder()
    cmap = tt.getBestCmap()
    gset = tt.getGlyphSet()

    rev: dict[str, list[int]] = defaultdict(list)
    for cp, g in sorted(cmap.items()):
        rev[g].append(cp)
    # Private-use code points are a font's own shortcut to a glyph, not text:
    # they are kept in `codepoints` but never used to derive other glyphs.
    encoded = {g: chr(c[0]) for g, cps in rev.items() if (c := [cp for cp in cps if not is_pua(cp)])}

    script_lower = script.lower()
    ot_script_tags = {t for t in ("DFLT", script_lower, script_lower[:3] + "2")}
    # e.g. Deva → {'deva', 'dev2'}; harmless for scripts without a v2 tag.
    edges, lookup_feats, _ = analyse_gsub(tt, ot_script_tags)
    deriv = static_derivations(edges, encoded)

    gdef = tt["GDEF"].table if "GDEF" in tt else None
    classdefs = gdef.GlyphClassDef.classDefs if gdef and gdef.GlyphClassDef else {}
    mark_sets: dict[str, list[int]] = defaultdict(list)
    if gdef and getattr(gdef, "MarkGlyphSetsDef", None):
        for i, cov in enumerate(gdef.MarkGlyphSetsDef.Coverage):
            for g in cov.glyphs:
                mark_sets[g].append(i)

    components_of: dict[str, list[str]] = {}
    used_in: dict[str, list[str]] = defaultdict(list)
    if "glyf" in tt:
        for g in order:
            gl = tt["glyf"][g]
            if gl.isComposite():
                components_of[g] = [c.glyphName for c in gl.components]
                for c in components_of[g]:
                    used_in[c].append(g)

    produced: dict[str, list[Edge]] = defaultdict(list)
    for e in edges:
        produced[e.output].append(e)

    # ---- Shaping witnesses ---------------------------------------------
    script_chars = sorted(cp for cp in cmap if script in ucd.script_extensions(cp))
    test_set = indic_test_set(script_chars)

    langs: list[str] = []
    gsub_features: set[str] = set()
    if "GSUB" in tt:
        g = tt["GSUB"].table
        for sr in g.ScriptList.ScriptRecord:
            if sr.ScriptTag in ot_script_tags:
                langs += [str(l.LangSysTag) for l in sr.Script.LangSysRecord]
        gsub_features = {fr.FeatureTag for fr in g.FeatureList.FeatureRecord}
    langs = sorted(set(langs))
    optional = sorted(
        t for t in gsub_features
        if t.startswith(OPTIONAL_FEATURE_PREFIXES) or t in OPTIONAL_FEATURES
    )
    configs = [Config()] + [Config(language=l) for l in langs] + [
        Config(features={t: True}) for t in optional
    ]

    witness: dict[int, tuple[str, Config]] = {}
    occurrences: dict[int, int] = defaultdict(int)
    for ci, cfg in enumerate(configs):
        for s in test_set:
            gids = shape_gids(font, s, script, cfg)
            for gid in set(gids):
                if ci == 0:
                    occurrences[gid] += 1
                if gid not in witness:
                    witness[gid] = (s, cfg)

    # Fallback: a glyph with no witness whose GSUB input glyph does have one
    # is often produced by the same string with something added (a bindu,
    # an accent, a reph). Try those, repeatedly, until nothing new turns up.
    k = indic_classes(script_chars)
    h = k["viramas"][0] if k["viramas"] else ""
    prefixes = [k["ra"][0] + h] if k["ra"] and h else []
    suffixes = k["finals"] + k["other_marks"] + k["nuktas"] + k["matras"]
    suffixes += [f + o for f in k["finals"] for o in k["other_marks"]]
    suffixes += [m + o for m in k["matras"] for o in k["other_marks"]]
    if h and k["plain"]:
        suffixes += [h + k["plain"][0], h + ZWJ]
    gid_of = {n: i for i, n in enumerate(order)}
    progress = True
    while progress:
        progress = False
        missing = {gid_of[e.output] for e in edges} - set(witness)
        for target in sorted(missing):
            inputs = {g for e in produced[order[target]] for g in e.inputs}
            bases = sorted({gid_of[g] for g in inputs} & set(witness))
            bases = sorted((witness[b] for b in bases), key=lambda x: (len(x[0]), x[0]))
            cands = []
            # the glyph's own static derivation, as a string: catches long
            # clusters that the generated test set only samples
            d = deriv.get(order[target])
            if d:
                cands += [(pre + d + suf, cfg) for cfg in configs
                          for pre in [""] + prefixes for suf in ["", *suffixes[:len(k["finals"])]]]
            for w, cfg in bases:
                for pre in [""] + prefixes:
                    for suf in [""] + suffixes:
                        if pre or suf:
                            cands.append((pre + w + suf, cfg))
            for cand, cfg in sorted(cands, key=lambda c: len(c[0])):
                if target in shape_gids(font, cand, script, cfg):
                    witness[target] = (cand, cfg)
                    progress = True
                    break

    witness_configs: dict[int, list[str]] = {}
    for gid, (w, _) in witness.items():
        witness_configs[gid] = [
            c.label() or "default" for c in configs if gid in shape_gids(font, w, script, c)
        ]

    # ---- Assemble -------------------------------------------------------
    glyphs = []
    for gid, name in enumerate(order):
        bp = BoundsPen(gset)
        gset[name].draw(bp)
        cps = rev.get(name, [])
        w = witness.get(gid)
        feats = sorted({f for e in produced[name] for f in lookup_feats.get(e.lookup, ())})
        glyphs.append(
            {
                "gid": gid,
                "name": name,
                "advance": tt["hmtx"][name][0],
                "bbox": list(bp.bounds) if bp.bounds else None,
                "gdef_class": GDEF_CLASSES.get(classdefs.get(name), None),
                "mark_sets": mark_sets.get(name, []),
                "codepoints": [f"U+{cp:04X}" for cp in cps],
                "unicode": [
                    {
                        "cp": f"U+{cp:04X}",
                        "name": ucd.name(cp),
                        "gc": ucd.general_category(cp),
                        "sc": ucd.script(cp),
                        "insc": ucd.indic_syllabic_category(cp),
                        "inpc": ucd.indic_positional_category(cp),
                    }
                    for cp in cps
                ],
                "gsub_features": feats,
                "gsub_sources": [
                    {
                        "lookup": e.lookup,
                        "type": e.lookup_type,
                        "features": sorted(lookup_feats.get(e.lookup, ())),
                        "inputs": list(e.inputs),
                    }
                    for e in produced[name]
                ],
                "gsub_derivation": deriv.get(name),
                "witness": w[0] if w else None,
                "witness_config": w[1].label() if w else None,
                # every config under which the witness string yields this glyph
                "witness_configs": witness_configs.get(gid, []),
                "witness_count": occurrences.get(gid, 0),
                "components": components_of.get(name, []),
                "used_as_component_in": used_in.get(name, []),
            }
        )

    name_rec = tt["name"]
    return {
        "font": {
            "file": font_path.name,
            "family": name_rec.getDebugName(1),
            "version": name_rec.getDebugName(5),
            "sha256": hashlib.sha256(data).hexdigest(),
            "glyph_count": len(order),
        },
        "tools": {
            "harfbuzz": hb.version_string(),
            "unicode": ucd.UCD_VERSION,
        },
        "script": script,
        "shaping": {
            "test_set_size": len(test_set),
            "configs": [c.label() or "default" for c in configs],
        },
        "glyphs": glyphs,
    }


def is_pua(cp: int | str) -> bool:
    if isinstance(cp, str):  # "U+E001"
        cp = int(cp[2:], 16)
    return 0xE000 <= cp <= 0xF8FF or cp >= 0xF0000


def kind(g: dict) -> str:
    if any(not is_pua(cp) for cp in g["codepoints"]):
        return "encoded"
    if g["witness"]:
        return "shaped"
    if g["codepoints"]:
        return "pua-only"
    if g["gsub_sources"]:
        return "gsub-unwitnessed"
    if g["used_as_component_in"]:
        return "component-only"
    return "orphan"


def summary_markdown(inv: dict) -> str:
    from collections import Counter

    gl = inv["glyphs"]
    f = inv["font"]
    kinds = Counter(kind(g) for g in gl)
    lines = [
        f"# Glyph inventory: {f['family']} ({f['file']})",
        "",
        "Generated by `tools/glyph_inventory.py`; do not edit by hand.",
        "",
        f"- Font: {f['version']}, {f['glyph_count']} glyphs, SHA-256 `{f['sha256'][:16]}…`",
        f"- HarfBuzz {inv['tools']['harfbuzz']}, Unicode {inv['tools']['unicode']}",
        f"- Test set: {inv['shaping']['test_set_size']:,} strings, shaped under "
        + ", ".join(f"`{c}`" for c in inv["shaping"]["configs"]),
        "",
        "## Glyphs by how they are reached",
        "",
        "| Kind | Count | Meaning |",
        "|------|------:|---------|",
    ]
    meaning = {
        "encoded": "mapped from a code point in `cmap`",
        "shaped": "not encoded (or only at a private-use code point); produced by shaping a test string (see `witness`)",
        "pua-only": "reachable only through a private-use code point, not by shaping",
        "gsub-unwitnessed": "output of some GSUB rule, but no test string produced it",
        "component-only": "only used as a `glyf` component of other glyphs",
        "orphan": "not encoded, not a GSUB output, not a component",
    }
    for k in ("encoded", "shaped", "pua-only", "gsub-unwitnessed", "component-only", "orphan"):
        lines.append(f"| {k} | {kinds.get(k, 0)} | {meaning[k]} |")

    lines += ["", "## GDEF glyph class", "", "| Class | Count |", "|-------|------:|"]
    for c, n in Counter(g["gdef_class"] or "(none)" for g in gl).most_common():
        lines.append(f"| {c} | {n} |")

    lines += ["", "## Non-encoded glyphs by producing GSUB feature", "",
              "A glyph can be produced by more than one feature.", "",
              "| Feature | Glyphs |", "|---------|------:|"]
    fc = Counter(t for g in gl if kind(g) != "encoded" for t in g["gsub_features"])
    for t, n in sorted(fc.items()):
        lines.append(f"| `{t}` | {n} |")

    special = [g for g in gl if g["witness_config"]]
    if special:
        lines += ["", "## Glyphs that need a language system or optional feature", "",
                  "| Glyph | Witness | Code points | Produced under |",
                  "|-------|---------|-------------|----------------|"]
        for g in special:
            under = ", ".join(f"`{c}`" for c in g["witness_configs"])
            lines.append(f"| `{g['name']}` | {g['witness']} | {ucd.fmt_cps(g['witness'])} | {under} |")

    rest = [g for g in gl if kind(g) in ("gsub-unwitnessed", "component-only", "orphan")]
    lines += ["", "## Glyphs with no shaping witness", ""]
    for g in rest:
        src = "; ".join(
            f"lookup {s['lookup']} ({', '.join(s['features']) or 'no feature'}): {' + '.join(s['inputs'])}"
            for s in g["gsub_sources"]
        )
        extra = f" — component of {', '.join(f'`{x}`' for x in g['used_as_component_in'])}" if g["used_as_component_in"] else ""
        lines.append(f"- `{g['name']}` ({kind(g)}){': ' + src if src else ''}{extra}")
    return "\n".join(lines) + "\n"


def write_outputs(inv: dict, out_dir: Path, stem: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{stem}.summary.md").write_text(summary_markdown(inv), encoding="utf-8")
    (out_dir / f"{stem}.json").write_text(
        json.dumps(inv, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    cols = [
        "gid", "name", "kind", "gdef_class", "codepoints", "unicode_name", "insc",
        "advance", "gsub_features", "witness", "witness_codepoints", "witness_config",
        "witness_count", "gsub_derivation_glyph_order",
    ]
    with open(out_dir / f"{stem}.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        w.writerow(cols)
        for g in inv["glyphs"]:
            w.writerow(
                [
                    g["gid"], g["name"], kind(g), g["gdef_class"] or "",
                    " ".join(g["codepoints"]),
                    "; ".join(u["name"] for u in g["unicode"]),
                    "; ".join(u["insc"] for u in g["unicode"]),
                    g["advance"], " ".join(g["gsub_features"]),
                    g["witness"] or "", ucd.fmt_cps(g["witness"] or ""),
                    g["witness_config"] or "", g["witness_count"],
                    ucd.fmt_cps(g["gsub_derivation"] or ""),
                ]
            )


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("font", type=Path)
    ap.add_argument("--script", required=True, help="ISO 15924 code, e.g. Deva")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--stem", help="output file stem (default: font file stem)")
    args = ap.parse_args(argv)
    inv = build_inventory(args.font, args.script)
    write_outputs(inv, args.out_dir, args.stem or args.font.stem)
    from collections import Counter

    print(inv["font"]["family"], inv["font"]["version"], file=sys.stderr)
    print(f"test set: {inv['shaping']['test_set_size']} strings × "
          f"{len(inv['shaping']['configs'])} configs", file=sys.stderr)
    print(dict(Counter(kind(g) for g in inv["glyphs"])), file=sys.stderr)


if __name__ == "__main__":
    main()
