#!/usr/bin/env python3
"""
Sets every word recording a curriculum uses to the same volume.

The recordings come from several places, some much louder than others. Each is copied
into `--media-dir` at the same loudness while it's speaking, and the curriculum names
the copy. The recordings themselves are left as they were, so what ElevenLabs made is
never paid for again. Run it after `tools/word_audio.py` and `tools/tts_audio.py`.

Needs ffmpeg and `numpy`.
"""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kukkiri.jp import SOUND_RE

RATE = 48000
# 10 ms.
FRAME = RATE // 100
# In dB below full scale: matches anime/TTS sentence loudness (~-16.5 LUFS) with true-peak guard.
LEVEL, PEAK = -14.8, -1.0
LEGACY_LEVELS = (-20.0,)
EVENED = "kukkiri_even_"


def gain_for_pcm(pcm: bytes) -> tuple[float, float]:
    """
    Return (desired_gain_db, peak_headroom_db) for 16/32-bit float mono PCM at RATE.
    Only speech frames (within 30 dB of the 98th percentile frame power) are measured,
    since isolated words are too short for loudnorm and leading/trailing silence would skew RMS.
    """
    a = array.array("f")
    a.frombytes(pcm)
    nframes = len(a) // FRAME
    if nframes == 0:
        return 0.0, 0.0
    powers: list[float] = []
    mx = 1e-9
    for i in range(nframes):
        s = 0.0
        base = i * FRAME
        for j in range(base, base + FRAME):
            v = a[j]
            av = -v if v < 0 else v
            if av > mx:
                mx = av
            s += v * v
        powers.append(s / FRAME)
    sp = sorted(powers)
    p98 = sp[min(len(sp) - 1, int(len(sp) * 0.98))]
    thresh = p98 / 1000.0
    speech = [p for p in powers if p > thresh]
    if not speech:
        return 0.0, 0.0
    level = 10.0 * math.log10(sum(speech) / len(speech))
    peak = 20.0 * math.log10(mx)
    return float(LEVEL - level), float(PEAK - peak)


def gain_for(audio) -> float:
    """Backward-compatible wrapper returning capped linear gain in dB."""
    pcm = audio.astype("float32").tobytes() if hasattr(audio, "astype") else bytes(audio)
    desired, headroom = gain_for_pcm(pcm)
    return float(min(desired, headroom))


def _invert_legacy_even(media_dir: Path) -> dict[str, str]:
    """Map legacy `kukkiri_even_<sha1>.opus` names back to untouched original source files."""
    inv: dict[str, str] = {}
    for fp in media_dir.iterdir():
        if not fp.is_file() or fp.name.startswith(EVENED):
            continue
        for old_lvl in LEGACY_LEVELS:
            h = hashlib.sha1(f"{fp.name}|{old_lvl}|{PEAK}".encode()).hexdigest()[:12]
            inv[f"{EVENED}{h}.opus"] = fp.name
    return inv


def main() -> None:
    parser = argparse.ArgumentParser(description="Set every word recording a curriculum uses to the same volume.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg"), help="ffmpeg, when it isn't on PATH")
    parser.add_argument("--re-even", action="store_true", help="Re-normalize legacy kukkiri_even_* files from untouched originals")
    args = parser.parse_args()
    if not args.ffmpeg:
        raise SystemExit("ffmpeg isn't on PATH. Say where it is with --ffmpeg.")

    def even(name: str) -> str:
        """Makes the evened copy of a recording, unless it's there, and returns its name."""
        new = f"{EVENED}{hashlib.sha1(f'{name}|{LEVEL}|{PEAK}'.encode()).hexdigest()[:12]}.opus"
        path = args.media_dir / new
        if not path.exists():
            read = [args.ffmpeg, "-nostdin", "-v", "error", "-y", "-i", str(args.media_dir / name)]
            pcm = subprocess.run([*read, "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-"], capture_output=True, check=True).stdout
            desired, headroom = gain_for_pcm(pcm)
            # Allow up to +4 dB above raw peak headroom with a transparent -1 dB soft limiter so transient spikes don't make speech quiet.
            eff_gain = min(desired, headroom + 4.0)
            if eff_gain > headroom + 0.1:
                af = f"volume={eff_gain:.2f}dB,alimiter=limit=0.891:attack=3:release=40:level=false"
            else:
                af = f"volume={eff_gain:.2f}dB"
            part = path.with_suffix(".part")
            subprocess.run(
                [*read, "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-af", af, "-c:a", "libopus", "-b:a", "48k", "-f", "opus", str(part)],
                capture_output=True, check=True,
            )
            part.replace(path)
        return new

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    items = [x for x in curriculum["items"] if SOUND_RE.search(x.get("expression_audio", ""))]
    inv = _invert_legacy_even(args.media_dir) if args.re_even else {}
    names = {SOUND_RE.search(x["expression_audio"])[1] for x in items}
    src_for: dict[str, str] = {}
    for name in names:
        if not name.startswith(EVENED):
            src_for[name] = name
        elif args.re_even and name in inv:
            src_for[name] = inv[name]
    unique_srcs = sorted(set(src_for.values()))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        evened_src = dict(zip(unique_srcs, pool.map(even, unique_srcs)))
    remap = {old: evened_src[src] for old, src in src_for.items()}
    for item in items:
        name = SOUND_RE.search(item["expression_audio"])[1]
        item["expression_audio"] = f"[sound:{remap.get(name, name)}]"
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{len(names)} recordings: {len(unique_srcs)} set to {LEVEL} dB, {len(names) - len(src_for)} left unchanged")


if __name__ == "__main__":
    main()
