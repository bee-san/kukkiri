"""Where the grammar data comes from: one pinned revision of Bee's Ultimate Grammar Dictionary.

The corpus is downloaded once into data/ (which git ignores) and checked against its SHA-256,
so every build, local or in CI, reads exactly the same bytes.
"""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path

from . import DATA_DIR

DICTIONARY_REPO = "bee-san/bees-ultimate-grammar-dictionary"
# Revision 2026.11.30.2 of the dictionary's publication snapshot.
DICTIONARY_COMMIT = "7dbfa769867fbecc79a86bcc1839a7edc3f96656"
CORPUS_PATH_IN_REPO = "website/data/corpus.json.gz"
CORPUS_SHA256 = "32e054675f6730b54cc872096870f1c2597c1378d4f567480c466309e654310e"
CORPUS_BYTES = 14314371
CORPUS_URL = f"https://raw.githubusercontent.com/{DICTIONARY_REPO}/{DICTIONARY_COMMIT}/{CORPUS_PATH_IN_REPO}"
DEFAULT_CORPUS = DATA_DIR / "corpus.json.gz"

SITE_URL = "https://bee-san.github.io/bees-ultimate-grammar-dictionary"


def grammar_slug(expression: str) -> str:
    """The dictionary's article slug. Must match src/bugd/site_links.py in the dictionary repo exactly."""
    return hashlib.sha256(expression.encode("utf-8")).hexdigest()[:20]


def grammar_url(expression: str, *, english: bool = True) -> str:
    return f"{SITE_URL}/{'en/' if english else ''}grammar/{grammar_slug(expression)}/"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_corpus(path: Path) -> None:
    digest = sha256_file(path)
    if digest != CORPUS_SHA256:
        raise SystemExit(
            f"{path} has SHA-256 {digest}, expected {CORPUS_SHA256}.\n"
            "Delete it and run `make fetch` again, or update the pin in shikkuri/source.py on purpose."
        )


def fetch_corpus(dest: Path = DEFAULT_CORPUS, *, force: bool = False) -> Path:
    """Download the pinned corpus unless a verified copy is already there."""
    if dest.exists() and not force:
        verify_corpus(dest)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"Downloading {CORPUS_URL}")
    with urllib.request.urlopen(CORPUS_URL, timeout=120) as resp, part.open("wb") as out:
        shutil.copyfileobj(resp, out)
    verify_corpus(part)
    part.replace(dest)
    print(f"Saved {dest} ({CORPUS_BYTES / 1e6:.1f} MB, SHA-256 verified)")
    return dest


def corpus_path(explicit: str | Path | None = None) -> Path:
    """The corpus to read: an explicit path (e.g. a local clone of the dictionary), else data/."""
    if explicit:
        p = Path(explicit)
        if p.is_dir():
            p = p / CORPUS_PATH_IN_REPO
        verify_corpus(p)
        return p
    return fetch_corpus()
