#!/usr/bin/env python3
"""
Listens to the sentence audio a curriculum uses, and lists the clips that aren't their sentence.

A clip is cut at its subtitle's times. Telly matches most subtitles' timing to the rip,
but a file you put beside a rip it takes as it is, and one timed to another release of
the episode can be seconds out: the clip then plays some other line. Text alone can't
tell, so this has whisper.cpp transcribe each clip and compares what it hears with the
card's sentence, both read out in kana.

Run it after `tools/sentence_audio.py`. Only clips from episodes Telly didn't time
itself are listened to, unless `--all`. What was heard is kept in `--heard`, so a clip
is listened to once. The clips that fail go in `--out`, for
`apply_i1_sentences.py --reject`, and so does one that couldn't be made because its
line's time is past the end of the video. When every clip heard from an episode
fails, so do all of that episode's other candidates.

Needs whisper.cpp (`whisper-cli`) with a multilingual model, ffmpeg, and `fugashi` and
`ipadic` as `tools/telly_candidates.py` does. Or, with `--openrouter MODEL`, a transcription
model on OpenRouter (microsoft/mai-transcribe-2) hears each clip instead of whisper.cpp,
with the key in OPENROUTER_API_KEY. It costs about $0.10 an hour of audio.
"""

from __future__ import annotations

