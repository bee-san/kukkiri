"""Shikkuri (しっくり): a Japanese grammar deck for Anki, built on Bee's Ultimate Grammar Dictionary."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
LOCAL_CONTENT_DIR = ROOT / "local"
DATA_DIR = ROOT / "data"
BUILD_DIR = ROOT / "build"
DIST_DIR = ROOT / "dist"
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
