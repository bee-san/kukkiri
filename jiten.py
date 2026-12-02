"""Jiten.moe's global word frequency list (compatibility re-export from `kukkiri.jiten`)."""

from __future__ import annotations

from kukkiri.jiten import load_jiten
from kukkiri.jp import kata_to_hira
from kukkiri.paths import JITEN_CSV

__all__ = ["JITEN_CSV", "kata_to_hira", "load_jiten"]
