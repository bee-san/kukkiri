# Shikkuri: run from this folder. `make` lists the targets.
PY ?= python3

.PHONY: help install fetch readings words check test deck personal candidates native-check clean

help:
	@echo "make install     install build and test dependencies"
	@echo "make fetch       download the pinned dictionary corpus (14 MB) into data/"
	@echo "make readings    add furigana for new deck-written sentences to content/readings.json"
	@echo "make words       add tap-to-look-up words (JMdict) for new sentences to content/words.json"
	@echo "make check       validate content (fast, no Anki needed)"
	@echo "make test        Python and card-template tests"
	@echo "make deck        build and verify dist/Shikkuri.apkg"
	@echo "make personal    build with local/ too (commercial sentences: never publish)"
	@echo "make candidates  write reports/candidates.csv"
	@echo "make native-check write reports/native-check.csv: every deck-written sentence, for a native speaker"

install:
	$(PY) -m pip install -r requirements.txt -r requirements-readings.txt -r requirements-dev.txt

fetch:
	$(PY) build.py fetch

readings:
	$(PY) build.py readings

words:
	$(PY) build.py words

check:
	$(PY) build.py check

test:
	$(PY) -m pytest -q tests
	node --test tests/*.mjs

deck:
	$(PY) build.py build

personal:
	$(PY) build.py --personal build

native-check:
	$(PY) tools/native_check.py

candidates:
	$(PY) tools/candidates.py

clean:
	rm -rf dist build reports/*.csv
