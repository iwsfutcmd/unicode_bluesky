# 02. Visible virāma and conjunct formation

**Status: decided** that a visible virāma and the joining of consonants are
separate units, and that they mark different akṣara structures. How the
joining is encoded is a set of **options**, A–F.

## Decided: VIRAMA ends the akṣara, joining keeps it whole

| Unit | Meaning | Akṣaras | Example |
|------|---------|---------|---------|
| VIRAMA | The consonant has no vowel and is drawn with the visible virāma stroke | The akṣara ends here: ट्क with a visible virāma is **two** | जगत् = ज ग त VIRAMA |
| Joining (one CONJOINER in option A; other options below) | The consonant has no vowel and joins the next one | **One** akṣara, drawn as a ligature, half form or stack | क्ष = क CONJOINER ष |

Today U+094D does both jobs, and ZWNJ and ZWJ steer between them
([§1](../ANALYSIS.md#1-one-virama-three-jobs)).

### Why

- **One code point, three jobs.** U+094D marks a missing vowel, asks for
  a conjunct, and is drawn as a visible stroke. The writer can only hint
  with ZWJ and ZWNJ, and the hints aren't reliable (§1).
- **The akṣara becomes readable from the text** (goal 3). Since Unicode
  15.1, grapheme segmentation joins C + virāma + C into one cluster (rule
  GB9c) even where the font then shows a visible virāma, so software and
  reader disagree about where the akṣara ends. With the split, they agree.
- **Precedent:**
  - Khmer separates COENG U+17D2 (forms subscripts, invisible) from
    VIRIAM U+17D1 (visible);
  - Myanmar split U+1039 VIRAMA (stacking, invisible) from U+103A ASAT
    (visible killer) in Unicode 5.1, to stop exactly this ambiguity.

### Consequence: a visible virāma is structure, not a font's fallback

A visible virāma makes two akṣaras, so it is in the text, not chosen by the
font (goal 1). The same cluster can then be spelled two ways:

- Standard Hindi spelling, as we understand it, prefers a visible halant
  after the stemless consonants ङ ट ठ ड ढ द (to check against the Central
  Hindi Directorate's rules). A Hindi text writes ट्क as **ट VIRAMA क**:
  two akṣaras.
- Sanskrit typography stacks the same cluster: **ट + joining + क**, one
  akṣara.

These are different texts, and that is intended: the akṣara structure
differs, and so do the cursor stops and the spacing between akṣaras. The
tradition test still applies, but only **within one akṣara**: whether a
joined cluster is drawn as a ligature, half form or stack is presentation.

What this asks of fonts: a joined cluster is always drawn as one akṣara,
never with a visible virāma. Today's fonts fall back to the virāma where
they have no form ([`../analysis/conjunct_forms.md`](../analysis/conjunct_forms.md)
counts 173 such pairs in Noto); a font for the new encoding must have a
half, stacked or ligated form for every pair, or a generic one.

**Converting today's text:** U+094D between consonants doesn't say which
was meant. The prototype maps it to joining, which is what Unicode asks
for, and ् ZWNJ to VIRAMA. Today's ् ZWJ (a half form requested) becomes
a placeholder HALFREQ unit, which is option B's request and which the other
options drop; any other ZWJ or ZWNJ is dropped. No ZWJ or ZWNJ survives
conversion (goal 6). A Hindi corpus may need a language rule (VIRAMA
after the stemless consonants) where the source font showed a virāma.

### How today's fonts draw clusters

Evidence of how much drawing varies, not a constraint. All 1,089 pairs of
basic consonants, ra excluded:

| Form | Noto Sans | Noto Serif | Shobhika | Siddhanta |
|---|--:|--:|--:|--:|
| ligature | 41 | 38 | 423 | 89 |
| stacked | 6 | 12 | 90 | 222 |
| half | 838 | 835 | 447 | 778 |
| visible virāma | 173 | 173 | 129 | 0 |
| near-full half form | 31 | 31 | 0 | 0 |

All four agree on only 450 pairs. Siddhanta never shows a virāma; Noto
shows one wherever it has no form for a cluster after a stemless consonant
(ट्क, ड्ग).

## Options: how joining is encoded

### Options

| | Encoding of क्ष | In short |
|--|---|---|
| **A** One conjoiner | क CONJOINER ष | Joining is one invisible character; the form is the font's |
| **B** Conjoiner + requests | क CONJOINER (half) ष | A, plus optional form requests that matching ignores |
| **C** Form joiners | क HALF ष, or क STACK ष | Two joiners: side by side, or one under the other |
| **D** Ligature units | KSSA | One unit per cluster. The set of ligatures is open-ended and differs by tradition |
| **E** Half letters | HALF-KA ष | Each consonant has a half letter, meaning "not last in its cluster"; no conjoiner |
| **F** Half + subjoined letters | HALF-KA ष, or क SUBJOINED-SSA | E plus subjoined letters for stacks, as Tibetan does (U+0F90–U+0FBC) |

Visual alternatives (stored in drawn order, or as bodies and stems) are in
[03](03-visual.md).

**Without ZWJ or ZWNJ (goal 6).** Each option has to cover what today's
hints do. Eyelash ra (EYELASH), a visible virāma (VIRAMA) and a full ra
after a half form (CONJOINER र, vs. RAKAR) are settled units in every
option. What remains is the requested half form, क्‍ष instead of the
ligature, and a standalone half form (क्‍):

| | Requested half form | Standalone half form |
|--|--|--|
| **A** | Not recorded: presentation | No way to write it |
| **B** | Its own HALF request character | CONJOINER + request with nothing after it |
| **C** | The HALF joiner | HALF joiner with nothing after it |
| **D** | Not recorded | No way to write it |
| **E**, **F** | Not recorded: HALF-KA ष may be ligated | The half letter alone |


### Against the goals

| | A | B | C | E | F |
|--|--|--|--|--|--|
| 1. Font magic | Font picks the form | Font picks, unless asked | Text picks horizontal or vertical | Font picks the form | Text picks |
| 2. Grapheme ↔ code point | A half form is two characters, one invisible | More invisible characters | Explicit, but invisible joiners | **One half form, one code point**, in horizontal traditions; in a stack the "half" letter is the top | Explicit in both traditions |
| 3. Akṣara | Yes | Yes | Yes | Yes | Yes |
| 4. Reordering | None added | None added | None added | None added | None added |
| 5. Units in क्ष, for editors | क, joiner, ष: three units in one akṣara; a half form is two, one invisible | As A, plus the request | As A | Half क, ष: **a half form is one unit** | As E |
| Tradition test | Passes | Passes (requests aside) | **Fails** | Passes | **Fails** |
| Size (see below) | 5 | 5, plus requests: about 8 | 6 | about 43; nukta letters need a rule | about 83 |

**Size** counts the units each option has beyond the letters, vowel signs
and marks, which all options share. Every option includes the settled
units REPH, RAKAR, EYELASH and VIRAMA (4); today the count is 1 (U+094D),
with ZWJ and ZWNJ borrowed from General Punctuation.

| | Settled | Joining | Total |
|--|--|--|--|
| **A** | 4 | CONJOINER | 5 |
| **B** | 4 | CONJOINER + requests (half, stack, open) | about 8 |
| **C** | 4 | HALF, STACK | 6 |
| **D** | 4 | one per cluster: hundreds, open-ended | — |
| **E** | 3: EYELASH is the half letter of ra | a half letter per consonant (~40), and half rakār | about 43 |
| **F** | 3 | E's half letters + a subjoined letter per consonant (~40) | about 83 |

Atomic letters ([05](05-atomic-conjuncts.md)) add 2 (क्ष ज्ञ) or 4 (with त्र
श्र) to any option, and as many again to E and F for their half letters.

Notes:
- **E carries exactly A's information;** only the factoring differs. "Joins
  the next consonant" is folded into the consonant instead of following it
  as its own character.
- **E's strengths are goal 2 and goal 5.** A font maker maps one half
  glyph to one code point; a user who sees a half form sees one character,
  and a standalone half form (in teaching charts) needs nothing special.
  Eyelash ra becomes simply HALF-RA.
- **E's costs.**
  - The consonant inventory doubles.
  - Nukta letters need a rule: either atomic half nukta letters, or the
    nukta follows the half letter.
  - Rakār before a join needs a half form of the body (क्र्य).
  - "Half" is a misnomer where a tradition stacks: it means "not last in
    the cluster".
  - Unicode's own atomic dead forms, Malayalam chillus and Bengali khanda
    ta, caused trouble because they duplicated older sequences. A clean
    slate has no older sequences, so that problem does not arise.
- **C and F fail the tradition test:** the same word is spelled
  differently in a Hindi and a Sanskrit printing.

### Comparison

A and E both pass the tradition test and give a clean akṣara. E does
better on goals 2 and 5; A is smaller and makes no claim about the
drawn form. B can be added to either, if plain-text control of the form is
wanted. C and F record the tradition in the text, which is what they offer
and what the tradition test counts against them. D needs an open-ended
inventory.

### Evidence that bears on the options

1. **Minimal pairs** whose spelling depends on half vs. stacked vs.
   ligature (EYELASH vs. REPH is one, handled in [01](01-ra.md)). One
   would favour C or F.
2. **Font makers' view:** is a half-letter inventory (E) easier to build
   and test than glyphs reached through a conjoiner (A)?
3. **Orthographic norms:** which languages *require* a visible virāma
   after which consonants (now a matter of spelling, see above).
4. **Corpus:** how often real text uses ZWJ or ZWNJ after a virāma, and for
   what; and how often standalone half forms appear.
