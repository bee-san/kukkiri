#!/usr/bin/env python3
"""
Makes the sentence audio a curriculum uses, ready for `build_apkg.py --media-dir`.

`tools/apply_i1_sentences.py` gives each vocab card a sentence and the name of its
audio. This cuts that audio from where the candidate says it is (its `Clip`): a
stretch of an episode in your library, or a clip Nadeshiko serves. Only the clips the
curriculum uses are made, and one already in the media folder is left as it is.

Clips are Opus, mono, 32 kb/s, loudness-normalised as Telly's cards are: about
15 KB for a 3-second line. Your rips are only read.

Needs ffmpeg with libopus, and ffprobe beside it.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kukkiri.jp import SOUND_RE

ENCODE = ["-vn", "-sn", "-ac", "1", "-ar", "48000", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "libopus", "-b:a", "32k", "-f", "opus"]
# An Opus file under this many bytes holds its header and no sound.
EMPTY = 2000


def japanese_track(ffprobe: str, video: str) -> int:
    """The Japanese track's place among a rip's audio tracks: by its language, else the default track, else the first."""
    out = subprocess.run(
        [ffprobe, "-v", "error", "-print_format", "json", "-show_streams", "-select_streams", "a", video],
        capture_output=True, check=True,
    )
    streams = json.loads(out.stdout).get("streams", [])
    for n, stream in enumerate(streams):
        tags = {k.lower(): str(v) for k, v in stream.get("tags", {}).items()}
        if tags.get("language", "").lower() in ("jpn", "ja", "jp", "japanese") or "japanese" in tags.get("title", "").lower() or "日本語" in tags.get("title", ""):
            return n
    return next((n for n, stream in enumerate(streams) if stream.get("disposition", {}).get("default")), 0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut the sentence audio a curriculum uses.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"))
    parser.add_argument("--sentences", type=Path, nargs="+", required=True, help="The candidate files the curriculum was made from")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg"), help="ffmpeg, when it isn't on PATH")
    parser.add_argument("--jobs", type=int, default=3, help="Clips cut at once")
    args = parser.parse_args()
    if not args.ffmpeg:
        raise SystemExit("ffmpeg isn't on PATH. Say where it is with --ffmpeg.")
    ffprobe = str(Path(args.ffmpeg).with_name(Path(args.ffmpeg).name.replace("ffmpeg", "ffprobe")))

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    used = {name for item in curriculum["items"] for name in SOUND_RE.findall(item.get("sentence_audio", ""))}
    clips: dict[str, dict] = {}
    for path in args.sentences:
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            for name in SOUND_RE.findall(row.get("SentenceAudio", "")):
                if name in used and "Clip" in row:
                    clips[name] = row["Clip"]
    # A clip already made (a hand-chosen sentence's, a recorded one) needn't be in a candidate file.
    unknown = sorted(name for name in used - clips.keys() if not (args.media_dir / name).exists())
    if unknown:
        raise SystemExit(f"{len(unknown)} audio files the curriculum uses are in none of the candidate files: {', '.join(unknown[:5])}")

    args.media_dir.mkdir(parents=True, exist_ok=True)
    todo = sorted((name for name in used if not (args.media_dir / name).exists()), key=lambda n: (clips[n].get("video", ""), clips[n].get("start", 0)))
    print(f"{len(used)} clips used, {len(todo)} to make")
    tracks: dict[str, int] = {}

    def cut(name: str) -> str | None:
        clip = clips[name]
        part = args.media_dir / f"{name}.part"
        command = [args.ffmpeg, "-nostdin", "-hide_banner", "-v", "error", "-y"]
        try:
            if "url" in clip:
                command += ["-i", clip["url"]]
            else:
                track = clip["track"]
                if track is None:
                    if clip["video"] not in tracks:
                        tracks[clip["video"]] = japanese_track(ffprobe, clip["video"])
                    track = tracks[clip["video"]]
                command += ["-ss", f"{clip['start']:.3f}", "-i", clip["video"], "-t", f"{clip['end'] - clip['start']:.3f}", "-map", f"0:a:{track}"]
            subprocess.run(command + ENCODE + [str(part)], capture_output=True, check=True)
            if part.stat().st_size < EMPTY:
                raise OSError("no audio there: the line's time is past the end of the video, so its subtitles aren't this video's")
            part.replace(args.media_dir / name)
        except (subprocess.CalledProcessError, OSError) as e:
            part.unlink(missing_ok=True)
            said = e.stderr.decode("utf-8", "replace").strip().splitlines() if isinstance(e, subprocess.CalledProcessError) and e.stderr else [str(e)]
            return f"{name} ({clip.get('show')} {clip.get('episode')}): {said[-1] if said else e}"
        return None

    failed = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for n, problem in enumerate(pool.map(cut, todo), 1):
            if problem:
                failed.append(problem)
            if n % 500 == 0:
                print(f"  {n} of {len(todo)}")
    for problem in failed:
        print("not made:", problem)
    print(f"{len(todo) - len(failed)} clips made in {args.media_dir}, {len(failed)} failed")
    if failed:
        raise SystemExit("tools/check_audio.py lists the clips that couldn't be made too: choose again with --reject")


if __name__ == "__main__":
    main()
