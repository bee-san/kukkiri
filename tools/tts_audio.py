#!/usr/bin/env python3
"""
Gives each vocab word that has no recording one made by ElevenLabs.

Run it after `tools/word_audio.py`, so that only words the local recordings don't cover
are made. ElevenLabs is sent the card's reading in kana, never its kanji, so it can't
pick another reading. Kana doesn't show pitch accent, so the pitch can still be wrong.

Each recording is kept in `--media-dir`, and one that's already there isn't made (or
paid for) again. Your API key is read from ELEVENLABS_API_KEY, which can be in `.env`.

Needs `elevenlabs` and `python-dotenv`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

# The key has to be in the environment before the SDK is imported.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from elevenlabs import ElevenLabs

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from kukkiri.stats import count_fields  # noqa: E402

MODEL = "eleven_v4"
# Saori, a Japanese woman who narrates in standard Japanese. She's in ElevenLabs' Voice
# Library, whose voices need a paid plan to be used from here.
VOICE = "ozfS3gQtjFX3kQyJ12dX"


def main() -> None:
    parser = argparse.ArgumentParser(description="Make the word audio no local recording covers, with ElevenLabs.")
    parser.add_argument("--curriculum", type=Path, default=Path("build/curriculum_i1.json"), help="Updated in place")
    parser.add_argument("--media-dir", type=Path, default=Path("data/media"))
    parser.add_argument("--voice", default=VOICE, help="The ID of an ElevenLabs voice")
    args = parser.parse_args()

    curriculum = json.loads(args.curriculum.read_text(encoding="utf-8"))
    args.media_dir.mkdir(parents=True, exist_ok=True)
    words = [x for x in curriculum["items"] if x["kind"] == "vocab" and not x.get("expression_audio")]
    client = ElevenLabs()
    made = characters = 0
    for item in words:
        reading = item["primary_reading"]
        name = f"kukkiri_tts_{hashlib.sha1(f'{MODEL}|{args.voice}|{reading}'.encode()).hexdigest()[:12]}.mp3"
        path = args.media_dir / name
        if not path.exists():
            audio = client.text_to_speech.convert(
                text=reading,
                voice_id=args.voice,
                model_id=MODEL,
                language_code="ja",
                output_format="mp3_44100_64",
            )
            # Renamed once it's whole, so a recording that was cut off is made again.
            part = path.with_suffix(".part")
            part.write_bytes(b"".join(audio))
            part.replace(path)
            made += 1
            characters += len(reading)
            print(f"  {item['expr']} ({reading})")
        item["expression_audio"] = f"[sound:{name}]"
    count_fields(curriculum)
    args.curriculum.write_text(json.dumps(curriculum, ensure_ascii=False), encoding="utf-8")
    print(f"{len(words)} words had no recording: made {made} ({characters} characters), {len(words) - made} already made")


if __name__ == "__main__":
    main()
