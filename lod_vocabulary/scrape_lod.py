#!/usr/bin/env python3
"""
Download Luxembourgish vocabulary (A1/A2 + thematic topics, up to ~B1 scope)
from lod.lu (Letzebuerger Online Dictionnaire), the official government
Luxembourgish dictionary run by ZLS (Zenter fir d'Letzebuerger Sprooch).

Produces:
  lod_vocabulary/raw/<ARTICLE_ID>.json      -- full raw API response per word
  lod_vocabulary/audio/<ARTICLE_ID>.m4a     -- headword pronunciation audio (AAC)
  lod_vocabulary/lod_vocabulary.csv         -- flattened CSV, compatible with
                                                brainwave.py's CSV importer
                                                (category, category_ids,
                                                luxembourgish, translation,
                                                pronunciation, example, note)

Source data belongs to the Gouvernement du Grand-Duche de Luxembourg / ZLS
(lod.lu). This export is for personal study use only.

Re-run this script any time to refresh/extend the dataset; it caches raw
JSON and audio, so already-downloaded entries are skipped on subsequent runs.
"""

import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = "https://lod.lu"
API_CATEGORIES = BASE + "/api/lb/categories/{code}"
API_ENTRY = BASE + "/api/lb/entry/{article_id}"
USER_AGENT = "BrainWave-vocab-export/1.0 (personal study tool; contact via github Milad-Mrz)"

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
AUDIO_DIR = HERE / "audio"
CSV_PATH = HERE / "lod_vocabulary.csv"

RAW_DIR.mkdir(exist_ok=True)
AUDIO_DIR.mkdir(exist_ok=True)

# Category codes to pull. GWS A1 / GWS A2 are the two officially CEFR-tagged
# lists (sourced by LOD from the INL's "Schwaetzt Dir Letzebuergesch?"
# course books). The rest are thematic topic lists (not officially leveled)
# chosen to broaden coverage toward B1 for everyday/exam-relevant subjects.
# Excluded on purpose for being exhaustive specialist terminology dumps far
# beyond B1 (rerun manually and add to this list if you want them anyway):
#   MED (Medezin, 1400 words), DEIER (Deieren, 876), BERUFFSBEZEECHNUNG
#   (Beruffer, 1189) -- these are near-complete domain glossaries, not
#   curated learner vocab.
CATEGORY_CODES = [
    "GWS A1", "GWS A2",
    "ANAT", "FAARF", "FAMILL", "FEIERDEEG", "FEST", "GEDRENKS", "GEFIER",
    "GEMEIS", "KLEEDUNGSSTECK", "IESSEN", "INFO", "KRAUTGEWIERZ",
    "NOM-DE-PAYS", "MOUNT", "WIEDER", "MOOSSEENHEET", "SCHOUL", "SPORT",
    "UEBST", "AUSRUFF", "INTERJEKTIOUN", "HAAPTSTAD", "KLEESCHEN",
    "SPILLPLAZ",
]

