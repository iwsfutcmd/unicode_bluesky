# 05. Atomic conjuncts as letters

**Options.** Should the conjuncts that readers treat as letters, क्ष and
ज्ञ above all, be encoded as letters of their own, rather than as two
consonants joined?

## Which conjuncts are "atomic"

Many clusters are ligatures in every font we studied: 27 of the 1,089
consonant pairs are ligatures in all four ([`../analysis/conjunct_forms.md`](../analysis/conjunct_forms.md)),
including द्य, द्ध, श्व, ह्म and ष्ट. Being a ligature everywhere is not
enough: द्य still shows द, and श्च shows श. What sets a few apart:

| | क्ष | ज्ञ | त्र | श्र | द्य, ह्म, … |
|--|--|--|--|--|--|
| Ligature in all four fonts | yes | yes | rakār form | rakār form | yes |
| Parts visible in the drawing | no | no | partly (त's top) | partly | yes |
| Taught as a letter (वर्णमाला, after ह) | yes | yes | in Hindi and Nepali | in Hindi | no |
| Sorted as a letter | Marathi: after ळ | Marathi: after क्ष | no | no | no |
| Sound equals its parts | yes (kṣ) | **no**: Hindi gy, Marathi dny, Sanskrit jñ | yes | yes | yes |

Collation is from ICU 78 as shipped in Node (CLDR tailorings): Marathi sorts
`… ह ळ क्ष ज्ञ`, while Hindi, Nepali and Sanskrit sort क्ष under क and ज्ञ
under ज.

So क्ष and ज्ञ are atomic on every count. त्र and श्र are letters in the
alphabet chart, but in this proposal they are already त RAKAR and श RAKAR
([01](01-ra.md)), and their shapes are rakār's, which is the font's
business. Everything else is a ligature that a tradition may or may not
make, and stays with the joining options ([02](02-virama.md)).

## Options

| | Encoding of क्ष | The sequence क + join + ष |
|--|--|--|
| **K0** No atomic letters | क (join) ष, as today | is क्ष |
| **K1** Atomic letters, sequence distinct | KSSA | a different text: the same consonants drawn from their parts (half क + ष), which today needs ZWJ (क्‍ष) |
| **K2** Atomic letters, sequence not allowed | KSSA | ill-formed; converters map it to KSSA |
| **K3** Atomic letters that decompose canonically | KSSA ≡ क (join) ष | the same text, in two spellings |

Each option can cover {क्ष, ज्ञ} or {क्ष, ज्ञ, त्र, श्र}. With त्र and
श्र, the letter replaces त RAKAR and श RAKAR; RAKAR stays for every other
consonant.

### Against the goals

| | K0 | K1 | K2 | K3 |
|--|--|--|--|--|
| 1. Font magic | The most opaque ligatures are left to the font | **None for these:** a letter is a glyph | As K1 | As K1 in theory; fonts must handle both spellings |
| 2. Grapheme ↔ code point | क्ष is three units, one of them invisible | **One letter, one code point** | As K1 | Two spellings for one grapheme |
| 3. Akṣara | Clean | Clean | Clean | Clean, after normalization |
| 5. Units for editors | क्ष is three units | **One unit** | One unit | One or three, by normal form |
| 6. No ZWJ | Half क + ष has no way to be written in A, D, E | **The plain sequence is the unligated form** | No unligated form | As K0 |
| Tradition test | Passes | Passes: क्ष and ज्ञ are ligatures in every tradition sampled | Passes | Passes |
| Sound, search | Read from the parts | A property: KSSA = /kṣ/; JNYA's value depends on the language, like any letter's | As K1 | Read from the decomposition |
| Collation | Marathi needs a contraction | Marathi gets a letter; Hindi, Nepali and Sanskrit need an expansion (KSSA sorts as क ष) | As K1 | As K0 |
| Size | — | +2 (or +4 with त्र श्र) | +2 (+4) | +2 (+4) |

**Comparison.** K3 is the model of Unicode's nukta letters (U+0958–095F),
whose composition exclusions are the cautionary tale: two spellings, and
normalization that undoes the precomposed letter. A clean slate has no
older sequences to stay compatible with, so it can choose K1 or K2. They
differ only in what the plain sequence means: K1 gives it a use, the
unligated drawing that today takes ZWJ; K2 keeps one spelling per word.

### With the joining options

The atomic letters join like any consonant: लक्ष्मी is ल KSSA (join) म ी.

- **A, B, C:** no change.
- **E, F:** KSSA and JNYA need half letters too (क्ष्‍ in लक्ष्मी, लक्ष्य):
  +2, or +4 with त्र श्र.
- **D:** atomic letters are D restricted to a closed set chosen on
  evidence, which avoids D's open-ended inventory.
- **Reph and rakār** sit on them as on any consonant (र्क्ष, rare).

## Converting today's text

| Unicode | K1 | K2 |
|--|--|--|
| क ् ष | KSSA | KSSA |
| क ् ZWJ ष | क CONJOINER ष (unligated) | KSSA |
| क ् ZWNJ ष | क VIRAMA ष | क VIRAMA ष |

The prototype converter ([`tools/proto.py`](tools/proto.py)) does not
apply these yet; the options page does, with the "Atomic letters" switch.

## Notes

- **Other atomic candidates:** other ligatures can be just as opaque
  (ह्न, द्ब). They fail the "taught as a letter" test, and some differ
  between traditions (ङ्क is a ligature in Noto Sans and stacked in the
  other three), so they stay with joining.
- **Nepali and Marathi alphabet charts** should be checked for what they
  list after ह. Nepali lists क्ष त्र ज्ञ, but ICU's Nepali collation
  doesn't treat them as letters.
