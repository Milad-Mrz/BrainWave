# lod_vocabulary

Luxembourgish vocabulary exported from [lod.lu](https://lod.lu) (Lëtzebuerger
Online Dictionnaire), the official Luxembourgish dictionary run by ZLS
(Zenter fir d'Lëtzebuerger Sprooch, part of the Luxembourg government). Built
to feed BrainWave with more vocabulary for Sproochentest study, roughly up to
B1 level.

## What's in here

- `lod_vocabulary.csv` — the flattened, importable word list. Columns match
  what `brainwave.py`'s CSV importer expects (`category`, `category_ids`,
  `luxembourgish`, `translation`, `pronunciation`, `example`, `note`), plus
  a few extra reference columns (`lod_id`, `has_audio`, `audio_aac_url`,
  `audio_ogg_url`) that the importer ignores but that let you trace each row
  back to its LOD entry or re-download its audio.
- `raw/<ARTICLE_ID>.json` — the full, unmodified API response per word (all
  languages, every sense, every example, audio links, category tags). This
  is the actual "source" data; the CSV is a lossy projection of it for the
  app's importer.
- `audio/<ARTICLE_ID>.m4a` — real recorded pronunciation audio for the
  headword (not text-to-speech), pulled straight from LOD.
- `scrape_lod.py` — the script that built all of the above. Safe to re-run:
  it skips any `raw/*.json` and `audio/*.m4a` it already has, so re-running
  only fetches what's new or missing.
- `skipped_no_translation.csv` (if present) — LOD entries that had no English
  gloss (mostly cross-reference stubs pointing at another headword, e.g.
  short forms). Left out of the main CSV because BrainWave's importer
  requires a translation on every row.

## Scope: why "up to B1" isn't literal

LOD does not have a B1 word list. It only has two officially CEFR-tagged
categories, sourced from the Institut national des langues' course books:

- **A1** — "Schwätzt Dir Lëtzebuergesch? – Niveau A1" (867 words)
- **A2** — "Schwätzt Dir Lëtzebuergesch? – Niveau A2" (1278 words)

There is no A2→B1 gap-filler on the site. To get closer to B1 coverage, this
export also pulls ~25 of LOD's thematic (not CEFR-tagged) topic categories —
family, food, clothing, school, sports, weather, vehicles, etc. — chosen for
everyday/exam relevance. See `CATEGORY_CODES` and `CATEGORY_LABELS` in
`scrape_lod.py` for the exact list and their English names.

Deliberately **excluded**: `MED` (Medezin, 1400 words), `DEIER` (Déieren,
876 words), `BERUFFSBEZEECHNUNG` (Beruffer, 1189 words). These are
near-exhaustive domain glossaries (essentially every medical term / animal
species / job title in the dictionary), not curated learner vocabulary, and
would have roughly doubled the dataset with words well past B1. Add their
codes to `CATEGORY_CODES` and re-run if you want them anyway.

## Current numbers

- 4,189 words with an English gloss, in `lod_vocabulary.csv` (881 KB — under
  the web importer's 2 MB cap)
- 4,184 of those have real pronunciation audio in `audio/`
- 496 LOD entries were cross-reference stubs with no gloss of their own —
  see `skipped_no_translation.csv`
- 455 words overlap with the existing `data/luxembourgish_sproochentest_vocab.csv`;
  their `translation` was reused verbatim so importing this file **updates**
  those cards (adding pronunciation/example) instead of creating duplicates.
  Verified with a real import dry run on a scratch database: importing
  `data/luxembourgish_sproochentest_vocab.csv` (652 new) followed by this
  file gave `3725 new, 464 updated, 0 skipped` — i.e. the overlap words
  updated existing cards in place rather than duplicating them.
- `raw/` is ~47 MB (4,685 JSON files, including the 496 no-gloss ones),
  `audio/` is ~105 MB — both gitignored by default (see below).

## Category mapping

Each word's primary `category` and `category_ids` in the CSV are derived
from whichever LOD topic tags it carries, mapped onto BrainWave's 15 fixed
Sproochentest exam topics (`EXAM_CATEGORIES` in `brainwave.py`) where a
sensible match exists (see `EXAM_TOPIC_MAP` in `scrape_lod.py`). Words that
only carry an LOD A1/A2 tag with no matching thematic topic get
`category = "General Vocabulary (A1)"` / `"(A2)"` and no `category_ids`.
This is a judgment call — feel free to hand-edit the CSV or adjust the
mapping and re-run.

## Pronunciation

- `pronunciation` in the CSV is the IPA transcription LOD provides (may be
  blank for a small number of entries).
- Real recorded audio is in `audio/`, named by LOD article ID — cross-
  reference via the `lod_id` column. BrainWave's current player uses the
  browser's built-in text-to-speech (see `web/app.js`), not audio files, so
  wiring this up would need a small app change (e.g. an `audio_path` column
  and a player that prefers the file over TTS when present). Not done here.
- Separately looked into dedicated Luxembourgish TTS for future use:
  `sproochmaschinn.lu` (same government agency as LOD) does TTS + speech
  recognition via a live chat UI, but doesn't expose an obvious bulk API.
  ElevenLabs also offers a commercial Luxembourgish voice. Neither was used
  for this export since real recorded audio was available directly.

## Source & usage

Data belongs to the Gouvernement du Grand-Duché de Luxembourg / ZLS
(lod.lu). This is a personal export for study purposes, not a redistribution
of the dictionary. `lod.lu/robots.txt` allows crawling (`Allow: /`); this
script is polite about it (8 concurrent requests, retries with backoff, and
caches everything locally so nothing is re-fetched on a re-run).

## Regenerating / extending

```bash
python3 scrape_lod.py
```

Edit `CATEGORY_CODES` in the script to add/remove topic lists, then re-run —
already-downloaded entries are cached in `raw/` and `audio/` and won't be
re-fetched.

## Importing into BrainWave

In the web app's menu, use **Import vocabulary** and pick
`lod_vocabulary.csv`. Existing cards are matched on
(`luxembourgish`, `translation`) and updated in place; new ones are
inserted. The CLI also works: `python3 brainwave.py --db brainwave.db import lod_vocabulary/lod_vocabulary.csv`.

**Note:** importing against the repo's current `brainwave.db` failed in
testing with `sqlite3.OperationalError: no such table: main.cards_legacy_shape`
as soon as a row with a resolvable `category_ids` triggered an actual
`INSERT INTO card_exam_categories`. This reproduced only against that
specific database file, not against a freshly created one — `brainwave.db`
looks to be mid-migration (there's an uncommitted `brainwave.py` and a
`brainwave.db.pre-multiuser-backup` sitting next to it), so this is very
likely a pre-existing app/DB-state issue unrelated to this vocabulary data,
not something wrong with `lod_vocabulary.csv`. Worth sorting out the
migration before importing this file for real.
