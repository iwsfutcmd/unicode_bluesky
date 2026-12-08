"""Unicode character data used by the tools in this repository.

General properties come from ``unicodedata2`` (kept current with the latest
Unicode version, unlike the standard library). Properties that neither
module exposes are read from the UCD files vendored in ``data/ucd/``.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import unicodedata2 as unicodedata
from fontTools import unicodedata as ftud

UCD_VERSION = "18.0.0"
UCD_DIR = Path(__file__).resolve().parent.parent / "data" / "ucd" / UCD_VERSION

assert unicodedata.unidata_version == UCD_VERSION, (
    f"unicodedata2 is Unicode {unicodedata.unidata_version}, "
    f"vendored UCD files are {UCD_VERSION}"
)


def _parse_property_file(path: Path) -> dict[int, str]:
    """Parse a UCD file of the form ``XXXX(..YYYY) ; Value # comment``."""
    values: dict[int, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        cps, value = (field.strip() for field in line.split(";", 1))
        first, _, last = cps.partition("..")
        for cp in range(int(first, 16), int(last or first, 16) + 1):
            values[cp] = value
    return values


@cache
def _insc() -> dict[int, str]:
    return _parse_property_file(UCD_DIR / "IndicSyllabicCategory.txt")


@cache
def _inpc() -> dict[int, str]:
    return _parse_property_file(UCD_DIR / "IndicPositionalCategory.txt")


def indic_syllabic_category(cp: int) -> str:
    return _insc().get(cp, "Other")


def indic_positional_category(cp: int) -> str:
    return _inpc().get(cp, "NA")


def name(cp: int) -> str:
    return unicodedata.name(chr(cp), "")


def general_category(cp: int) -> str:
    return unicodedata.category(chr(cp))


def script(cp: int) -> str:
    """ISO 15924 code of the Script property."""
    return ftud.script(chr(cp))


def script_extensions(cp: int) -> set[str]:
    """ISO 15924 codes of the Script_Extensions property."""
    return set(ftud.script_extension(chr(cp)))


def fmt_cps(s: str) -> str:
    """Format a string as space-separated U+XXXX code points."""
    return " ".join(f"U+{ord(c):04X}" for c in s)
