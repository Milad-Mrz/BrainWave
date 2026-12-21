#!/usr/bin/env python3
"""Download lod.lu recordings for study cards (and the words of phrase cards)
that have no audio yet.

For every word in the card list that BrainWave cannot find in
lod_vocabulary.csv or extra_audio.csv, search lod.lu, take the matching
headword (exact match, or the entry lod.lu gives for a known misspelling),
download its recording to audio/, and add a row to extra_audio.csv.
Words with no match are listed in no_audio.csv. Safe to re-run.

Usage: python3 fetch_missing_audio.py [cards.csv]
"""

from __future__ import annotations

import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_ROOT = HERE.parents[1]
DEFAULT_CARDS = APP_ROOT / "data" / "luxembourgish_sproochentest_vocab.csv"
AUDIO_DIR = HERE / "audio"
RAW_DIR = HERE / "raw"
EXTRA_CSV = HERE / "extra_audio.csv"
NO_AUDIO_CSV = HERE / "no_audio.csv"

SEARCH = "https://lod.lu/api/lb/search?query={query}&lang=lb&_app_name=LOD"
ENTRY = "https://lod.lu/api/lb/entry/{article_id}?_app_name=LOD"
USER_AGENT = "BrainWave-vocab-study/1.0"
PAUSE_SECONDS = 0.4

sys.path.insert(0, str(APP_ROOT))
import brainwave  # noqa: E402


def fetch(url: str, retries: int = 3) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("unreachable")


def search(word: str) -> list[dict]:
    time.sleep(PAUSE_SECONDS)
    payload = json.loads(fetch(SEARCH.format(query=urllib.parse.quote(word))))
    return payload.get("results") or []


def pick_result(word: str, results: list[dict]) -> dict | None:
    """Exact headword match first; else lod.lu's entry for a known misspelling."""
    wanted = word.strip().lower()
    for result in results:
        if (result.get("word_lb") or "").strip().lower() == wanted:
            return result
    erroneous = [r for r in results if r.get("erroneous")]
    if len(erroneous) == 1:
        return erroneous[0]
    return None


def entry_audio(article_id: str) -> bool:
    """Save the entry JSON and the headword recording. True if audio exists."""
    audio_path = AUDIO_DIR / f"{article_id}.m4a"
    if audio_path.is_file():
        return True
    raw_path = RAW_DIR / f"{article_id}.json"
    if raw_path.is_file():
        entry = json.loads(raw_path.read_text(encoding="utf-8"))
    else:
        time.sleep(PAUSE_SECONDS)
        entry = json.loads(fetch(ENTRY.format(article_id=urllib.parse.quote(article_id))))
        raw_path.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
    aac_url = (entry.get("entry", {}).get("audioFiles") or {}).get("aac")
    if not aac_url:
        return False
    time.sleep(PAUSE_SECONDS)
    audio_path.write_bytes(fetch(aac_url))
    return True


def main() -> int:
    cards_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CARDS
    AUDIO_DIR.mkdir(exist_ok=True)
    RAW_DIR.mkdir(exist_ok=True)

    with cards_csv.open(encoding="utf-8", newline="") as handle:
        words = sorted({row["luxembourgish"].strip() for row in csv.DictReader(handle) if row.get("luxembourgish")})
    # Phrases are also played word by word, so look up their single words too.
    for phrase in [word for word in words if len(brainwave.phrase_words(word)) > 1]:
        words.extend(brainwave.phrase_words(phrase))
    words = sorted(set(words))
    missing = [word for word in words if not brainwave.audio_url_for(word)]
    print(f"{len(words)} words, {len(missing)} without audio")

    found: list[dict[str, str]] = []
    not_found: list[dict[str, str]] = []
    for word in missing:
        try:
            result = pick_result(word, search(word))
            if result and entry_audio(result["article_id"]):
                lod_word = result.get("word_lb", "")
                found.append({
                    "luxembourgish": word,
                    "audio_file": f"audio/{result['article_id']}.m4a",
                    "lod_id": result["article_id"],
                    "lod_word": lod_word,
                    "spelling_differs": "yes" if lod_word.strip().lower() != word.lower() else "",
                })
                print(f"  + {word} -> {result['article_id']}")
            else:
                reason = "no recording" if result else "not a lod.lu headword"
                not_found.append({"luxembourgish": word, "reason": reason})
                print(f"  - {word} ({reason})")
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            not_found.append({"luxembourgish": word, "reason": f"error: {error}"})
            print(f"  ! {word}: {error}", file=sys.stderr)

    existing: list[dict[str, str]] = []
    if EXTRA_CSV.is_file():
        with EXTRA_CSV.open(encoding="utf-8", newline="") as handle:
            existing = list(csv.DictReader(handle))
    fields = ["luxembourgish", "audio_file", "lod_id", "lod_word", "spelling_differs"]
    with EXTRA_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(existing + found)
    with NO_AUDIO_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["luxembourgish", "reason"])
        writer.writeheader()
        writer.writerows(not_found)

    print(f"added {len(found)}, still without audio {len(not_found)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
