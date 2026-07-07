#!/usr/bin/env python3
"""BrainWave: small spaced-repetition trainer for vocabulary CSV files."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import random
import sqlite3
import sys
from pathlib import Path


BOX_DAYS = [0, 1, 3, 7, 15, 30, 60, 120]
DEFAULT_DATABASE = Path("brainwave.db")


SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY,
    category TEXT NOT NULL,
    luxembourgish TEXT NOT NULL,
    translation TEXT NOT NULL,
    pronunciation TEXT NOT NULL DEFAULT '',
    example TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    box INTEGER NOT NULL DEFAULT 0,
    due_at TEXT NOT NULL,
    mistakes INTEGER NOT NULL DEFAULT 0,
    direction INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(category, luxembourgish, translation)
);

CREATE INDEX IF NOT EXISTS idx_cards_due ON cards(category, due_at);
CREATE INDEX IF NOT EXISTS idx_cards_mistakes ON cards(mistakes);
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
    conn.executescript(SCHEMA)
    return conn


def normalize_row(row: dict[str, str], fallback_category: str) -> dict[str, str]:
    if None in row:
        raise ValueError("row has extra columns; quote fields that contain commas")

    lowered = {key.strip().lower(): (value or "").strip() for key, value in row.items()}

    luxembourgish = first_present(lowered, "luxembourgish", "lb", "word", "front", "sidea")
    translation = first_present(lowered, "translation", "english", "en", "meaning", "back", "sideb")
    category = first_present(lowered, "category", "deck", default=fallback_category)

    if not luxembourgish or not translation:
        raise ValueError("each row needs Luxembourgish text and a translation")

    return {
        "category": category,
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


def import_csv(database: Path, csv_path: Path, fallback_category: str) -> None:
    inserted = 0
    updated = 0
    skipped = 0
    stamp = format_time(now_utc())

    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise SystemExit(f"{csv_path} is empty or has no header row")

        with connect(database) as conn:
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
                    WHERE category = ? AND luxembourgish = ? AND translation = ?
                    """,
                    (row["category"], row["luxembourgish"], row["translation"]),
                ).fetchone()

                if existing:
                    conn.execute(
                        """
                        UPDATE cards
                        SET pronunciation = ?, example = ?, note = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            row["pronunciation"],
                            row["example"],
                            row["note"],
                            stamp,
                            existing["id"],
                        ),
                    )
                    updated += 1
                else:
                    conn.execute(
                        """
                        INSERT INTO cards (
                            category, luxembourgish, translation, pronunciation,
                            example, note, due_at, created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                            stamp,
                        ),
                    )
                    inserted += 1

    print(f"Imported {inserted} new, updated {updated}, skipped {skipped}.")


def due_cards(
    conn: sqlite3.Connection,
    category: str | None,
    mistakes_only: bool,
    limit: int,
) -> list[sqlite3.Row]:
    clauses = ["due_at <= ?"]
    params: list[object] = [format_time(now_utc())]

    if category:
        clauses.append("category = ?")
        params.append(category)
    if mistakes_only:
        clauses.append("mistakes >= 3")

    params.append(limit)
    return list(
        conn.execute(
            f"""
            SELECT * FROM cards
            WHERE {" AND ".join(clauses)}
            ORDER BY mistakes DESC, due_at ASC
            LIMIT ?
            """,
            params,
        )
    )


def row_to_card(card: sqlite3.Row) -> dict[str, object]:
    front, back = card_front_back(card)
    return {
        "id": card["id"],
        "category": card["category"],
        "luxembourgish": card["luxembourgish"],
        "translation": card["translation"],
        "pronunciation": card["pronunciation"],
        "example": card["example"],
        "note": card["note"],
        "box": card["box"],
        "due_at": card["due_at"],
        "mistakes": card["mistakes"],
        "direction": card["direction"],
        "front": front,
        "back": back,
    }


def get_due_card(
    database: Path,
    category: str | None = None,
    mistakes_only: bool = False,
) -> dict[str, object] | None:
    with connect(database) as conn:
        cards = due_cards(conn, category, mistakes_only, 25)
        if not cards:
            return None
        return row_to_card(random.choice(cards))


