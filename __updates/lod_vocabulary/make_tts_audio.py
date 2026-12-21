#!/usr/bin/env python3
"""Make computer-voice (TTS) audio for cards that have no lod.lu recording.

Every phrase card (two or more words) and every single word without a real
lod.lu recording gets one file, spoken by a Piper Luxembourgish voice
(lb_LU-femaleLOD-medium, trained on lod.lu recordings, from
huggingface.co/mbarnig/lb_rhasspy_piper_tts, CC BY 4.0; it was the clearest of
the Luxembourgish Piper voices in a blind listening test). Files go to
audio/TTS_<hash>.m4a and are listed in
tts_audio.csv. Safe to re-run: existing files are kept.

Usage:
  python3 make_tts_audio.py --piper /path/to/piper --model /path/to/lb_LU-femaleLOD-medium.onnx [cards.csv]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_ROOT = HERE.parents[1]
DEFAULT_CARDS = APP_ROOT / "data" / "luxembourgish_sproochentest_vocab.csv"
AUDIO_DIR = HERE / "audio"
TTS_CSV = HERE / "tts_audio.csv"

# Text to speak when the card text is not read as written.
SPOKEN = {
    "W.e.g.": "wann ech gelift",
    "Wittmann / Wittfra": "Wittmann, Wittfra",
    # A full stop and slower speech made these clear (checked by listening).
    "eemol d'Woch": "Eemol d'Woch.",
    "bloe": "bloe.",
}

# Slower speech for clips that were unclear at the normal speed.
LENGTH_SCALE = {
    "Eemol d'Woch.": 1.25,
    "bloe.": 1.3,
}

VOICES_DIR = HERE / "voices"
# Clips that another voice says more clearly (chosen by a blind listening
# test): {card or sentence text: {"voice": model name, "length_scale": n}}.
OVERRIDES_JSON = HERE / "voice_overrides.json"

sys.path.insert(0, str(APP_ROOT))
import brainwave  # noqa: E402


def voice_for(text: str, model: str, length_scale: float) -> tuple[str, str, float]:
    """(model path, voice name, length scale) to use for one text."""
    overrides = json.loads(OVERRIDES_JSON.read_text(encoding="utf-8")) if OVERRIDES_JSON.is_file() else {}
    choice = overrides.get(text)
    if choice:
        model = str(VOICES_DIR / f"{choice['voice']}.onnx")
        length_scale = float(choice.get("length_scale", length_scale))
    return model, Path(model).name.removesuffix(".onnx"), length_scale


def needs_tts(text: str) -> bool:
    """Single words and phrases with no lod.lu recording of their own."""
    return brainwave.audio_url_for(text) is None


def synthesize(piper: str, model: str, text: str, target: Path, length_scale: float) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "out.wav"
        subprocess.run(
            [piper, "-m", model, "-f", str(wav), "--length-scale", str(length_scale)],
            input=text.encode("utf-8"), check=True, capture_output=True,
        )
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "64k", str(target)],
            check=True,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cards", nargs="?", default=str(DEFAULT_CARDS))
    parser.add_argument("--piper", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--length-scale", type=float, default=1.1, help="above 1 = slower speech")
    args = parser.parse_args()

    with open(args.cards, encoding="utf-8", newline="") as handle:
        texts = sorted({row["luxembourgish"].strip() for row in csv.DictReader(handle) if row.get("luxembourgish")})

    rows = []
    for text in texts:
        if not needs_tts(text):
            continue
        spoken = SPOKEN.get(text, text)
        model, voice, length_scale = voice_for(text, args.model, LENGTH_SCALE.get(spoken, args.length_scale))
        # The voice is part of the name, so changing the voice makes new files.
        key = f"{voice}|{spoken}@{length_scale}"
        name = "TTS_" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12] + ".m4a"
        target = AUDIO_DIR / name
        if not target.is_file():
            synthesize(args.piper, model, spoken, target, length_scale)
            print(f"  + {text}")
        rows.append({"luxembourgish": text, "audio_file": f"audio/{name}", "spoken_text": spoken, "voice": f"piper {voice}"})

    used = {Path(row["audio_file"]).name for row in rows}
    for old in AUDIO_DIR.glob("TTS_*.m4a"):
        if old.name not in used:
            old.unlink()

    with TTS_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["luxembourgish", "audio_file", "spoken_text", "voice"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} cards use computer-voice audio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
