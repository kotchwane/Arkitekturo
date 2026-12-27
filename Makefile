# The app's data, from the Wikisource dump extract and the downloaded drawings to the APK's assets.
#   make venv     the Python environment (once)
#   make data     database + drawings + the generic church page (church/) into app/src/main/assets
#   make dump     re-extract Viollet-le-Duc's pages from the latest fr.wikisource dump (~2.6 GB streamed)
#   make figures  download the drawings from Wikimedia (slow, resumable)

PY      = .venv/bin/python -I
DUMP    = data/raw/vld-wikisource-dump.jsonl
ASSETS  = app/src/main/assets

.PHONY: venv data dump figures check

venv:
	python3 -m venv .venv && .venv/bin/pip install -q mwparserfromhell pillow

data: $(ASSETS)/dictionnaire.db $(ASSETS)/church/index.html
	$(PY) pipeline/build_figures.py build/dictionnaire.db $(ASSETS)/figures drawings/cleaned data/raw/figures drawings/original

build/dictionnaire.json: $(DUMP) pipeline/build_dictionary.py pipeline/wikitext.py
	$(PY) pipeline/build_dictionary.py $(DUMP) $@

build/index-communes.json: $(DUMP) pipeline/index_communes.py
	$(PY) pipeline/index_communes.py $(DUMP) $@

build/places.json: pipeline/extras.tsv pipeline/figure_numbers.tsv build/dictionnaire.json build/index-communes.json pipeline/build_places.py pipeline/place_aliases.tsv pipeline/figure_places.tsv pipeline/building_names.tsv pipeline/place_coords.tsv
	$(PY) pipeline/build_places.py build/dictionnaire.json build/index-communes.json pipeline/place_aliases.tsv \
	    $(if $(wildcard data/raw/wikidata-places.json),data/raw/wikidata-places.json,-) $@

build/dictionnaire.db: build/dictionnaire.json pipeline/figure_numbers.tsv build/places.json pipeline/build_db.py pipeline/parts.tsv pipeline/labels.tsv pipeline/labelled.tsv pipeline/parts_map.tsv pipeline/captions.py pipeline/letters.tsv pipeline/letters.py pipeline/mention_text.py pipeline/notices.tsv
	$(PY) pipeline/build_db.py $< data/raw/figures/figures-info.json build/places.json $@
	$(PY) pipeline/check_db.py $@

$(ASSETS)/dictionnaire.db: build/dictionnaire.db
	cp $< $@

$(ASSETS)/church/index.html: church/index.html pipeline/build_church.py $(wildcard vendor/three-r147/*)
	$(PY) pipeline/build_church.py $< vendor/three-r147 $(ASSETS)/church

dump:
	curl -s https://dumps.wikimedia.org/frwikisource/latest/frwikisource-latest-pages-articles.xml.bz2 \
	  | bzip2 -dc | $(PY) tools/extract_from_dump.py $(DUMP)

figures:
	$(PY) tools/fetch_figures.py $(DUMP) data/raw/figures
