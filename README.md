# unicode_bluesky

Research toward a **clean-slate text encoding**: if we were designing the
encoding of a script from scratch today — with none of the legacy
constraints of ISCII, Unicode's existing block layouts, normalization
stability, or compatibility characters — what would it look like?

This is exploratory research connected to work at the Unicode Consortium.
Nothing here is a proposal, a standard, or a statement of Consortium policy.

## Layout

Each script gets a directory named by its [ISO 15924](https://www.unicode.org/iso15924/)
code:

| Directory | Script | Status |
|-----------|--------|--------|
| [`Deva/`](Deva/) | Devanagari | Four fonts (Noto Sans and Serif, Shobhika, Siddhanta); glyph inventories; glyph typologies; explorer; [analysis](Deva/ANALYSIS.md) |

Shared tooling (HarfBuzz shaping and tracing, glyph inventories) is in
[`tools/`](tools/). Vendored Unicode Character Database files are in
[`data/ucd/`](data/ucd/).

## Setup

```bash
python3 -m pip install -r requirements.txt
```

HarfBuzz comes bundled with `uharfbuzz`, so no system install is needed.

## License

Original work in this repository is under the [MIT License](LICENSE).
Third-party material keeps its own license: Noto fonts and material
derived from them are under the SIL OFL 1.1, and UCD files are under the
Unicode License v3. See [`LICENSE`](LICENSE) for the list.