# English label for every LOD category code we might encounter (including
# ones outside CATEGORY_CODES, since an entry pulled via one category can
# carry other tags too).
CATEGORY_LABELS = {
    "ANAT": "Anatomy & Body", "ASTRONOMIE": "Astronomy",
    "AUSRUFF": "Exclamations", "BERUFFSBEZEECHNUNG": "Professions",
    "BLUMM": "Flowers", "CHEEMESCHT-ELEMENT": "Chemical Elements",
    "CORONA": "Covid-19", "DEIER": "Animals",
    "ENGLESCHT-VERB": "English Verbs (loanwords)", "FAARF": "Colors",
    "FAMILL": "Family", "FEIERDEEG": "Year-End Holidays", "FESCH": "Fish",
    "FEST": "Festivals & Celebrations", "FRECHHEET": "Cheeky Expressions",
    "FUSSBALL": "Football", "MATGEBAERDEVIDEO": "Sign Language Videos",
    "GEDRENKS": "Drinks", "GEFIER": "Vehicles", "GEMEIS": "Vegetables",
    "KLEEDUNGSSTECK": "Clothing & Accessories", "HAAPTSTAD": "Capitals",
    "HALLOWEEN": "Halloween", "IESSEN": "Food",
    "INFO": "Information Technology", "INTERJEKTIOUN": "Interjections",
    "KLEESCHEN": "St. Nicholas Tradition", "KRAUTGEWIERZ": "Herbs & Spices",
    "NOM-DE-PAYS": "Countries & Continents",
    "NOM-D-ELEMENT-HYDROLOGIQUE": "Luxembourg Waterways",
    "LITERATUR": "Literature", "MARKENNUMM": "Brand Names",
    "GEBAERDEVIDEO": "Sign Language", "MED": "Medicine", "MOUNT": "Months",
    "METEO": "Meteorology", "MOOSSEENHEET": "Units of Measurement",
    "MUSEKSINSTRUMENT": "Musical Instruments", "NOSS": "Nuts",
    "OLYMPIA": "Olympics", "PERSOUN": "Persons/Names",
    "PLANEIT": "Planets", "PLANTE": "Plants", "SCHOUL": "School",
    "GWS A1": "General Vocabulary (A1)", "GWS A2": "General Vocabulary (A2)",
    "SPILLPLAZ": "Playground", "SPORT": "Sports", "UEBST": "Fruit",
    "NOM-DE-LOCALITE": "Luxembourg Towns",
    "NOM-DE-LOCALITE-NON-LUX": "Foreign Towns",
    "VULL": "Birds (complete list)", "VULLHEEFEG": "Common Birds",
    "WARUNG": "Currencies", "WIEDER": "Weather",
}

# Best-effort mapping from LOD thematic categories to BrainWave's 15 fixed
# Sproochentest exam topics (see EXAM_CATEGORIES in brainwave.py). Codes not
# listed here have no clean match and are left out of category_ids.
EXAM_TOPIC_MAP = {
    "ANAT": ["14"], "MED": ["14"], "FAMILL": ["02"],
    "FEIERDEEG": ["09"], "FEST": ["09"], "GEDRENKS": ["11"],
    "GEFIER": ["13"], "GEMEIS": ["11"], "KLEEDUNGSSTECK": ["12"],
    "IESSEN": ["11"], "INFO": ["15"], "KRAUTGEWIERZ": ["11"],
    "NOM-DE-PAYS": ["09"], "SCHOUL": ["06"], "SPORT": ["08"],
    "UEBST": ["11"], "HAAPTSTAD": ["09"], "KLEESCHEN": ["09"],
    "SPILLPLAZ": ["07"], "FUSSBALL": ["08"], "BERUFFSBEZEECHNUNG": ["05"],
    "NOM-DE-LOCALITE": ["09"], "NOM-DE-LOCALITE-NON-LUX": ["09"],
}

CATEGORY_PRIORITY = [c for c in CATEGORY_CODES if c not in ("GWS A1", "GWS A2")]

# Mirrors EXAM_CATEGORIES in brainwave.py, so a mapped word's `category`
# column matches the app's existing 15 exam topics instead of introducing
# ~26 new LOD-specific category strings into the sidebar.
EXAM_CATEGORIES = {
    "01": "Introduction & Personal Background", "02": "Family & Friends",
    "03": "Housing & Living Conditions", "04": "Languages",
    "05": "Work & Profession", "06": "Studies & Education",
    "07": "Hobbies & Leisure", "08": "Sports & Fitness",
    "09": "Holidays & Travel", "10": "Household Chores",
    "11": "Eating & Drinking", "12": "Shopping & Commerce",
    "13": "Transport & Mobility", "14": "Healthy Living & Health",
    "15": "Media, Technology & Reading",
}

EXISTING_VOCAB_CSV = HERE.parent / "data" / "luxembourgish_sproochentest_vocab.csv"


def load_existing_translations():
    """luxembourgish -> translation already present in the hand-curated
    Sproochentest CSV. Reusing that exact translation string for overlapping
    words lets an import UPDATE the existing card (matched on
    (luxembourgish, translation)) instead of inserting a near-duplicate."""
    mapping = {}
    if not EXISTING_VOCAB_CSV.exists():
        return mapping
    with EXISTING_VOCAB_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            lb = (row.get("luxembourgish") or "").strip()
            tr = (row.get("translation") or "").strip()
            if lb and tr and lb not in mapping:
                mapping[lb] = tr
    return mapping


