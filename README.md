# BrainWave

BrainWave is a small multi-user spaced-repetition flashcard trainer, built for
Luxembourgish vocabulary lists imported from CSV files.

The old Kivy prototype is still in `source/`. The current app is `brainwave.py`
(core logic and CLI) plus `webapp.py` (the local web server), using only the
Python standard library. Vocabulary is shared; each account's study progress
(Leitner position, due dates, mistakes) is kept separate.

## Quick Start

Start the local web app:

```bash
python3 webapp.py
```

Then open:

```text
http://127.0.0.1:8000
```

The first time you open it, register an account from the sign-in screen.
Registration is open to anyone who can reach the server — this is meant to
run on your own machine or trusted network, not to be exposed publicly.

If `brainwave.db` already has vocabulary and progress from an earlier
single-user version of BrainWave, the **first account you register inherits
all of that existing progress automatically**. A one-time backup of the old
database is written next to it as `brainwave.db.pre-multiuser-backup` before
anything is changed. Accounts registered after the first start with no
progress on any card, same as normal.

## Studying

- **Exam topic / Focus mistakes / Random in topic** in the sidebar filter and
  order what you study.
- **Total / Due / Difficult** are your own progress across every card.
- The Leitner tracker (top right) groups the scheduler's 8 internal review
  intervals into 5 learning **steps** — Step 1 (new/relearning) through
  Step 5 (mature/long-term retention). Internally BrainWave still uses the
  full 8-interval schedule; the UI only ever shows the 5-step summary.
- **Audio** replays the current card's Luxembourgish pronunciation. Cards
  auto-play as soon as they appear (see Auto Read below), unless the card is
  a reversed/mature one showing the translation first — BrainWave stays
  silent on those until you reveal, so audio never gives away the answer
  you're being asked to recall.
- Keyboard shortcuts: `Space` reveal, `A`/`S` replay audio, `←`/`1`/`J`
  missed, `→`/`2`/`K` remembered. Shortcuts are ignored while typing in a
  field.

## Menu

The menu (top right) holds everything that isn't day-to-day studying:

- **Import vocabulary** — pick a CSV file from your computer (no server path
  typing). Shows created/updated/skipped counts after import. 2 MB max.
- **Statistics** — per-category total/due/difficult breakdown, including an
  `Uncategorized` row for cards whose category doesn't match one of the 15
  official exam topics.
- **Preferences** — Auto Read (on by default) and theme, both saved to your
  account and restored next time you sign in.
- **Account** — shows who you're signed in as, and Log out.

## CLI

CLI commands operate directly on the database (a trusted local shell is
already "authenticated"), scoped to a user with `--user`:

```bash
python3 brainwave.py import data/luxembourgish_sample.csv
python3 brainwave.py study --user milad
python3 brainwave.py stats --user milad
python3 brainwave.py export progress.csv --user milad
```

`--user` can be omitted when the database has exactly one account — it's
picked automatically. With more than one account, BrainWave lists the
existing usernames and asks you to pick one. `import` doesn't need `--user`:
vocabulary is shared across every account.

Useful study options:

```bash
python3 brainwave.py study --category Basics
python3 brainwave.py study --mistakes
python3 brainwave.py study --limit 10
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

Cards only count toward one of the 15 official exam topics if
`category`/`category_ids` matches one of them. Otherwise they're tracked in
an `Uncategorized` bucket in `stats` and the web app, and are still fully
studiable. Re-importing a CSV updates a card's text (category, pronunciation,
example, note) without touching anyone's study progress on it — cards are
matched by `luxembourgish` + `translation`.

## Learning Model

Cards move through Leitner boxes:

```text
0, 1, 3, 7, 15, 30, 60, 120 days
```

which the UI groups into 5 steps:

```text
Step 1: box 0            (new / relearning)
Step 2: box 1, 3         (early learning)
Step 3: box 7, 15        (intermediate)
Step 4: box 30, 60       (advanced)
Step 5: box 120          (mature / long-term retention)
```

When you remember a card, it moves to the next box and the mistake count goes
down by one (never below zero). When you miss it, it resets to box `0`, gets
another review in about six hours, and the mistake count goes up.
`study --mistakes` / Focus mistakes uses cards with at least three mistakes,
so a card drops out of that view once you've gotten it right enough times in
a row.

After a card reaches the final box, BrainWave alternates the direction so you
also practice translation to Luxembourgish. Progress (box, due date, mistake
count, direction) is per account; vocabulary (the word, translation,
pronunciation, example, note, category) is shared by everyone using the same
database.

## Tests

```bash
python3 -m unittest discover -s tests
```