def review_card(database: Path, card_id: int, remembered: bool) -> dict[str, object]:
    with connect(database) as conn:
        card = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        if not card:
            raise KeyError(f"card {card_id} was not found")

        box, direction, mistakes, due_at = schedule(card, remembered)
        conn.execute(
            """
            UPDATE cards
            SET box = ?, direction = ?, mistakes = ?, due_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (box, direction, mistakes, due_at, format_time(now_utc()), card_id),
        )
        conn.commit()

        updated = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        return row_to_card(updated)


def stats_rows(database: Path) -> list[dict[str, object]]:
    with connect(database) as conn:
        rows = conn.execute(
            """
            SELECT
                category,
                COUNT(*) AS total,
                SUM(CASE WHEN due_at <= ? THEN 1 ELSE 0 END) AS due,
                SUM(CASE WHEN mistakes >= 3 THEN 1 ELSE 0 END) AS difficult,
                ROUND(AVG(box), 1) AS average_box
            FROM cards
            GROUP BY category
            ORDER BY category
            """,
            (format_time(now_utc()),),
        ).fetchall()
        return [dict(row) for row in rows]


def schedule(card: sqlite3.Row, remembered: bool) -> tuple[int, int, int, str]:
    current_box = int(card["box"])
    direction = int(card["direction"])
    mistakes = int(card["mistakes"])
    current_time = now_utc()

    if not remembered:
        return 0, direction, mistakes + 1, format_time(current_time + dt.timedelta(hours=6))

    next_box = next_box_after(current_box)
    if next_box == 120 and current_box == 120:
        direction = 1 - direction

    return (
        next_box,
        direction,
        mistakes,
        format_time(current_time + dt.timedelta(days=next_box or 1)),
    )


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


def study(database: Path, category: str | None, mistakes_only: bool, limit: int, shuffle: bool) -> None:
    with connect(database) as conn:
        cards = due_cards(conn, category, mistakes_only, limit)
        if shuffle:
            random.shuffle(cards)

        if not cards:
            print("No cards are due.")
            return

        reviewed = 0
        for index, card in enumerate(cards, start=1):
            front, back = card_front_back(card)
            print()
            print(f"{index}/{len(cards)}  {card['category']}  box={card['box']}  mistakes={card['mistakes']}")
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
            conn.execute(
                """
                UPDATE cards
                SET box = ?, direction = ?, mistakes = ?, due_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (box, direction, mistakes, due_at, format_time(now_utc()), card["id"]),
            )
            conn.commit()
            reviewed += 1

        print(f"Reviewed {reviewed} card(s).")


def card_front_back(card: sqlite3.Row) -> tuple[str, str]:
    if int(card["direction"]) == 0:
        return card["luxembourgish"], card["translation"]
    return card["translation"], card["luxembourgish"]


def stats(database: Path) -> None:
    rows = stats_rows(database)
    if not rows:
        print("No cards imported yet.")
        return

    print("Category | Total | Due | Difficult")
    print("-" * 35)
    for row in rows:
        print(f"{row['category']} | {row['total']} | {row['due'] or 0} | {row['difficult'] or 0}")


def export_csv(database: Path, csv_path: Path) -> None:
    with connect(database) as conn, csv_path.open("w", encoding="utf-8", newline="") as file:
        fields = [
            "category",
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
        for row in conn.execute(f"SELECT {', '.join(fields)} FROM cards ORDER BY category, luxembourgish"):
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
    study_parser.add_argument("--category", help="review one category only")
    study_parser.add_argument("--mistakes", action="store_true", help="review cards with at least 3 mistakes")
    study_parser.add_argument("--limit", type=int, default=30)
    study_parser.add_argument("--ordered", action="store_true", help="do not shuffle due cards")

    subparsers.add_parser("stats", help="show card counts by category")

    export_parser = subparsers.add_parser("export", help="export cards and progress to CSV")
    export_parser.add_argument("csv", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "import":
        import_csv(args.db, args.csv, args.category)
    elif args.command == "study":
        study(args.db, args.category, args.mistakes, args.limit, not args.ordered)
    elif args.command == "stats":
        stats(args.db)
    elif args.command == "export":
        export_csv(args.db, args.csv)
    else:
        parser.error(f"unknown command {args.command}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
