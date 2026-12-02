"""Single source of truth for Kukkiri repository and dataset paths."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BUILD_DIR = BASE_DIR / "build"
DIST_DIR = BASE_DIR / "dist"
ADDON_SRC_DIR = BASE_DIR / "addon" / "kukkiri_gate"
TOOLS_DIR = BASE_DIR / "tools"

# Datasets under data/
JITEN_CSV = DATA_DIR / "frequency_list_global.csv"
JMDICT_GZ_PATH = DATA_DIR / "JMdict_e.gz"
MANABI_CSV_PATH = DATA_DIR / "manabi.csv"
KANJIUM_ACCENTS_TXT = DATA_DIR / "kanjium_accents.txt"
DEFAULT_GRAMMAR_INDEX = DATA_DIR / "grammar_search_en.json"

# Build artifacts & cached schema
DEFAULT_CURRICULUM_PATH = BUILD_DIR / "curriculum.json"
DEFAULT_PERSONAL_DICTS_CACHE = BUILD_DIR / "personal_dicts_cache.json"
CACHED_KIKU_TYPED_JSON = BASE_DIR / "kiku_typed_model.json"

# Optional external sources on original authoring machine
KANJI_DB_PATH = Path(
    "/home/bee/kanji_anki_sonarqube_work3/app/src/main/assets/dictionaries/kanji_dictionary.db"
)
SIMILAR_TSV_PATH = Path(
    "/home/bee/kanji_anki_sonarqube_work3/app/src/main/res/raw/similar_kanji.tsv"
)
KIKU_DB_TAR_PATH = Path(
    "/home/bee/.local/share/Anki2/User 1/collection.media/_kiku_db_main.tar"
)
LIVE_ANKI_COL = Path("/home/bee/.local/share/Anki2/User 1/collection.anki2")
