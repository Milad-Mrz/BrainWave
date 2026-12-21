#!/usr/bin/env python3
"""BrainWave: small multi-user spaced-repetition trainer for vocabulary CSV files."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import hmac
import io
import json
import os
import random
import re
import secrets
import shutil
import sqlite3
import sys
from pathlib import Path


BOX_DAYS = [0, 1, 3, 7, 15, 30, 60, 120]

# A missed card comes back in the same study session.
RELEARN_DELAY = dt.timedelta(minutes=10)

# From this box on, each correct answer switches the card direction, so every
# word is practised both ways (Luxembourgish -> English and English ->
# Luxembourgish). Producing the word is what the speaking test needs.
REVERSE_FROM_BOX = 1

# Exam date (YYYY-MM-DD). While it is in the future, no card is scheduled after
# the day before the exam, so every learned card gets a last review in time.
# Set BRAINWAVE_EXAM_DATE to an empty string to turn this off.
EXAM_DATE_ENV = "BRAINWAVE_EXAM_DATE"
DEFAULT_EXAM_DATE = "2027-01-06"
DEFAULT_DATABASE = Path("brainwave.db")

# Card audio and word information (see __updates/lod_vocabulary).
# A card plays, in order of preference: the real lod.lu recording of the whole
# entry; else a computer-voice file made by make_tts_audio.py (tts_audio.csv);
# else one lod.lu recording per word of a phrase. The browser's own
# text-to-speech is only the last fallback in the web app.
LOD_DIR = Path(__file__).resolve().parent / "__updates" / "lod_vocabulary"
LOD_AUDIO_DIR = LOD_DIR / "audio"
LOD_RAW_DIR = LOD_DIR / "raw"
WORD_TYPES_CSV = Path(__file__).resolve().parent / "data" / "word_types.csv"
_audio_index: dict[str, str] | None = None
_tts_index: dict[str, str] | None = None
_word_types: dict[str, dict[str, str]] | None = None
_lod_entries: dict[str, dict | None] = {}

POS_LABELS = {
    "SUBST": "noun", "VRB": "verb", "ADJ": "adjective", "ADV": "adverb",
    "INTERJ": "expression", "PRON": "pronoun", "PREP": "preposition",
    "CONJ": "conjunction", "PART": "particle", "PRONADV": "adverb",
    "NP": "name", "NB": "number", "ART": "article",
}
GENDER_LABELS = {"M": "m.", "F": "f.", "N": "n.", "MN": "m./n.", "FN": "f./n.", "MF": "m./f."}
FORMS_LABELS = {"noun": "plural", "verb": "participle"}

UNCATEGORIZED_ID = "00"
UNCATEGORIZED_NAME = "Uncategorized"

PBKDF2_ITERATIONS = 200_000
SESSION_LIFETIME_DAYS = 30

# The Leitner scheduler keeps 8 internal intervals (BOX_DAYS above), but the
# UI only ever shows 5 learning "steps". Each box maps into exactly one step;
# a box's due interval within a step keeps growing internally even though the
# step label stays the same.
LEITNER_STEP_BOXES = [
    {0},        # Step 1: new / relearning
    {1, 3},     # Step 2: early learning
    {7, 15},    # Step 3: intermediate
    {30, 60},   # Step 4: advanced
    {120},      # Step 5: mature / long-term retention
]

DEFAULT_PREFERENCES = {
    "theme": "light",
    "auto_read": True,
    "last_category": None,
    "focus_mistakes": False,
    "random_mode": False,
}

EXAM_CATEGORIES = {
    "01": "Introduction & Personal Background",
    "02": "Family & Friends",
    "03": "Housing & Living Conditions",
    "04": "Languages",
    "05": "Work & Profession",
    "06": "Studies & Education",
    "07": "Hobbies & Leisure",
    "08": "Sports & Fitness",
    "09": "Holidays & Travel",
    "10": "Household Chores",
    "11": "Eating & Drinking",
    "12": "Shopping & Commerce",
    "13": "Transport & Mobility",
    "14": "Healthy Living & Health",
    "15": "Media, Technology & Reading",
}


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash BLOB NOT NULL,
    password_salt BLOB NOT NULL,
    pbkdf2_iterations INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    csrf_token TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY,
    category TEXT NOT NULL,
    luxembourgish TEXT NOT NULL,
    translation TEXT NOT NULL,
    pronunciation TEXT NOT NULL DEFAULT '',
    example TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(luxembourgish, translation)
);

CREATE TABLE IF NOT EXISTS user_card_progress (
    user_id INTEGER NOT NULL,
    card_id INTEGER NOT NULL,
    box INTEGER NOT NULL DEFAULT 0,
    due_at TEXT NOT NULL,
    mistakes INTEGER NOT NULL DEFAULT 0,
    direction INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, card_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (card_id) REFERENCES cards(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_user_card_progress_due ON user_card_progress(user_id, due_at);
CREATE INDEX IF NOT EXISTS idx_user_card_progress_mistakes ON user_card_progress(user_id, mistakes);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id INTEGER PRIMARY KEY,
    theme TEXT NOT NULL DEFAULT 'light',
    auto_read INTEGER NOT NULL DEFAULT 1,
    last_category TEXT,
    focus_mistakes INTEGER NOT NULL DEFAULT 0,
    random_mode INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Grammar flash cards have their own Leitner box. The cards themselves live
-- in web/grammar.js; the server only keeps each user's progress, keyed by a
-- stable card key that the page builds from the grammar data.
CREATE TABLE IF NOT EXISTS user_grammar_progress (
    user_id INTEGER NOT NULL,
    card_key TEXT NOT NULL,
    box INTEGER NOT NULL DEFAULT 0,
    due_at TEXT NOT NULL,
    mistakes INTEGER NOT NULL DEFAULT 0,
    direction INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, card_key),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS exam_categories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS card_exam_categories (
    card_id INTEGER NOT NULL,
    category_id TEXT NOT NULL,
    PRIMARY KEY (card_id, category_id),
    FOREIGN KEY (card_id) REFERENCES cards(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES exam_categories(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_card_exam_categories_category
ON card_exam_categories(category_id, card_id);
"""


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def parse_time(value: str) -> dt.datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def format_time(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def connect(database: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrate_legacy_cards_table(conn, database)
    conn.executescript(SCHEMA)
    seed_exam_categories(conn)
    return conn


def migrate_legacy_cards_table(conn: sqlite3.Connection, database: Path) -> None:
    """Split progress fields off a pre-multiuser `cards` table.

    Older BrainWave databases keep box/due_at/mistakes/direction directly on
    `cards`. This is a one-time, idempotent rebuild: it never runs again once
    `cards` no longer has a `box` column (a brand-new database never has one
    in the first place). The extracted progress waits in
    `legacy_card_progress` until the first user account is created (see
    `create_user`), since there's no user to attach it to yet.
    """
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(cards)")}
    if "box" not in cols:
        return

    backup_path = Path(str(database) + ".pre-multiuser-backup")
    if not backup_path.exists():
        shutil.copyfile(database, backup_path)

    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS legacy_card_progress (
            card_id INTEGER PRIMARY KEY,
            box INTEGER NOT NULL,
            due_at TEXT NOT NULL,
            mistakes INTEGER NOT NULL,
            direction INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO legacy_card_progress (card_id, box, due_at, mistakes, direction)
        SELECT id, box, due_at, mistakes, direction FROM cards
        """
    )
    conn.execute("ALTER TABLE cards RENAME TO cards_legacy_shape")
    conn.execute(
        """
        CREATE TABLE cards (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            luxembourgish TEXT NOT NULL,
            translation TEXT NOT NULL,
            pronunciation TEXT NOT NULL DEFAULT '',
            example TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(luxembourgish, translation)
        )
        """
    )
    conn.execute(
        """
        INSERT INTO cards (
            id, category, luxembourgish, translation, pronunciation, example, note, created_at, updated_at
        )
        SELECT id, category, luxembourgish, translation, pronunciation, example, note, created_at, updated_at
        FROM cards_legacy_shape
        """
    )
    conn.execute("DROP TABLE cards_legacy_shape")
    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON")


def seed_exam_categories(conn: sqlite3.Connection) -> None:
    conn.executemany(
        """
        INSERT INTO exam_categories (id, name, sort_order)
        VALUES (?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET name = excluded.name, sort_order = excluded.sort_order
        """,
        [(category_id, name, int(category_id)) for category_id, name in EXAM_CATEGORIES.items()],
    )


# ---------------------------------------------------------------------------
# Auth: passwords, users, sessions, preferences
# ---------------------------------------------------------------------------


def hash_password(password: str, salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def verify_password(password: str, salt: bytes, iterations: int, expected_hash: bytes) -> bool:
    candidate = hash_password(password, salt, iterations)
    return hmac.compare_digest(candidate, expected_hash)


def create_user(database: Path, username: str, password: str) -> int:
    username = username.strip()
    if not username:
        raise ValueError("username is required")
    if len(password) < 8:
        raise ValueError("password must be at least 8 characters")

    salt = os.urandom(16)
    password_hash = hash_password(password, salt)
    stamp = format_time(now_utc())

    with connect(database) as conn:
        is_first_user = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0

        try:
            cursor = conn.execute(
                """
                INSERT INTO users (username, password_hash, password_salt, pbkdf2_iterations, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username, password_hash, salt, PBKDF2_ITERATIONS, stamp),
            )
        except sqlite3.IntegrityError:
            raise ValueError("that username is already taken") from None

        user_id = int(cursor.lastrowid)

        conn.execute(
            """
            INSERT INTO user_preferences (user_id, theme, auto_read, last_category, focus_mistakes, random_mode, updated_at)
            VALUES (?, 'light', 1, NULL, 0, 0, ?)
            """,
            (user_id, stamp),
        )

        if is_first_user:
            legacy_table = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'legacy_card_progress'"
            ).fetchone()
            if legacy_table:
                conn.execute(
                    """
                    INSERT INTO user_card_progress (user_id, card_id, box, due_at, mistakes, direction, updated_at)
                    SELECT ?, card_id, box, due_at, mistakes, direction, ?
                    FROM legacy_card_progress
                    """,
                    (user_id, stamp),
                )
                conn.execute("DROP TABLE legacy_card_progress")

        conn.commit()
        return user_id


def authenticate_user(database: Path, username: str, password: str) -> int | None:
    with connect(database) as conn:
        row = conn.execute(
            "SELECT id, password_hash, password_salt, pbkdf2_iterations FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
        if not row:
            return None
        if verify_password(password, row["password_salt"], row["pbkdf2_iterations"], row["password_hash"]):
            return int(row["id"])
        return None


def create_session(database: Path, user_id: int) -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    created = now_utc()
    expires = created + dt.timedelta(days=SESSION_LIFETIME_DAYS)
    with connect(database) as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, csrf_token, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (token, user_id, csrf_token, format_time(created), format_time(expires)),
        )
        conn.commit()
    return token, csrf_token


def session_user(database: Path, token: str | None) -> dict[str, object] | None:
    if not token:
        return None
    with connect(database) as conn:
        row = conn.execute(
            """
            SELECT sessions.user_id AS user_id, sessions.csrf_token AS csrf_token,
                   sessions.expires_at AS expires_at, users.username AS username
            FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        if parse_time(row["expires_at"]) < now_utc():
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None

        new_expiry = format_time(now_utc() + dt.timedelta(days=SESSION_LIFETIME_DAYS))
        conn.execute("UPDATE sessions SET expires_at = ? WHERE token = ?", (new_expiry, token))
        conn.commit()
        return {"user_id": int(row["user_id"]), "username": row["username"], "csrf_token": row["csrf_token"]}


def delete_session(database: Path, token: str) -> None:
    with connect(database) as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


def get_preferences(database: Path, user_id: int) -> dict[str, object]:
    with connect(database) as conn:
        row = conn.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return dict(DEFAULT_PREFERENCES)
        return {
            "theme": row["theme"],
            "auto_read": bool(row["auto_read"]),
            "last_category": row["last_category"],
            "focus_mistakes": bool(row["focus_mistakes"]),
            "random_mode": bool(row["random_mode"]),
        }


def set_preferences(database: Path, user_id: int, updates: dict[str, object]) -> dict[str, object]:
    current = get_preferences(database, user_id)
    for key in DEFAULT_PREFERENCES:
        if key in updates:
            current[key] = updates[key]

    if current["theme"] not in {"light", "dark"}:
        current["theme"] = "light"

    with connect(database) as conn:
        conn.execute(
            """
            INSERT INTO user_preferences (user_id, theme, auto_read, last_category, focus_mistakes, random_mode, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                theme = excluded.theme,
                auto_read = excluded.auto_read,
                last_category = excluded.last_category,
                focus_mistakes = excluded.focus_mistakes,
                random_mode = excluded.random_mode,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                current["theme"],
                int(bool(current["auto_read"])),
                current["last_category"],
                int(bool(current["focus_mistakes"])),
                int(bool(current["random_mode"])),
                format_time(now_utc()),
            ),
        )
        conn.commit()
    return current


def resolve_cli_user(database: Path, username: str | None) -> int:
    with connect(database) as conn:
        if username:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ?", (username.strip(),)
            ).fetchone()
            if not row:
                raise SystemExit(f"no such user: {username}")
            return int(row["id"])

        rows = conn.execute("SELECT id, username FROM users ORDER BY username").fetchall()
        if not rows:
            raise SystemExit(
                "no users yet - start the web app (python3 webapp.py) and register an account first"
            )
        if len(rows) > 1:
            names = ", ".join(row["username"] for row in rows)
            raise SystemExit(f"multiple users exist ({names}); pass --user NAME")
        return int(rows[0]["id"])


# ---------------------------------------------------------------------------
# Leitner step visualization (8 internal intervals -> 5 UI steps)
# ---------------------------------------------------------------------------


def step_for_box(box: int) -> int:
    for step_index, boxes in enumerate(LEITNER_STEP_BOXES, start=1):
        if box in boxes:
            return step_index
    return 1


def leitner_step_counts(database: Path, user_id: int) -> list[dict[str, int]]:
    with connect(database) as conn:
        rows = conn.execute(
            """
            SELECT COALESCE(ucp.box, 0) AS box, COUNT(*) AS n
            FROM cards
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            GROUP BY COALESCE(ucp.box, 0)
            """,
            (user_id,),
        ).fetchall()

    counts = [0, 0, 0, 0, 0]
    for row in rows:
        counts[step_for_box(int(row["box"])) - 1] += row["n"]
    return [{"step": index + 1, "count": counts[index]} for index in range(5)]


GRAMMAR_KEY_MAX = 300


def grammar_progress(database: Path, user_id: int) -> dict[str, dict[str, object]]:
    """Every grammar card the user has answered, keyed by card key."""
    with connect(database) as conn:
        rows = conn.execute(
            "SELECT card_key, box, due_at, mistakes FROM user_grammar_progress WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    return {
        row["card_key"]: {"box": row["box"], "step": step_for_box(row["box"]), "due_at": row["due_at"], "mistakes": row["mistakes"]}
        for row in rows
    }


def review_grammar_card(database: Path, user_id: int, card_key: str, remembered: bool) -> dict[str, object]:
    """Move one grammar card in the grammar Leitner box (same rules as words)."""
    card_key = card_key.strip()
    if not card_key or len(card_key) > GRAMMAR_KEY_MAX:
        raise ValueError("invalid grammar card key")
    with connect(database) as conn:
        current = conn.execute(
            "SELECT box, mistakes, direction FROM user_grammar_progress WHERE user_id = ? AND card_key = ?",
            (user_id, card_key),
        ).fetchone()
        state = dict(current) if current else {"box": 0, "mistakes": 0, "direction": 0}
        box, direction, mistakes, due_at = schedule(state, remembered)
        conn.execute(
            """
            INSERT INTO user_grammar_progress (user_id, card_key, box, due_at, mistakes, direction, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, card_key) DO UPDATE SET
                box = excluded.box, due_at = excluded.due_at, mistakes = excluded.mistakes,
                direction = excluded.direction, updated_at = excluded.updated_at
            """,
            (user_id, card_key, box, due_at, mistakes, direction, format_time(now_utc())),
        )
    return {"key": card_key, "box": box, "step": step_for_box(box), "due_at": due_at, "mistakes": mistakes}


# ---------------------------------------------------------------------------
# CSV import (shared vocabulary, no user scoping)
# ---------------------------------------------------------------------------


def normalize_row(row: dict[str, str], fallback_category: str) -> dict[str, str]:
    if None in row:
        raise ValueError("row has extra columns; quote fields that contain commas")

    lowered = {key.strip().lower(): (value or "").strip() for key, value in row.items()}

    luxembourgish = first_present(lowered, "luxembourgish", "lb", "word", "front", "sidea")
    translation = first_present(lowered, "translation", "english", "en", "meaning", "back", "sideb")
    category = first_present(lowered, "category", "deck", default=fallback_category)
    category_ids = first_present(lowered, "category_ids", "categories", "exam_categories")

    if not luxembourgish or not translation:
        raise ValueError("each row needs Luxembourgish text and a translation")

    return {
        "category": category,
        "category_ids": category_ids,
        "luxembourgish": luxembourgish,
        "translation": translation,
        "pronunciation": first_present(lowered, "pronunciation", "ipa", "audio_hint"),
        "example": first_present(lowered, "example", "sentence"),
        "note": first_present(lowered, "note", "notes"),
    }


def first_present(data: dict[str, str], *keys: str, default: str = "") -> str:
    for key in keys:
        value = data.get(key, "")
        if value:
            return value
    return default


def resolve_exam_categories(conn: sqlite3.Connection, row: dict[str, str]) -> list[str]:
    raw_values = []
    if row.get("category_ids"):
        raw_values.extend(split_categories(row["category_ids"]))
    raw_values.append(row["category"])

    resolved: list[str] = []
    for raw in raw_values:
        value = raw.strip()
        if not value:
            continue
        category_id = category_id_for(conn, value)
        if category_id and category_id not in resolved:
            resolved.append(category_id)
    return resolved


def split_categories(value: str) -> list[str]:
    return [part.strip() for part in value.replace("|", ";").replace(",", ";").split(";")]


def category_id_for(conn: sqlite3.Connection, value: str) -> str | None:
    lowered = value.casefold()
    if value in EXAM_CATEGORIES:
        return value
    if lowered.isdigit() and len(lowered) == 1:
        padded = lowered.zfill(2)
        if padded in EXAM_CATEGORIES:
            return padded

    row = conn.execute(
        """
        SELECT id FROM exam_categories
        WHERE lower(name) = lower(?)
        """,
        (value,),
    ).fetchone()
    return str(row["id"]) if row else None


def category_filter_clause(
    conn: sqlite3.Connection,
    category: str | None,
    params: list[object],
    table_alias: str = "cards",
) -> str:
    if not category:
        return ""
    if category == UNCATEGORIZED_ID or category.strip().casefold() == UNCATEGORIZED_NAME.casefold():
        return f"""
        NOT EXISTS (
            SELECT 1 FROM card_exam_categories cec
            WHERE cec.card_id = {table_alias}.id
        )
        """
    category_id = category_id_for(conn, category)
    if category_id:
        params.append(category_id)
        return f"""
        EXISTS (
            SELECT 1 FROM card_exam_categories cec
            WHERE cec.card_id = {table_alias}.id AND cec.category_id = ?
        )
        """
    params.append(category)
    return f"{table_alias}.category = ?"


def attach_exam_categories(
    conn: sqlite3.Connection,
    card_id: int,
    category_ids: list[str],
) -> None:
    for category_id in category_ids:
        conn.execute(
            """
            INSERT OR IGNORE INTO card_exam_categories (card_id, category_id)
            VALUES (?, ?)
            """,
            (card_id, category_id),
        )


def import_csv_rows(conn: sqlite3.Connection, reader: csv.DictReader, fallback_category: str) -> tuple[int, int, int]:
    inserted = 0
    updated = 0
    skipped = 0
    stamp = format_time(now_utc())

    for line_no, raw_row in enumerate(reader, start=2):
        try:
            row = normalize_row(raw_row, fallback_category)
        except ValueError as exc:
            skipped += 1
            print(f"Skipping line {line_no}: {exc}", file=sys.stderr)
            continue

        existing = conn.execute(
            """
            SELECT id FROM cards
            WHERE luxembourgish = ? AND translation = ?
            """,
            (row["luxembourgish"], row["translation"]),
        ).fetchone()
        category_ids = resolve_exam_categories(conn, row)

        if existing:
            conn.execute(
                """
                UPDATE cards
                SET category = ?, pronunciation = ?, example = ?, note = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    row["category"],
                    row["pronunciation"],
                    row["example"],
                    row["note"],
                    stamp,
                    existing["id"],
                ),
            )
            attach_exam_categories(conn, int(existing["id"]), category_ids)
            updated += 1
        else:
            cursor = conn.execute(
                """
                INSERT INTO cards (
                    category, luxembourgish, translation, pronunciation, example, note, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["category"],
                    row["luxembourgish"],
                    row["translation"],
                    row["pronunciation"],
                    row["example"],
                    row["note"],
                    stamp,
                    stamp,
                ),
            )
            attach_exam_categories(conn, int(cursor.lastrowid), category_ids)
            inserted += 1

    return inserted, updated, skipped


def import_csv(database: Path, csv_path: Path, fallback_category: str) -> None:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise SystemExit(f"{csv_path} is empty or has no header row")

        with connect(database) as conn:
            inserted, updated, skipped = import_csv_rows(conn, reader, fallback_category)

    print(f"Imported {inserted} new, updated {updated}, skipped {skipped}.")


def import_csv_text(database: Path, csv_text: str, fallback_category: str) -> dict[str, int]:
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")

    with connect(database) as conn:
        inserted, updated, skipped = import_csv_rows(conn, reader, fallback_category)

    return {"inserted": inserted, "updated": updated, "skipped": skipped}


# ---------------------------------------------------------------------------
# Per-user study state
# ---------------------------------------------------------------------------


def due_cards(
    conn: sqlite3.Connection,
    user_id: int,
    category: str | None,
    mistakes_only: bool,
    limit: int,
    random_any: bool = False,
) -> list[sqlite3.Row]:
    now = format_time(now_utc())
    clauses = []
    params: list[object] = [now, user_id]

    if category:
        clauses.append(category_filter_clause(conn, category, params, table_alias="merged"))
    if mistakes_only:
        clauses.append("merged.mistakes >= 3")
    if not random_any:
        clauses.append("merged.due_at <= ?")
        params.append(now)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_sql = "ORDER BY RANDOM()" if random_any else "ORDER BY merged.mistakes DESC, merged.due_at ASC"
    params.append(limit)

    return list(
        conn.execute(
            f"""
            SELECT * FROM (
                SELECT
                    cards.*,
                    COALESCE(ucp.box, 0) AS box,
                    COALESCE(ucp.due_at, ?) AS due_at,
                    COALESCE(ucp.mistakes, 0) AS mistakes,
                    COALESCE(ucp.direction, 0) AS direction
                FROM cards
                LEFT JOIN user_card_progress ucp
                    ON ucp.card_id = cards.id AND ucp.user_id = ?
            ) AS merged
            {where_sql}
            {order_sql}
            LIMIT ?
            """,
            params,
        )
    )


def audio_index() -> dict[str, str]:
    """Map each LOD headword (exact and lower-case) to its audio file name."""
    global _audio_index
    if _audio_index is None:
        index: dict[str, str] = {}
        # extra_audio.csv is written by fetch_missing_audio.py for study words
        # that the main export did not include.
        for csv_path in (LOD_DIR / "lod_vocabulary.csv", LOD_DIR / "extra_audio.csv"):
            if not csv_path.is_file():
                continue
            with csv_path.open(encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    word = (row.get("luxembourgish") or "").strip()
                    name = Path(row.get("audio_file") or "").name
                    if not word or not name or not (LOD_AUDIO_DIR / name).is_file():
                        continue
                    index.setdefault(word, name)
                    index.setdefault(word.lower(), name)
        _audio_index = index
    return _audio_index


def audio_url_for(word: str) -> str | None:
    index = audio_index()
    word = word.strip()
    name = index.get(word) or index.get(word.lower())
    return f"/audio/{name}" if name else None


def phrase_words(text: str) -> list[str]:
    """Split a phrase into words: 'Wéi geet et?' -> ['Wéi', 'geet', 'et']."""
    # Split on spaces and "/" only, so abbreviations like "W.e.g." stay whole.
    words = (part.strip("?!.,;:") for part in re.split(r"[\s/]+", text))
    return [word for word in words if word]


def tts_index() -> dict[str, str]:
    """Map card text to its computer-voice file name (tts_audio.csv)."""
    global _tts_index
    if _tts_index is None:
        index: dict[str, str] = {}
        csv_path = LOD_DIR / "tts_audio.csv"
        if csv_path.is_file():
            with csv_path.open(encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    text = (row.get("luxembourgish") or "").strip()
                    name = Path(row.get("audio_file") or "").name
                    if text and name and (LOD_AUDIO_DIR / name).is_file():
                        index[text] = name
        _tts_index = index
    return _tts_index


def card_audio(text: str) -> tuple[list[str], bool]:
    """Audio URLs for a card, and whether they are computer voice."""
    whole = audio_url_for(text)
    if whole:
        return [whole], False
    tts = tts_index().get(text.strip())
    if tts:
        return [f"/audio/{tts}"], True
    words = phrase_words(text)
    if len(words) < 2:
        return [], False
    urls = [audio_url_for(word) for word in words]
    return (urls, False) if all(urls) else ([], False)


def audio_urls_for(text: str) -> list[str]:
    return card_audio(text)[0]


def lod_entry_for(text: str) -> dict | None:
    """The lod.lu entry whose recording the card plays, if any."""
    url = audio_url_for(text)
    if not url:
        return None
    article_id = url.rsplit("/", 1)[-1].removesuffix(".m4a")
    if article_id not in _lod_entries:
        raw_path = LOD_RAW_DIR / f"{article_id}.json"
        try:
            _lod_entries[article_id] = json.loads(raw_path.read_text(encoding="utf-8")).get("entry")
        except (OSError, ValueError):
            _lod_entries[article_id] = None
    return _lod_entries[article_id]


def word_types() -> dict[str, dict[str, str]]:
    """Hand-checked types for words lod.lu does not list in that form."""
    global _word_types
    if _word_types is None:
        types: dict[str, dict[str, str]] = {}
        if WORD_TYPES_CSV.is_file():
            with WORD_TYPES_CSV.open(encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    if row.get("luxembourgish"):
                        types[row["luxembourgish"].strip()] = row
        _word_types = types
    return _word_types


def word_info(text: str) -> dict[str, object]:
    """Type, gender and the extra forms spoken in the lod.lu recording."""
    info: dict[str, object] = {"type": "", "gender": "", "forms": [], "forms_label": "", "type_note": ""}
    manual = word_types().get(text.strip())
    if manual:
        info.update(type=manual.get("type", ""), gender=manual.get("gender", ""), type_note=manual.get("note", ""))
        return info
    entry = lod_entry_for(text)
    if entry:
        structures = entry.get("microStructures") or [{}]
        label = structures[0].get("partOfSpeechLabel") or entry.get("partOfSpeech") or ""
        pos, _, gender = label.partition("+")
        info["type"] = POS_LABELS.get(pos, pos.lower())
        info["gender"] = GENDER_LABELS.get(gender, "") if info["type"] == "noun" else ""
        spoken = [form.strip() for form in (entry.get("audioString") or "").split(",") if form.strip()]
        head = text.strip().lower()
        info["forms"] = [form for form in spoken if form.lower() != head and form.lower() != (entry.get("lemma") or "").lower()]
        info["forms_label"] = FORMS_LABELS.get(info["type"], "also")
        return info
    if len(phrase_words(text)) > 1:
        info["type"] = "phrase"
    return info


def row_to_card(card: sqlite3.Row) -> dict[str, object]:
    front, back = card_front_back(card)
    audio_urls, audio_tts = card_audio(card["luxembourgish"])
    return {
        "id": card["id"],
        "category": card["category"],
        "luxembourgish": card["luxembourgish"],
        "translation": card["translation"],
        "pronunciation": card["pronunciation"],
        "example": card["example"],
        "note": card["note"],
        "audio_urls": audio_urls,
        "audio_tts": audio_tts,
        "word": word_info(card["luxembourgish"]),
        "box": card["box"],
        "step": step_for_box(int(card["box"])),
        "due_at": card["due_at"],
        "mistakes": card["mistakes"],
        "direction": card["direction"],
        "front": front,
        "back": back,
    }


def get_due_card(
    database: Path,
    user_id: int,
    category: str | None = None,
    mistakes_only: bool = False,
    random_any: bool = False,
) -> dict[str, object] | None:
    with connect(database) as conn:
        cards = due_cards(conn, user_id, category, mistakes_only, 25, random_any)
        if not cards:
            return None
        return row_to_card(random.choice(cards))


def review_card(database: Path, user_id: int, card_id: int, remembered: bool) -> dict[str, object]:
    with connect(database) as conn:
        card_exists = conn.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not card_exists:
            raise KeyError(f"card {card_id} was not found")

        progress_row = conn.execute(
            "SELECT box, direction, mistakes FROM user_card_progress WHERE user_id = ? AND card_id = ?",
            (user_id, card_id),
        ).fetchone()
        progress = dict(progress_row) if progress_row else {"box": 0, "direction": 0, "mistakes": 0}

        box, direction, mistakes, due_at = schedule(progress, remembered)
        stamp = format_time(now_utc())
        conn.execute(
            """
            INSERT INTO user_card_progress (user_id, card_id, box, due_at, mistakes, direction, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, card_id) DO UPDATE SET
                box = excluded.box,
                due_at = excluded.due_at,
                mistakes = excluded.mistakes,
                direction = excluded.direction,
                updated_at = excluded.updated_at
            """,
            (user_id, card_id, box, due_at, mistakes, direction, stamp),
        )
        conn.commit()

        updated = conn.execute(
            """
            SELECT
                cards.*,
                COALESCE(ucp.box, 0) AS box,
                COALESCE(ucp.due_at, ?) AS due_at,
                COALESCE(ucp.mistakes, 0) AS mistakes,
                COALESCE(ucp.direction, 0) AS direction
            FROM cards
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            WHERE cards.id = ?
            """,
            (format_time(now_utc()), user_id, card_id),
        ).fetchone()
        return row_to_card(updated)


def stats_rows(database: Path, user_id: int) -> list[dict[str, object]]:
    now = format_time(now_utc())
    with connect(database) as conn:
        rows = conn.execute(
            """
            SELECT
                ec.id AS id,
                ec.name AS category,
                COUNT(DISTINCT cards.id) AS total,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.due_at, ?) <= ? THEN 1 ELSE 0 END), 0) AS due,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.mistakes, 0) >= 3 THEN 1 ELSE 0 END), 0) AS difficult,
                COALESCE(ROUND(AVG(COALESCE(ucp.box, 0)), 1), 0) AS average_box
            FROM exam_categories ec
            LEFT JOIN card_exam_categories cec ON cec.category_id = ec.id
            LEFT JOIN cards ON cards.id = cec.card_id
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            GROUP BY ec.id, ec.name, ec.sort_order
            ORDER BY ec.sort_order
            """,
            (now, now, user_id),
        ).fetchall()
        result = [dict(row) for row in rows]

        uncategorized = conn.execute(
            """
            SELECT
                COUNT(DISTINCT cards.id) AS total,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.due_at, ?) <= ? THEN 1 ELSE 0 END), 0) AS due,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.mistakes, 0) >= 3 THEN 1 ELSE 0 END), 0) AS difficult,
                COALESCE(ROUND(AVG(COALESCE(ucp.box, 0)), 1), 0) AS average_box
            FROM cards
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            WHERE cards.id NOT IN (SELECT card_id FROM card_exam_categories)
            """,
            (now, now, user_id),
        ).fetchone()
        if uncategorized["total"]:
            result.append(
                {
                    "id": UNCATEGORIZED_ID,
                    "category": UNCATEGORIZED_NAME,
                    "total": uncategorized["total"],
                    "due": uncategorized["due"],
                    "difficult": uncategorized["difficult"],
                    "average_box": uncategorized["average_box"],
                }
            )
        return result


def overall_stats(database: Path, user_id: int) -> dict[str, object]:
    now = format_time(now_utc())
    with connect(database) as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.due_at, ?) <= ? THEN 1 ELSE 0 END), 0) AS due,
                COALESCE(SUM(CASE WHEN COALESCE(ucp.mistakes, 0) >= 3 THEN 1 ELSE 0 END), 0) AS difficult
            FROM cards
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            """,
            (now, now, user_id),
        ).fetchone()
        return dict(row)


def exam_review_deadline() -> dt.datetime | None:
    value = os.environ.get(EXAM_DATE_ENV, DEFAULT_EXAM_DATE).strip()
    if not value:
        return None
    try:
        exam_day = dt.datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        print(f"warning: {EXAM_DATE_ENV}={value!r} is not YYYY-MM-DD; exam date ignored", file=sys.stderr)
        return None
    # Last review slot: 06:00 UTC on the day before the exam.
    return exam_day - dt.timedelta(days=1) + dt.timedelta(hours=6)


def schedule(card: sqlite3.Row | dict[str, object], remembered: bool) -> tuple[int, int, int, str]:
    current_box = int(card["box"])
    direction = int(card["direction"])
    mistakes = int(card["mistakes"])
    current_time = now_utc()

    if not remembered:
        return 0, direction, mistakes + 1, format_time(current_time + RELEARN_DELAY)

    next_box = next_box_after(current_box)
    if current_box >= REVERSE_FROM_BOX:
        direction = 1 - direction

    due_at = current_time + dt.timedelta(days=next_box or 1)
    deadline = exam_review_deadline()
    if deadline is not None and current_time < deadline < due_at:
        due_at = deadline

    return next_box, direction, max(0, mistakes - 1), format_time(due_at)


def next_box_after(current_box: int) -> int:
    if current_box not in BOX_DAYS:
        return 1
    index = BOX_DAYS.index(current_box)
    if index == len(BOX_DAYS) - 1:
        return BOX_DAYS[-1]
    return BOX_DAYS[index + 1]


def prompt_for_result() -> bool | None:
    while True:
        answer = input("[y] remembered, [n] missed, [q] quit: ").strip().lower()
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        if answer in {"q", "quit", "exit"}:
            return None
        print("Please enter y, n, or q.")


def study(database: Path, user_id: int, category: str | None, mistakes_only: bool, limit: int, shuffle: bool) -> None:
    with connect(database) as conn:
        cards = due_cards(conn, user_id, category, mistakes_only, limit)
        if shuffle:
            random.shuffle(cards)

        if not cards:
            print("No cards are due.")
            return

        reviewed = 0
        for index, card in enumerate(cards, start=1):
            front, back = card_front_back(card)
            print()
            print(
                f"{index}/{len(cards)}  {card['category']}  step={step_for_box(int(card['box']))}"
                f"  mistakes={card['mistakes']}"
            )
            print(f"Q: {front}")
            if card["pronunciation"]:
                print(f"Pronunciation: {card['pronunciation']}")
            input("Press Enter to reveal...")
            print(f"A: {back}")
            if card["example"]:
                print(f"Example: {card['example']}")
            if card["note"]:
                print(f"Note: {card['note']}")

            remembered = prompt_for_result()
            if remembered is None:
                break

            box, direction, mistakes, due_at = schedule(card, remembered)
            stamp = format_time(now_utc())
            conn.execute(
                """
                INSERT INTO user_card_progress (user_id, card_id, box, due_at, mistakes, direction, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, card_id) DO UPDATE SET
                    box = excluded.box,
                    due_at = excluded.due_at,
                    mistakes = excluded.mistakes,
                    direction = excluded.direction,
                    updated_at = excluded.updated_at
                """,
                (user_id, card["id"], box, due_at, mistakes, direction, stamp),
            )
            conn.commit()
            reviewed += 1

        print(f"Reviewed {reviewed} card(s).")


def card_front_back(card: sqlite3.Row | dict[str, object]) -> tuple[str, str]:
    if int(card["direction"]) == 0:
        return card["luxembourgish"], card["translation"]
    return card["translation"], card["luxembourgish"]


def stats(database: Path, user_id: int) -> None:
    rows = stats_rows(database, user_id)
    if not rows:
        print("No cards imported yet.")
        return

    print("Category | Total | Due | Difficult")
    print("-" * 35)
    for row in rows:
        print(f"{row['category']} | {row['total']} | {row['due'] or 0} | {row['difficult'] or 0}")

    overall = overall_stats(database, user_id)
    print("-" * 35)
    print(f"All cards | {overall['total']} | {overall['due'] or 0} | {overall['difficult'] or 0}")


def export_csv(database: Path, csv_path: Path, user_id: int) -> None:
    with connect(database) as conn, csv_path.open("w", encoding="utf-8", newline="") as file:
        fields = [
            "category",
            "category_ids",
            "luxembourgish",
            "translation",
            "pronunciation",
            "example",
            "note",
            "box",
            "due_at",
            "mistakes",
            "direction",
        ]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        now = format_time(now_utc())
        for row in conn.execute(
            """
            SELECT
                cards.category,
                COALESCE(GROUP_CONCAT(DISTINCT cec.category_id), '') AS category_ids,
                cards.luxembourgish,
                cards.translation,
                cards.pronunciation,
                cards.example,
                cards.note,
                COALESCE(ucp.box, 0) AS box,
                COALESCE(ucp.due_at, ?) AS due_at,
                COALESCE(ucp.mistakes, 0) AS mistakes,
                COALESCE(ucp.direction, 0) AS direction
            FROM cards
            LEFT JOIN card_exam_categories cec ON cec.card_id = cards.id
            LEFT JOIN user_card_progress ucp ON ucp.card_id = cards.id AND ucp.user_id = ?
            GROUP BY cards.id
            ORDER BY lower(cards.luxembourgish), cards.translation
            """,
            (now, user_id),
        ):
            writer.writerow(dict(row))
    print(f"Exported cards to {csv_path}.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BrainWave spaced-repetition vocabulary trainer")
    parser.add_argument("--db", type=Path, default=DEFAULT_DATABASE, help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import", help="import cards from a UTF-8 CSV file")
    import_parser.add_argument("csv", type=Path)
    import_parser.add_argument("--category", default="Luxembourgish", help="default category if CSV omits one")

    study_parser = subparsers.add_parser("study", help="review due cards")
    study_parser.add_argument("--user", help="username (defaults to the sole existing user)")
    study_parser.add_argument("--category", help="review one category only")
    study_parser.add_argument("--mistakes", action="store_true", help="review cards with at least 3 mistakes")
    study_parser.add_argument("--limit", type=int, default=30)
    study_parser.add_argument("--ordered", action="store_true", help="do not shuffle due cards")

    stats_parser = subparsers.add_parser("stats", help="show card counts by category")
    stats_parser.add_argument("--user", help="username (defaults to the sole existing user)")

    export_parser = subparsers.add_parser("export", help="export cards and progress to CSV")
    export_parser.add_argument("csv", type=Path)
    export_parser.add_argument("--user", help="username (defaults to the sole existing user)")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "import":
        import_csv(args.db, args.csv, args.category)
    elif args.command == "study":
        user_id = resolve_cli_user(args.db, args.user)
        study(args.db, user_id, args.category, args.mistakes, args.limit, not args.ordered)
    elif args.command == "stats":
        user_id = resolve_cli_user(args.db, args.user)
        stats(args.db, user_id)
    elif args.command == "export":
        user_id = resolve_cli_user(args.db, args.user)
        export_csv(args.db, args.csv, user_id)
    else:
        parser.error(f"unknown command {args.command}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
