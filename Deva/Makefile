# Regenerate derived data for Devanagari. Run from this directory: `make`.
PY ?= python3
FAMILIES := NotoSansDevanagari NotoSerifDevanagari
font = noto/fonts/$(1)-Regular.ttf

all: $(foreach f,$(FAMILIES),inventory/$(f)-Regular.tsv inventory/$(f).fea typology/$(f)/glyphs.tsv) explorer/index.html analysis/examples.md

inventory/%-Regular.tsv: noto/fonts/%-Regular.ttf ../tools/glyph_inventory.py ../tools/ucd.py
	$(PY) ../tools/glyph_inventory.py $< --script Deva --out-dir inventory

inventory/%.fea: noto/sources/%.glyphspackage ../tools/extract_features.py
	$(PY) ../tools/extract_features.py $< $@ --check noto/fonts/$*-Regular.ttf

typology/%/glyphs.tsv: tools/typology.py inventory/%-Regular.tsv noto/fonts/%-Regular.ttf
	$(PY) tools/typology.py --font noto/fonts/$*-Regular.ttf --inventory inventory/$*-Regular.json --out typology/$*

explorer/index.html: tools/explorer.py tools/explorer_template.html $(foreach f,$(FAMILIES),typology/$(f)/glyphs.tsv)
	$(PY) tools/explorer.py

analysis/examples.md: tools/encoding_examples.py ../tools/shape.py $(foreach f,$(FAMILIES),noto/fonts/$(f)-Regular.ttf)
	$(PY) tools/encoding_examples.py

.PHONY: all
