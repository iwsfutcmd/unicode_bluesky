#!/usr/bin/env python3
"""Build proposals/viz/index.html: a page that shows how each proposal option
encodes a piece of text, and whether the encoding changes when only the
typographic tradition changes.

Inlines proto.js (the converter), the consonant-pair forms of two fonts from
analysis/conjunct_forms.tsv (as examples of two traditions), and the two fonts
themselves, so the page works offline.
"""
from __future__ import annotations

import base64
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEVA = HERE.parents[1]

# (key, label, column in conjunct_forms.tsv, font file)
STYLES = [
    ("hindi", "Modern Hindi style", "Noto Sans", DEVA / "noto/fonts/NotoSansDevanagari-Regular.ttf"),
    ("sanskrit", "Sanskrit stacked style", "Siddhanta", DEVA / "siddhanta/fonts/Siddhanta.ttf"),
]
CODES = {"ligature": "l", "stacked": "s", "half": "h", "virama": "v", "near-full": "n", "other": "o"}


def main() -> None:
    rows = list(csv.reader(open(DEVA / "analysis/conjunct_forms.tsv", encoding="utf-8"), delimiter="\t"))
    head = rows[0]
    forms = {}
    for key, _, col, _ in STYLES:
        i = head.index(col)
        forms[key] = {r[0][0] + r[0][2]: CODES[r[i]] for r in rows[1:]}
    data = {"styles": [{"key": k, "label": lab, "font": col} for k, lab, col, _ in STYLES], "forms": forms}

    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*PROTO*/", (HERE / "proto.js").read_text(encoding="utf-8").split("if (typeof module")[0])
    page = page.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    for key, _, _, path in STYLES:
        page = page.replace(f"__FONT_{key.upper()}__", base64.b64encode(path.read_bytes()).decode())
    out = DEVA / "proposals/viz/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"{out}: {out.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main()
