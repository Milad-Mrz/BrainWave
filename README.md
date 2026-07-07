# BrainWave

BrainWave is a small spaced-repetition flashcard trainer. This rewrite is built
for Luxembourgish vocabulary lists imported from CSV files.

The old Kivy prototype is still in `source/`. The new app is `brainwave.py` and
uses only the Python standard library. Study progress is saved in SQLite, so you
can re-import improved CSV files without losing card history.

## Quick Start

Start the local web app:

```bash
python3 webapp.py
```

Then open:

```text
http://127.0.0.1:8000
```

The web app has a large flashcard view, deck filtering, mistake-focused review,
CSV import by local path, and an audio button for pronunciation.

The audio button uses the browser's free Web Speech API. No API key is needed.
If your browser or operating system has a Luxembourgish voice, BrainWave asks for
`lb-LU`. If not, it falls back to German, French, or the first available voice.
Keep the `pronunciation` CSV column filled when exact pronunciation matters.

CLI commands still work:

```bash
python3 brainwave.py import data/luxembourgish_sample.csv
python3 brainwave.py stats
python3 brainwave.py study
```

Useful study options:

```bash
python3 brainwave.py study --category Basics
python3 brainwave.py study --mistakes
python3 brainwave.py study --limit 10
```

Export your cards and progress:

```bash
python3 brainwave.py export progress.csv
```

Use a different database file:

```bash
python3 brainwave.py --db lux.db import my_words.csv
python3 brainwave.py --db lux.db study
```

## CSV Format

Save the file as UTF-8 CSV.

Required columns:

```csv
category,luxembourgish,translation
Basics,Moien,hello
Basics,Merci,thank you
```

Recommended full format:

```csv
category,luxembourgish,translation,pronunciation,example,note
Basics,Moien,hello,,"Moien, wei geet et?",Common greeting
Basics,W.e.g.,please,,Kann ech w.e.g. e Kaffi kréien?,Short for wann ech gelift
```

Column meanings:

- `category`: deck name, for example `Basics`, `Verbs`, `A1`, `Work`.
- `luxembourgish`: the Luxembourgish word or phrase shown on the card.
- `translation`: the meaning, usually English, French, German, or your native language.
- `pronunciation`: optional pronunciation hint.
- `example`: optional example sentence.
- `note`: optional grammar, usage, or memory note.

If a value contains a comma, wrap it in quotes:

```csv
Basics,Jo,yes,,"Jo, dat ass richteg.",
```

The importer also accepts aliases from the old data format:

- `SideA`, `front`, `word`, or `lb` can be used instead of `luxembourgish`.
- `SideB`, `back`, `meaning`, `english`, or `en` can be used instead of `translation`.
- `deck` can be used instead of `category`.

If `category` is missing, the import command uses `Luxembourgish` by default:

```bash
python3 brainwave.py import words.csv --category A1
```

## Learning Model

Cards move through Leitner boxes:

```text
0, 1, 3, 7, 15, 30, 60, 120 days
```

When you remember a card, it moves to the next box. When you miss it, it resets
to box `0`, gets another review in about six hours, and the mistake count goes
up. `study --mistakes` focuses on cards with at least three mistakes.

After a card reaches the final box, BrainWave alternates the direction so you
also practice translation to Luxembourgish.

## Tests

```bash
python3 -m unittest discover -s tests
```
