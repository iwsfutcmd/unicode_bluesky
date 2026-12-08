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
| [`Deva/`](Deva/) | Devanagari | Setup; basis font imported |

## License

Original work in this repository is under the [MIT License](LICENSE).
Third-party material (e.g. Noto fonts under `*/noto/`) keeps its own
license — see the `OFL.txt` alongside it.
