import datetime as dt
import sqlite3
import tempfile
import unittest
from pathlib import Path

import brainwave


class BrainWaveTests(unittest.TestCase):
    def test_normalize_accepts_aliases(self):
        row = brainwave.normalize_row(
            {"deck": "Basics", "lb": "Moien", "en": "hello"},
            "Luxembourgish",
        )

        self.assertEqual(row["category"], "Basics")
        self.assertEqual(row["luxembourgish"], "Moien")
        self.assertEqual(row["translation"], "hello")

    def test_schedule_missed_resets_box_and_counts_mistake(self):
        card = fake_card(box=30, mistakes=2, direction=0)

        box, direction, mistakes, due_at = brainwave.schedule(card, remembered=False)

        self.assertEqual(box, 0)
        self.assertEqual(direction, 0)
        self.assertEqual(mistakes, 3)
        self.assertGreater(brainwave.parse_time(due_at), brainwave.now_utc())

    def test_schedule_remembered_moves_to_next_box(self):
        card = fake_card(box=7, mistakes=0, direction=0)

        box, direction, mistakes, _ = brainwave.schedule(card, remembered=True)

        self.assertEqual(box, 15)
        self.assertEqual(direction, 0)
        self.assertEqual(mistakes, 0)

    def test_import_csv_inserts_and_updates_without_losing_progress(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            db = temp_path / "brainwave.db"
            csv_file = temp_path / "words.csv"
            csv_file.write_text(
                "category,luxembourgish,translation,note\n"
                "Basics,Moien,hello,first\n",
                encoding="utf-8",
            )

            brainwave.import_csv(db, csv_file, "Fallback")
            with brainwave.connect(db) as conn:
                conn.execute("UPDATE cards SET box = 7, mistakes = 2")
                conn.commit()

            csv_file.write_text(
                "category,luxembourgish,translation,note\n"
                "Basics,Moien,hello,updated\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            with brainwave.connect(db) as conn:
                row = conn.execute("SELECT box, mistakes, note FROM cards").fetchone()

            self.assertEqual(row["box"], 7)
            self.assertEqual(row["mistakes"], 2)
            self.assertEqual(row["note"], "updated")


def fake_card(box, mistakes, direction):
    return {
        "box": box,
        "mistakes": mistakes,
        "direction": direction,
    }


if __name__ == "__main__":
    unittest.main()
