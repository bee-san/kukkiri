#!/usr/bin/env python3
"""Fetch open-source Japanese vocab & frequency datasets into ./data/."""

import json
import os
import sys
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "kani-wk-deck-builder/1.0 (+https://github.com/bee-san/kani)",
    "Accept": "application/vnd.github+json",
}


def fetch_json(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_file(url: str, dest: Path, max_mb: int = 80) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[skip] {dest.name} already exists ({dest.stat().st_size / 1e6:.2f} MB)")
        return True
    print(f"[get]  {url} -> {dest.name}")
    req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
    with urllib.request.urlopen(req, timeout=120) as resp:
        cl = resp.headers.get("Content-Length")
        if cl and int(cl) > max_mb * 1024 * 1024:
            print(f"[warn] {dest.name} is {int(cl)/1e6:.1f} MB > {max_mb} MB limit, skipping")
            return False
        tmp = dest.with_suffix(dest.suffix + ".part")
        total = 0
        with open(tmp, "wb") as f:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_mb * 1024 * 1024:
                    tmp.unlink(missing_ok=True)
                    print(f"[warn] {dest.name} exceeded {max_mb} MB, aborted")
                    return False
                f.write(chunk)
        tmp.replace(dest)
        print(f"[done] {dest.name} ({total / 1e6:.2f} MB)")
        return True


def fetch_jmdict():
    dest = DATA_DIR / "JMdict_e.gz"
    if dest.exists() and dest.stat().st_size > 1_000_000:
        print(f"[skip] {dest.name} already exists")
        return
    urls = [
        "https://www.edrdg.org/pub/Nihongo/JMdict_e.gz",
        "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz",
    ]
    for u in urls:
        try:
            if download_file(u, dest, max_mb=30):
                return
        except Exception as e:
            print(f"[warn] JMdict from {u} failed: {e}")
    # Fallback: scriptin/jmdict-simplified latest release
    try:
        rel = fetch_json("https://api.github.com/repos/scriptin/jmdict-simplified/releases/latest")
        for asset in rel.get("assets", []):
            name = asset["name"]
            if name.startswith("jmdict-eng-") and "common" not in name and name.endswith(".json.tgz"):
                download_file(asset["browser_download_url"], DATA_DIR / name, max_mb=40)
                return
    except Exception as e:
        print(f"[err] jmdict-simplified fallback failed: {e}")


def fetch_manabi():
    dest = DATA_DIR / "manabi.csv"
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"[skip] {dest.name} already exists")
        return
    try:
        items = fetch_json("https://api.github.com/repos/fafner8/Manabi/contents")
        csvs = [x for x in items if x.get("name", "").lower().endswith(".csv")]
        if csvs:
            # pick newest-looking CSV
            csvs.sort(key=lambda x: x["name"])
            download_file(csvs[-1]["download_url"], dest, max_mb=20)
            return
        print("[warn] No CSV found at root of fafner8/Manabi:", [x["name"] for x in items])
    except Exception as e:
        print(f"[err] Manabi fetch failed: {e}")


def fetch_jpdb_freq():
    dest = DATA_DIR / "jpdb_freq.zip"
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"[skip] {dest.name} already exists")
        return
    try:
        rel = fetch_json("https://api.github.com/repos/MarvNC/jpdb-freq-list/releases/latest")
        assets = rel.get("assets", [])
        # Prefer standard JPDB v2.2 freq zip (non-kana-only if possible)
        chosen = None
        for a in assets:
            n = a["name"].lower()
            if n.endswith(".zip") and "kana" not in n:
                chosen = a
                break
        if not chosen:
            for a in assets:
                if a["name"].lower().endswith(".zip"):
                    chosen = a
                    break
        if chosen:
            download_file(chosen["browser_download_url"], dest, max_mb=30)
            return
        print("[warn] No zip asset found in MarvNC/jpdb-freq-list:", [a["name"] for a in assets])
    except Exception as e:
        print(f"[err] JPDB freq fetch failed: {e}")


def fetch_kaishi():
    # Try to find a lightweight word list in donkuri/kaishi (tree or release without huge media)
    try:
        tree = fetch_json("https://api.github.com/repos/donkuri/kaishi/git/trees/main?recursive=1")
        paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
        (DATA_DIR / "kaishi_tree.json").write_text(json.dumps(paths, indent=2), encoding="utf-8")
        # Look for csv/tsv/txt/json deck data
        for p in paths:
            low = p.lower()
            if any(low.endswith(ext) for ext in (".csv", ".tsv", ".json")) and "kaishi" in low:
                url = f"https://raw.githubusercontent.com/donkuri/kaishi/main/{p}"
                download_file(url, DATA_DIR / ("kaishi_" + Path(p).name), max_mb=20)
        # Also check releases metadata
        rel = fetch_json("https://api.github.com/repos/donkuri/kaishi/releases/latest")
        assets = [(a["name"], a["size"], a["browser_download_url"]) for a in rel.get("assets", [])]
        (DATA_DIR / "kaishi_release.json").write_text(json.dumps(assets, indent=2), encoding="utf-8")
        for name, size, url in assets:
            low = name.lower()
            if (low.endswith(".txt") or low.endswith(".csv") or low.endswith(".tsv") or ("no" in low and "media" in low)) and size < 20_000_000:
                download_file(url, DATA_DIR / ("kaishi_" + name), max_mb=20)
    except Exception as e:
        print(f"[warn] Kaishi inspect/fetch failed: {e}")


def fetch_grammar_dict():
    dest = DATA_DIR / "grammar_search_en.json"
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"[skip] {dest.name} already exists")
        return
    url = "https://bee-san.github.io/bees-ultimate-grammar-dictionary/en/search.json"
    try:
        download_file(url, dest, max_mb=30)
    except Exception as e:
        print(f"[warn] Bee's Ultimate Grammar Dictionary fetch failed: {e}")


def fetch_jiten_freq():
    """Fetch Jiten.moe Global word frequency list (CC BY-SA 4.0) for Yomitan/CSV."""
    dest = DATA_DIR / "jiten_freq_global.zip"
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"[skip] {dest.name} already exists")
        return
    url = "https://api.jiten.moe/api/frequency-list/download?downloadType=yomitan"
    try:
        download_file(url, dest, max_mb=40)
    except Exception as e:
        print(f"[warn] Jiten global frequency fetch failed: {e}")


def fetch_kanjium_pitch():
    """Fetch Kanjium open-source pitch accent dictionary (CC BY-SA 4.0)."""
    dest = DATA_DIR / "kanjium_accents.txt"
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"[skip] {dest.name} already exists")
        return
    url = "https://raw.githubusercontent.com/mifunetoshiro/kanjium/master/data/source_files/raw/accents.txt"
    try:
        download_file(url, dest, max_mb=20)
    except Exception as e:
        print(f"[warn] Kanjium pitch accent fetch failed: {e}")


def main():
    fetch_jmdict()
    fetch_manabi()
    fetch_jpdb_freq()
    fetch_jiten_freq()
    fetch_kanjium_pitch()
    fetch_kaishi()
    fetch_grammar_dict()
    print("\n=== Downloaded data directory ===")
    for p in sorted(DATA_DIR.iterdir()):
        print(f"  {p.name:40s} {p.stat().st_size / 1e6:7.2f} MB")


if __name__ == "__main__":
    main()
