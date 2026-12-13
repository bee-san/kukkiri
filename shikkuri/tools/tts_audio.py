#!/usr/bin/env python3
"""Record every card sentence that has no recording yet, with ElevenLabs.

The voice is sent each sentence's furigana in kana, never its kanji, so it can't choose another
reading. Kana doesn't show pitch accent, so listen to a few. A recording already in --media-dir
isn't made (or paid for) again. The key is read from ELEVENLABS_API_KEY, which can be in the
Kukkiri folder's `.env`. Then build with `python build.py build --audio data/audio`.

Needs `elevenlabs` and `python-dotenv`.

    python tools/tts_audio.py [--media-dir data/audio] [--dry-run] [--limit N] [--jobs 3]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shikkuri import CONTENT_DIR, LOCAL_CONTENT_DIR  # noqa: E402
from shikkuri.audio import MODEL, VOICE, audio_name, spoken_sentences  # noqa: E402
from shikkuri.content import load_content  # noqa: E402
from shikkuri.corpus import load_corpus  # noqa: E402
from shikkuri.furigana import load_readings  # noqa: E402
from shikkuri.render import Sentences  # noqa: E402
from shikkuri.source import corpus_path  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--media-dir", type=Path, default=ROOT / "data" / "audio")
    ap.add_argument("--voice", default=VOICE, help="An ElevenLabs voice ID")
    ap.add_argument("--personal", action="store_true", help="Also record sentences from local/")
    ap.add_argument("--dry-run", action="store_true", help="Only count what would be made")
    ap.add_argument("--limit", type=int, default=0, help="Make at most this many (a test run)")
    ap.add_argument("--jobs", type=int, default=3, help="Recordings made at once (ElevenLabs plans cap this; 3 on most)")
    args = ap.parse_args()

    dirs = [CONTENT_DIR, LOCAL_CONTENT_DIR] if args.personal else [CONTENT_DIR]
    content = load_content(*dirs)
    readings = load_readings(CONTENT_DIR / "readings.json")
    if args.personal:
        readings = {**load_readings(LOCAL_CONTENT_DIR / "readings.json"), **readings}
    sents = Sentences(load_corpus(corpus_path()), readings)
    todo = {}
    for spoken in spoken_sentences(content, sents, public=not args.personal).values():
        path = args.media_dir / audio_name(spoken, args.voice)
        if not path.exists():
            todo[path] = spoken
    chars = sum(len(t) for t in todo.values())
    print(f"{len(todo)} recordings to make ({chars} characters)")
    if args.dry_run or not todo:
        return

    from dotenv import load_dotenv

    load_dotenv(ROOT.parent / ".env")
    import time

    from elevenlabs import ElevenLabs
    from elevenlabs.core.api_error import ApiError

    client = ElevenLabs()
    args.media_dir.mkdir(parents=True, exist_ok=True)
    items = list(todo.items())[: args.limit] if args.limit else list(todo.items())

    def record(job):
        path, spoken = job
        for attempt in range(6):
            try:
                audio = b"".join(client.text_to_speech.convert(
                    text=spoken, voice_id=args.voice, model_id=MODEL, language_code="ja", output_format="mp3_44100_64",
                ))
                break
            except ApiError as err:
                # A plan caps how many recordings run at once: wait and try again.
                if err.status_code != 429 or attempt == 5:
                    raise
                time.sleep(2 ** attempt)
        # Renamed once it's whole, so a recording that was cut off is made again next time.
        part = path.with_suffix(".part")
        part.write_bytes(audio)
        part.rename(path)
        return f"made {path.name}  {spoken}"

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for line in pool.map(record, items):
            print(line, flush=True)


if __name__ == "__main__":
    main()
