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
import hashlib
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from sentence_audio import SOUND_RE

RATE = 48000
# 10 ms.
FRAME = RATE // 100
# In dB below full scale: how loud speech is made, and the loudest any moment may get.
LEVEL, PEAK = -20.0, -1.0
EVENED = "kukkiri_even_"


def gain_for(audio: np.ndarray) -> float:
    """
    How many dB louder to make a recording. Only its speech is measured (what's within
    30 dB of its loudest), since words are too short for ffmpeg's loudnorm, and the
    quiet around them would count.
    """
    frames = audio[: len(audio) // FRAME * FRAME].reshape(-1, FRAME)
    power = (frames.astype(np.float64) ** 2).mean(axis=1)
    speech = power[power > np.percentile(power, 98) / 1000]
    level = 10 * np.log10(speech.mean())
    peak = 20 * np.log10(np.abs(audio).max())
    return float(min(LEVEL - level, PEAK - peak))


def main() -> None:
    parser = argparse.ArgumentParser(description="Set every word recording a curriculum uses to the same volume.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg"), help="ffmpeg, when it isn't on PATH")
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
            gain = gain_for(np.frombuffer(pcm, np.float32))
            part = path.with_suffix(".part")
            subprocess.run(
                [*read, "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-af", f"volume={gain:.2f}dB", "-c:a", "libopus", "-b:a", "48k", "-f", "opus", str(part)],
                capture_output=True, check=True,
            )
            part.replace(path)
        return new

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    items = [x for x in curriculum["items"] if SOUND_RE.search(x.get("expression_audio", ""))]
    names = {SOUND_RE.search(x["expression_audio"])[1] for x in items}
    todo = sorted(name for name in names if not name.startswith(EVENED))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        evened = dict(zip(todo, pool.map(even, todo)))
    for item in items:
        name = SOUND_RE.search(item["expression_audio"])[1]
        item["expression_audio"] = f"[sound:{evened.get(name, name)}]"
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{len(names)} recordings: {len(todo)} set to the same volume, {len(names) - len(todo)} already were")


if __name__ == "__main__":
    main()