import argparse
import base64
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import wave
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_TOOLS_DIR = str(Path(__file__).resolve().parent)
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
for _p in (_REPO_ROOT, _TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kukkiri.jp import SOUND_RE, kata_to_hira, strip_html
from telly_candidates import Reader

RATE = 16000
# Silence between clips, so whisper.cpp ends one line before it starts the next.
GAP = 1.5
# Clips to a batch: about five minutes of audio.
BATCH = 60


def main() -> None:
    parser = argparse.ArgumentParser(description="List the sentence clips whose audio isn't their sentence.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"))
    parser.add_argument("--sentences", type=Path, nargs="+", required=True, help="The candidate files the curriculum was made from")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--whisper", help="whisper.cpp's whisper-cli")
    parser.add_argument("--model", help="A multilingual whisper.cpp model (ggml-small or better)")
    parser.add_argument("--openrouter", metavar="MODEL", help="Instead of whisper.cpp, a transcription model on OpenRouter")
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg"), help="ffmpeg, when it isn't on PATH")
    parser.add_argument("--heard", type=Path, default=Path("data/i1_heard.json"), help="Where what was heard is kept")
    parser.add_argument("--out", type=Path, default=Path("data/i1_rejected.json"))
    parser.add_argument("--all", action="store_true", help="Listen to the clips of episodes Telly timed itself too")
    parser.add_argument("--threshold", type=float, default=0.4, help="A clip less like its sentence than this (0 to 1) fails")
    args = parser.parse_args()
    if not args.openrouter and not (args.whisper and args.model):
        parser.error("give --whisper and --model, or --openrouter")
    if not args.ffmpeg:
        raise SystemExit("ffmpeg isn't on PATH. Say where it is with --ffmpeg.")

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    sentences = {}
    for item in curriculum["items"]:
        for name in SOUND_RE.findall(item.get("sentence_audio", "")):
            sentences[name] = strip_html(item["sentence"])
    # Each clip's episode, and every candidate cut from each episode.
    episode_of: dict[str, str] = {}
    timed: dict[str, bool] = {}
    for path in args.sentences:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            clip = row.get("Clip", {})
            for name in SOUND_RE.findall(row.get("SentenceAudio", "")):
                if "video" in clip:
                    episode_of[name] = clip["video"]
                    timed[name] = bool(clip.get("timed"))

    heard: dict[str, dict] = json.loads(args.heard.read_text(encoding="utf-8")) if args.heard.exists() else {}
    wanted = sorted(n for n in sentences if n in episode_of and n not in heard and (args.all or not timed[n]))
    todo = [n for n in wanted if (args.media_dir / n).exists()]
    # A clip sentence_audio.py couldn't make had no audio at its line's time: that isn't its sentence either.
    for name in set(wanted) - set(todo):
        heard[name] = {"likeness": 0.0, "heard": "", "sentence": sentences[name]}
    print(f"{len(sentences)} clips used, {len(todo)} to listen to, {len(wanted) - len(todo)} that couldn't be made")

    reader = Reader()

    def kana(text: str) -> str:
        """A line as it's read aloud, without its punctuation."""
        read = "".join(t["reading"] or t["surface"] for t in reader.tokens(text))
        return re.sub(r"[^ぁ-ゖー]", "", kata_to_hira(read))

    def keep(names: list[str], said: dict[str, str]) -> None:
        for name in names:
            likeness = difflib.SequenceMatcher(None, kana(sentences[name]), kana(said[name])).ratio()
            heard[name] = {"likeness": round(likeness, 2), "heard": said[name], "sentence": sentences[name]}
        args.heard.write_text(json.dumps(heard, ensure_ascii=False, indent=0), encoding="utf-8")

    if args.openrouter:
        key = os.environ["OPENROUTER_API_KEY"]

        def transcribe(name: str) -> str:
            wav = subprocess.run(
                [args.ffmpeg, "-nostdin", "-v", "error", "-i", str(args.media_dir / name), "-ar", str(RATE), "-ac", "1", "-f", "wav", "-"],
                capture_output=True, check=True,
            ).stdout
            body = json.dumps({"model": args.openrouter, "language": "ja", "input_audio": {"data": base64.b64encode(wav).decode(), "format": "wav"}})
            request = urllib.request.Request(
                "https://openrouter.ai/api/v1/audio/transcriptions", data=body.encode(),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response).get("text") or ""

        with ThreadPoolExecutor(8) as pool:
            for at in range(0, len(todo), BATCH):
                batch = todo[at : at + BATCH]
                keep(batch, dict(zip(batch, pool.map(transcribe, batch))))
                print(f"  {min(at + BATCH, len(todo))} of {len(todo)}")
        todo = []

    with tempfile.TemporaryDirectory(prefix="kukkiri_listen_") as tmp:
        for at in range(0, len(todo), BATCH):
            batch = todo[at : at + BATCH]
            # The batch's clips end to end, a silence between them, and where each one lies.
            audio = bytearray()
            spans = []
            for name in batch:
                pcm = subprocess.run(
                    [args.ffmpeg, "-nostdin", "-v", "error", "-i", str(args.media_dir / name), "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-"],
                    capture_output=True, check=True,
                ).stdout
                spans.append((len(audio) / 2 / RATE, (len(audio) + len(pcm)) / 2 / RATE))
                audio += pcm + bytes(int(GAP * RATE) * 2)
            wav = Path(tmp) / "batch.wav"
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(bytes(audio))
            # No context carried over: each clip is another scene. Half the processors, where whisper.cpp takes 4.
            threads = str(max(4, (os.cpu_count() or 8) // 2))
            subprocess.run(
                [args.whisper, "-m", args.model, "-l", "ja", "-np", "-mc", "0", "-t", threads, "-oj", "-of", str(wav.with_suffix("")), "-f", str(wav)],
                capture_output=True, check=True,
            )
            said = defaultdict(str)
            for segment in json.loads(wav.with_suffix(".json").read_text(encoding="utf-8"))["transcription"]:
                middle = (segment["offsets"]["from"] + segment["offsets"]["to"]) / 2000
                for name, (start, end) in zip(batch, spans):
                    if start - GAP / 2 <= middle < end + GAP / 2:
                        said[name] += segment["text"].strip()
            keep(batch, said)
            print(f"  {min(at + BATCH, len(todo))} of {len(todo)}")

    # An episode whose clips all fail is out of time throughout; one with a clip that passes has only that clip against it.
    passed, failed = defaultdict(int), defaultdict(list)
    for name, result in heard.items():
        if name in episode_of:
            if result["likeness"] >= args.threshold:
                passed[episode_of[name]] += 1
            else:
                failed[episode_of[name]].append(name)
    out_of_time = {episode for episode in failed if not passed[episode]}
    rejected = {name for names in failed.values() for name in names} | {name for name, episode in episode_of.items() if episode in out_of_time}
    args.out.write_text(json.dumps(sorted(rejected), indent=0), encoding="utf-8")
    listened = sum(1 for name in heard if name in episode_of)
    print(f"{listened} clips heard so far: {sum(len(v) for v in failed.values())} aren't their sentence, {len(out_of_time)} episodes are out of time")
    print(f"Wrote {len(rejected)} audio names to keep off cards to {args.out}")


if __name__ == "__main__":
    main()