def fetch_json(url: str, retries: int = 3, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise last_err


def fetch_bytes(url: str, retries: int = 3, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_err = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise last_err


def collect_article_ids():
    ids = {}  # article_id -> word_lb (first seen)
    for code in CATEGORY_CODES:
        page = 1
        while True:
            url = API_CATEGORIES.format(code=urllib.parse.quote(code)) + f"?_app_name=LOD&page={page}"
            data = fetch_json(url)
            for item in data["items"]:
                ids.setdefault(item["article_id"], item["word_lb"])
            page_count = data["page_count"]
            print(f"  [{code}] page {page}/{page_count} ({data['total_item_count']} total)", file=sys.stderr)
            if page >= page_count:
                break
            page += 1
    return ids


def reconstruct_example(example: dict) -> str:
    tokens = []
    for part in example.get("parts", []):
        if part.get("type") == "text":
            for sub in part.get("parts", []):
                content = sub.get("content")
                if content:
                    tokens.append(content)
    text = " ".join(tokens)
    for punct in [",", ".", "!", "?", ";", ":"]:
        text = text.replace(" " + punct, punct)
    # Luxembourgish elides articles ("d'", "t'", "n'"...); LOD stores that
    # elided word and the next word as separate tokens, so the naive join
    # above leaves a spurious space: "d' Bouwen" instead of "d'Bouwen".
    text = re.sub(r"(\w')\s+", r"\1", text)
    return text.strip()


def extract_row(entry: dict, existing_translations: dict):
    lod_id = entry["lod_id"]
    lemma = entry["lemma"]
    ipa = entry.get("ipa", "")
    pos = entry.get("partOfSpeechLabel", "")

    en_meanings = []
    example_text = ""
    for ms in entry.get("microStructures", []):
        for gu in ms.get("grammaticalUnits", []):
            for meaning in gu.get("meanings", []):
                en = meaning.get("targetLanguages", {}).get("en")
                if en:
                    gloss_parts = [p["content"] for p in en.get("parts", []) if p.get("type") == "translation"]
                    if gloss_parts:
                        gloss = ", ".join(gloss_parts)
                        if gloss not in en_meanings:
                            en_meanings.append(gloss)
                if not example_text:
                    for ex in meaning.get("examples", []):
                        text = reconstruct_example(ex)
                        if text:
                            example_text = text
                            break

    cats = entry.get("categories", []) or []
    cat_codes = [c["code"] for c in cats]

    topic_ids = []
    for code in cat_codes:
        for tid in EXAM_TOPIC_MAP.get(code, []):
            if tid not in topic_ids:
                topic_ids.append(tid)

    level_tags = [c[len("GWS "):] for c in cat_codes if c.startswith("GWS ")]
    other_labels = [CATEGORY_LABELS.get(c, c) for c in cat_codes if not c.startswith("GWS ")]

    # Prefer BrainWave's own 15 exam-topic names (so this data slots into
    # the existing sidebar) over LOD's ~26 topic labels; fall back to a
    # level bucket, then the raw LOD label, when nothing maps.
    if topic_ids:
        category_label = EXAM_CATEGORIES.get(topic_ids[0], topic_ids[0])
    elif level_tags:
        category_label = f"General Vocabulary ({'/'.join(level_tags)})"
    elif cat_codes:
        category_label = CATEGORY_LABELS.get(cat_codes[0], cat_codes[0])
    else:
        category_label = "Uncategorized"

    note_bits = [f"lod.lu/artikel/{lod_id}"]
    if pos:
        note_bits.append(pos)
    if level_tags:
        note_bits.append("Level: " + "/".join(level_tags))
    if other_labels:
        note_bits.append("LOD topics: " + ", ".join(other_labels))

    # Reuse the existing hand-curated translation verbatim when this word is
    # already in data/luxembourgish_sproochentest_vocab.csv, so importing
    # this CSV UPDATES that card (matched on luxembourgish+translation)
    # instead of inserting a near-duplicate with slightly different wording.
    existing_translation = existing_translations.get(lemma)
    if existing_translation:
        translation = existing_translation
        if en_meanings and "; ".join(en_meanings) != existing_translation:
            note_bits.append("LOD gloss: " + "; ".join(en_meanings))
    elif en_meanings:
        translation = en_meanings[0]
        if len(en_meanings) > 1:
            note_bits.append("Also: " + "; ".join(en_meanings[1:]))
    else:
        translation = ""

    audio_files = entry.get("audioFiles") or {}

    return {
        "category": category_label,
        "category_ids": ";".join(topic_ids),
        "luxembourgish": lemma,
        "translation": translation,
        "pronunciation": ipa,
        "example": example_text,
        "note": "; ".join(note_bits),
        "lod_id": lod_id,
        "_has_aac": bool(audio_files.get("aac")),
    }


def process_one(article_id: str, existing_translations: dict):
    raw_path = RAW_DIR / f"{article_id}.json"
    if raw_path.exists():
        entry = json.loads(raw_path.read_text(encoding="utf-8"))["entry"]
    else:
        url = API_ENTRY.format(article_id=article_id) + "?_app_name=LOD"
        data = fetch_json(url)
        raw_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        entry = data["entry"]

    row = extract_row(entry, existing_translations)
    has_aac = row.pop("_has_aac")

    audio_path = AUDIO_DIR / f"{article_id}.m4a"
    if not audio_path.exists() and has_aac:
        aac_url = f"https://lod.lu/uploads/AAC/{article_id.lower()}.m4a"
        try:
            audio_path.write_bytes(fetch_bytes(aac_url))
        except Exception as e:
            print(f"  ! audio failed for {article_id}: {e}", file=sys.stderr)
    row["audio_file"] = f"audio/{article_id}.m4a" if audio_path.exists() else ""
    return row


def main():
    existing_translations = load_existing_translations()
    print(f"Loaded {len(existing_translations)} existing translations from "
          f"{EXISTING_VOCAB_CSV.relative_to(HERE.parent)} for overlap matching", file=sys.stderr)

    print("Collecting article IDs from category listings...", file=sys.stderr)
    ids = collect_article_ids()
    article_ids = sorted(ids.keys())
    print(f"Total unique words to fetch: {len(article_ids)}", file=sys.stderr)

    rows = []
    done = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(process_one, aid, existing_translations): aid for aid in article_ids}
        for fut in as_completed(futures):
            aid = futures[fut]
            try:
                rows.append(fut.result())
            except Exception as e:
                print(f"  ! failed {aid}: {e}", file=sys.stderr)
            done += 1
            if done % 200 == 0:
                print(f"  ...{done}/{len(article_ids)}", file=sys.stderr)

    rows.sort(key=lambda r: r["luxembourgish"].casefold())

    # brainwave.py's importer requires a non-empty translation per row; a
    # handful of LOD entries are cross-reference stubs (e.g. short forms
    # pointing at another headword) with no gloss of their own. Keep those
    # out of the importable CSV but preserve them for manual follow-up.
    usable = [r for r in rows if r["translation"]]
    skipped = [r for r in rows if not r["translation"]]

    fieldnames = ["category", "category_ids", "luxembourgish", "translation",
                  "pronunciation", "example", "note", "lod_id", "audio_file"]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(usable)

    if skipped:
        skipped_path = HERE / "skipped_no_translation.csv"
        with skipped_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(skipped)
        print(f"{len(skipped)} entries had no English gloss -> {skipped_path}", file=sys.stderr)

    with_audio = sum(1 for r in usable if r["audio_file"])
    print(f"Done. Wrote {len(usable)} rows to {CSV_PATH}", file=sys.stderr)
    print(f"Audio downloaded for {with_audio}/{len(usable)} words -> {AUDIO_DIR}", file=sys.stderr)


if __name__ == "__main__":
    main()
