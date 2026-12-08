# Regenerate derived data for Devanagari. Run from this directory: `make`.
PY ?= python3
FONT := noto/fonts/NotoSansDevanagari-Regular.ttf
SRC  := noto/sources/NotoSansDevanagari.glyphspackage
OUT  := inventory

all: $(OUT)/NotoSansDevanagari-Regular.tsv $(OUT)/NotoSansDevanagari.fea typology/glyphs.tsv explorer/index.html

$(OUT)/NotoSansDevanagari-Regular.tsv: $(FONT) ../tools/glyph_inventory.py ../tools/ucd.py
	$(PY) ../tools/glyph_inventory.py $(FONT) --script Deva --out-dir $(OUT)

$(OUT)/NotoSansDevanagari.fea: $(SRC) ../tools/extract_features.py
	$(PY) ../tools/extract_features.py $(SRC) $@ --check $(FONT)

typology/glyphs.tsv: tools/typology.py $(OUT)/NotoSansDevanagari-Regular.tsv $(FONT)
	$(PY) tools/typology.py

explorer/index.html: tools/explorer.py tools/explorer_template.html typology/glyphs.tsv $(FONT)
	$(PY) tools/explorer.py

.PHONY: all
