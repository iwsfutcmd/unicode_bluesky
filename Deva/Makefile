# Regenerate derived data for Devanagari. Run from this directory: `make`.
PY ?= python3
# Fonts classified by glyph name (Noto naming scheme)
FAMILIES := NotoSansDevanagari NotoSerifDevanagari
# Fonts classified from shaping evidence only
SHOBHIKA  := shobhika/fonts/Shobhika-Regular.otf
SIDDHANTA := siddhanta/fonts/Siddhanta.ttf

all: $(foreach f,$(FAMILIES),inventory/$(f)-Regular.tsv inventory/$(f).fea typology/$(f)/glyphs.tsv typology/$(f)/glyphs.shaped.json) \
     typology/Shobhika/glyphs.tsv typology/Siddhanta/glyphs.tsv explorer/index.html analysis/examples.md \
     analysis/conjunct_forms.md proposals/roundtrip.md proposals/viz/index.html

# ---- Glyph inventories -------------------------------------------------------
inventory/%-Regular.tsv: noto/fonts/%-Regular.ttf ../tools/glyph_inventory.py ../tools/ucd.py
	$(PY) ../tools/glyph_inventory.py $< --script Deva --out-dir inventory

inventory/Shobhika-Regular.tsv: $(SHOBHIKA) ../tools/glyph_inventory.py ../tools/ucd.py
	$(PY) ../tools/glyph_inventory.py $< --script Deva --out-dir inventory

inventory/Siddhanta.tsv: $(SIDDHANTA) ../tools/glyph_inventory.py ../tools/ucd.py
	$(PY) ../tools/glyph_inventory.py $< --script Deva --out-dir inventory

inventory/%.fea: noto/sources/%.glyphspackage ../tools/extract_features.py
	$(PY) ../tools/extract_features.py $< $@ --check noto/fonts/$*-Regular.ttf

# ---- Typologies --------------------------------------------------------------
# Noto: by glyph name
typology/%/glyphs.tsv: tools/typology.py inventory/%-Regular.tsv noto/fonts/%-Regular.ttf
	$(PY) tools/typology.py --font noto/fonts/$*-Regular.ttf --inventory inventory/$*-Regular.json --out typology/$*

# Noto again, from shaping evidence: checks that classifier against the names,
# and gives every font comparable units for the explorer
typology/%/glyphs.shaped.json: tools/typology_shaped.py typology/%/glyphs.tsv
	$(PY) tools/typology_shaped.py --font noto/fonts/$*-Regular.ttf --inventory inventory/$*-Regular.json \
	  --json-only $@ --validate typology/$*/glyphs.json

# Other fonts: from shaping evidence (needs the Noto typologies for code point readings)
NOTO_TYP := $(foreach f,$(FAMILIES),typology/$(f)/glyphs.tsv)

typology/Shobhika/glyphs.tsv: tools/typology_shaped.py inventory/Shobhika-Regular.tsv $(NOTO_TYP)
	$(PY) tools/typology_shaped.py --font $(SHOBHIKA) --inventory inventory/Shobhika-Regular.json --out typology/Shobhika

typology/Siddhanta/glyphs.tsv: tools/typology_shaped.py inventory/Siddhanta.tsv $(NOTO_TYP)
	$(PY) tools/typology_shaped.py --font $(SIDDHANTA) --inventory inventory/Siddhanta.json --out typology/Siddhanta

# ---- Explorer and analysis ---------------------------------------------------
explorer/index.html: tools/explorer.py tools/explorer_template.html $(NOTO_TYP) \
                     $(foreach f,$(FAMILIES),typology/$(f)/glyphs.shaped.json) \
                     typology/Shobhika/glyphs.tsv typology/Siddhanta/glyphs.tsv
	$(PY) tools/explorer.py

analysis/examples.md: tools/encoding_examples.py ../tools/shape.py $(foreach f,$(FAMILIES),noto/fonts/$(f)-Regular.ttf)
	$(PY) tools/encoding_examples.py

.PHONY: all

# ---- Conjunct forms and the proposal prototype --------------------------------
ALL_TYP := $(NOTO_TYP) $(foreach f,$(FAMILIES),typology/$(f)/glyphs.shaped.json) \
           typology/Shobhika/glyphs.tsv typology/Siddhanta/glyphs.tsv
ALL_INV := $(foreach f,$(FAMILIES),inventory/$(f)-Regular.tsv) inventory/Shobhika-Regular.tsv inventory/Siddhanta.tsv

analysis/conjunct_forms.md: tools/conjunct_forms.py $(ALL_TYP)
	$(PY) tools/conjunct_forms.py

proposals/roundtrip.md: proposals/tools/proto.py $(ALL_INV)
	$(PY) proposals/tools/proto.py --test
	$(PY) proposals/tools/proto.py --roundtrip $@


proposals/viz/index.html: proposals/tools/build_viz.py proposals/tools/viz_template.html proposals/tools/proto.js analysis/conjunct_forms.tsv
	$(PY) proposals/tools/build_viz.py
