#!/usr/bin/env python3
"""Make audio for every Luxembourgish sentence on the grammar page, its cards and "My answers".

The list of sentences comes from web/grammar.js through web/grammar_cards.js
(run with node), so the page and the audio always match. A sentence that is
exactly a lod.lu headword uses the real recording; every other sentence is
spoken by the Piper Luxembourgish voice (lb_LU-femaleLOD-medium, see
make_tts_audio.py) into audio/G_<hash>.m4a.

Every sentence also gets a slow version (the blue speaker icon): a real
lod.lu recording is slowed down with ffmpeg (same speaker); any other sentence
is spoken slowly by femaleLOD, the voice trained on lod.lu recordings (or by
the voice chosen in voice_overrides.json for the texts femaleLOD says badly).

Writes web/grammar_audio.js (window.GRAMMAR_AUDIO and GRAMMAR_AUDIO_SLOW =
{sentence: url}) and, for the personal answers (web/my_answers.js, or the
example file), web/my_answers_audio.js (window.MY_ANSWERS_AUDIO). Files:
G_ / GS_ (grammar normal / slow), P_ / PS_ (answers normal / slow).
Safe to re-run after editing grammar.js or my_answers.js: existing files are kept.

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
from make_tts_audio import APP_ROOT, AUDIO_DIR, OVERRIDES_JSON, VOICES_DIR, synthesize, voice_for

sys.path.insert(0, str(APP_ROOT))
import brainwave  # noqa: E402

WEB_DIR = APP_ROOT / "web"
OUTPUT = WEB_DIR / "grammar_audio.js"
ANSWERS_OUTPUT = WEB_DIR / "my_answers_audio.js"
SHORT_LENGTH_SCALE = 1.3
# Slow versions: Piper length scale for sentences / for one or two words, and
# the speed factor for slowed-down lod.lu recordings.
SLOW_LENGTH_SCALE = 1.6
SLOW_SHORT_LENGTH_SCALE = 1.8
SLOW_TEMPO = 0.75

LIST_SCRIPT = """
globalThis.window = globalThis;
const fs = require("fs");
const web = process.argv[1];
require(web + "/grammar.js");
require(web + "/grammar_cards.js");
if (fs.existsSync(web + "/my_answers.js")) require(web + "/my_answers.js");
require(web + "/my_answers.example.js");
process.stdout.write(JSON.stringify({grammar: grammarAllSpeech(GRAMMAR), answers: myAnswersSpeech(MY_ANSWERS)}));
"""


def all_sentences() -> dict[str, list[str]]:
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


# The voice reads digits badly ("2019" came out as "zweedausendnéng"): spell
# out years and similar items in the spoken text only (the page keeps digits).
SAY_AS = {
    "2019": "zweedausendnonzéng",
    "2021": "zweedausendeenanzwanzeg",
    "2025": "zweedausendfënnefanzwanzeg",
    "3D-Drécker": "Dräi-D-Drécker",
}


def say_as(text: str) -> str:
    for written, spoken in SAY_AS.items():
        text = text.replace(written, spoken)
    return text


def lod_url_for(text: str) -> str | None:
    return brainwave.audio_url_for(text) or (brainwave.audio_url_for(bare(text)) if len(text.split()) == 1 else None)


def slow_choice(text: str) -> dict:
    """slow_voice / slow_from_normal for a text, from voice_overrides.json."""
    overrides = json.loads(OVERRIDES_JSON.read_text(encoding="utf-8")) if OVERRIDES_JSON.is_file() else {}
    return overrides.get(text) or {}


def clip_name(prefix: str, key: str) -> str:
    return prefix + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12] + ".m4a"


class Maker:
    def __init__(self, piper: str, model: str, length_scale: float):
        self.piper, self.model, self.length_scale = piper, model, length_scale
        self.made = 0

    def normal(self, text: str, prefix: str) -> tuple[str, bool]:
        """(url, is a real recording) for the normal speed."""
        lod_url = lod_url_for(text)
        if lod_url:
            return lod_url, True
        spoken, length_scale = say_as(text), self.length_scale
        if len(text.split()) <= 2:
            # Single words and pairs were unclear at normal speed (checked by
            # listening): say them slower, ending with a full stop.
            spoken = spoken if spoken[-1] in ".?!" else spoken + "."
            length_scale = SHORT_LENGTH_SCALE
        model, voice, length_scale = voice_for(text, self.model, length_scale)
        name = clip_name(prefix, f"{voice}|{spoken}@{length_scale}")
        self._tts(model, spoken, name, length_scale)
        return f"/audio/{name}", False

    def slow(self, text: str, prefix: str) -> str:
        choice = slow_choice(text)
        lod_url = lod_url_for(text)
        if lod_url or choice.get("slow_from_normal"):
            # Slow down the real recording (or the checked normal clip, for the
            # few texts no voice says clearly when slow).
            source = AUDIO_DIR / Path(lod_url or self.normal(text, prefix.replace("S_", "_"))[0]).name
            name = clip_name(prefix, f"{source.name}@tempo{SLOW_TEMPO}")
            target = AUDIO_DIR / name
            if not target.is_file():
                subprocess.run(
                    ["ffmpeg", "-loglevel", "error", "-y", "-i", str(source), "-filter:a", f"atempo={SLOW_TEMPO}",
                     "-c:a", "aac", "-b:a", "64k", str(target)],
                    check=True,
                )
                self.made += 1
            return f"/audio/{name}"
        spoken, length_scale = say_as(text), SLOW_LENGTH_SCALE
        if len(text.split()) <= 2:
            spoken = spoken if spoken[-1] in ".?!" else spoken + "."
            length_scale = SLOW_SHORT_LENGTH_SCALE
        # femaleLOD (the voice nearest to the lod.lu speakers), except for the
        # texts in voice_overrides.json, which another voice says more clearly.
        model, voice, _ = voice_for(text, self.model, length_scale)
        if choice.get("slow_voice"):
            # A different voice won the listening check for the slow version.
            voice = choice["slow_voice"]
            model = str(VOICES_DIR / f"{voice}.onnx")
        name = clip_name(prefix, f"{voice}|{spoken}@{length_scale}")
        self._tts(model, spoken, name, length_scale)
        return f"/audio/{name}"

    def _tts(self, model: str, spoken: str, name: str, length_scale: float) -> None:
        target = AUDIO_DIR / name
        if not target.is_file():
            synthesize(self.piper, model, spoken, target, length_scale)
            self.made += 1


def remove_unused(prefix: str, used: set[str]) -> int:
    removed = 0
    for old in AUDIO_DIR.glob(f"{prefix}*.m4a"):
        if old.name not in used:
            old.unlink()
            removed += 1
    return removed


def as_js(name: str, value: dict) -> str:
    return f"window.{name} = " + json.dumps(value, ensure_ascii=False, indent=0, sort_keys=True) + ";\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--piper", required=True)
    parser.add_argument("--model", required=True, help="the femaleLOD voice (.onnx)")
    parser.add_argument("--length-scale", type=float, default=1.1, help="above 1 = slower speech")
    parser.add_argument("--lookup-lod", action="store_true", help="first fetch lod.lu recordings for one-word grammar items")
    args = parser.parse_args()

    sentences = all_sentences()
    if args.lookup_lod:
        # Grammar items only: the personal answers never leave this computer.
        lookup_lod(sentences["grammar"])

    maker = Maker(args.piper, args.model, args.length_scale)
    normal: dict[str, str] = {}
    slow: dict[str, str] = {}
    real = 0
    for text in sentences["grammar"]:
        normal[text], is_real = maker.normal(text, "G_")
        real += is_real
        slow[text] = maker.slow(text, "GS_")
    OUTPUT.write_text(
        "// Made by __updates/lod_vocabulary/make_grammar_audio.py. Do not edit by hand.\n"
        + as_js("GRAMMAR_AUDIO", normal) + as_js("GRAMMAR_AUDIO_SLOW", slow),
        encoding="utf-8",
    )

    answers = {"normal": {}, "slow": {}}
    for text in sentences["answers"]:
        answers["normal"][text], _ = maker.normal(text, "P_")
        answers["slow"][text] = maker.slow(text, "PS_")
    ANSWERS_OUTPUT.write_text(
        "// Made by __updates/lod_vocabulary/make_grammar_audio.py. Personal: not in git.\n"
        + as_js("MY_ANSWERS_AUDIO", answers),
        encoding="utf-8",
    )

    removed = 0
    for prefix, urls in (("G_", normal), ("GS_", slow), ("P_", answers["normal"]), ("PS_", answers["slow"])):
        removed += remove_unused(prefix, {Path(url).name for url in urls.values()})
    print(f"removed {removed} unused audio files, made {maker.made} new files")
    print(f"grammar: {len(normal)} sentences ({real} real lod.lu recordings), all with a slow version")
    print(f"my answers: {len(answers['normal'])} sentences, all with a slow version")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
