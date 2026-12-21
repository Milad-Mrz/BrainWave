#!/usr/bin/env python3
"""Make audio for every Luxembourgish sentence on the grammar page and its cards.

The list of sentences comes from web/grammar.js through web/grammar_cards.js
(run with node), so the page and the audio always match. A sentence that is
exactly a lod.lu headword uses the real recording; every other sentence is
spoken by the Piper Luxembourgish voice (lb_LU-femaleLOD-medium, see
make_tts_audio.py) into audio/G_<hash>.m4a.
Writes web/grammar_audio.js (window.GRAMMAR_AUDIO = {sentence: url}).
Safe to re-run after editing grammar.js: existing files are kept.

Usage:
  python3 make_grammar_audio.py --piper /path/to/piper --model /path/to/lb_LU-femaleLOD-medium.onnx
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import csv
import urllib.error

import fetch_missing_audio as lod
from make_tts_audio import APP_ROOT, AUDIO_DIR, synthesize, voice_for

sys.path.insert(0, str(APP_ROOT))
import brainwave  # noqa: E402

WEB_DIR = APP_ROOT / "web"
OUTPUT = WEB_DIR / "grammar_audio.js"
SHORT_LENGTH_SCALE = 1.3

LIST_SCRIPT = """
globalThis.window = globalThis;
require(process.argv[1] + "/grammar.js");
require(process.argv[1] + "/grammar_cards.js");
process.stdout.write(JSON.stringify(grammarAllSpeech(GRAMMAR)));
"""


def grammar_sentences() -> list[str]:
    result = subprocess.run(
        ["node", "-e", LIST_SCRIPT, str(WEB_DIR)], check=True, capture_output=True, text=True
    )
    return json.loads(result.stdout)


def bare(text: str) -> str:
    return text.strip().rstrip("?!.").strip()


def lookup_lod(sentences: list[str]) -> None:
    """Fetch real lod.lu recordings for one-word items (exact headwords only)
    and add them to extra_audio.csv, where brainwave.audio_url_for finds them."""
    words = sorted({bare(text) for text in sentences if len(text.split()) == 1})
    missing = [word for word in words if word and not brainwave.audio_url_for(word)]
    found = []
    for word in missing:
        try:
            results = lod.search(word)
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            print(f"  ! {word}: {error}", file=sys.stderr)
            continue
        exact = [r for r in results if (r.get("word_lb") or "").strip().lower() == word.lower()]
        # Grammar items are mostly pronouns and articles: prefer those entries
        # when a word has several (du: adverb DU1, pronoun DU2).
        exact.sort(key=lambda r: not str(r.get("pos") or "").startswith(("PRON", "ART")))
        result = exact[0] if exact else None
        if result and lod.entry_audio(result["article_id"]):
            found.append({
                "luxembourgish": word,
                "audio_file": f"audio/{result['article_id']}.m4a",
                "lod_id": result["article_id"],
                "lod_word": result.get("word_lb", ""),
                "spelling_differs": "",
            })
            print(f"  + {word} -> {result['article_id']}")
    if found:
        with lod.EXTRA_CSV.open("a", encoding="utf-8", newline="") as handle:
            csv.DictWriter(handle, fieldnames=list(found[0])).writerows(found)
        brainwave._audio_index = None
    print(f"lod.lu: {len(found)} of {len(missing)} one-word items have a real recording")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--piper", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--length-scale", type=float, default=1.1, help="above 1 = slower speech")
    parser.add_argument("--lookup-lod", action="store_true", help="first fetch lod.lu recordings for one-word items")
    args = parser.parse_args()

    sentences = grammar_sentences()
    if args.lookup_lod:
        lookup_lod(sentences)

    mapping: dict[str, str] = {}
    made = real = 0
    for text in sentences:
        lod_url = brainwave.audio_url_for(text) or (brainwave.audio_url_for(bare(text)) if len(text.split()) == 1 else None)
        if lod_url:
            mapping[text] = lod_url
            real += 1
            continue
        spoken, length_scale = text, args.length_scale
        if len(text.split()) <= 2:
            # Single words and pairs were unclear at normal speed (checked by
            # listening): say them slower, ending with a full stop.
            spoken = text if text[-1] in ".?!" else text + "."
            length_scale = SHORT_LENGTH_SCALE
        model, voice, length_scale = voice_for(text, args.model, length_scale)
        key = f"{voice}|{spoken}@{length_scale}"
        name = "G_" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12] + ".m4a"
        target = AUDIO_DIR / name
        if not target.is_file():
            synthesize(args.piper, model, spoken, target, length_scale)
            made += 1
        mapping[text] = f"/audio/{name}"

    OUTPUT.write_text(
        "// Made by __updates/lod_vocabulary/make_grammar_audio.py. Do not edit by hand.\n"
        "window.GRAMMAR_AUDIO = " + json.dumps(mapping, ensure_ascii=False, indent=0, sort_keys=True) + ";\n",
        encoding="utf-8",
    )
    used = {Path(url).name for url in mapping.values()}
    removed = 0
    for old in AUDIO_DIR.glob("G_*.m4a"):
        if old.name not in used:
            old.unlink()
            removed += 1
    print(f"removed {removed} unused grammar audio files")
    print(f"{len(mapping)} sentences: {real} real lod.lu recordings, {len(mapping) - real} computer voice ({made} new files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
