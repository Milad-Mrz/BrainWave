import datetime as dt
import os
import sqlite3
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import brainwave


class BrainWaveTests(unittest.TestCase):
    def test_normalize_accepts_aliases(self):
        row = brainwave.normalize_row(
            {"deck": "Basics", "lb": "Moien", "en": "hello", "category_ids": "01;04"},
            "Luxembourgish",
        )

        self.assertEqual(row["category"], "Basics")
        self.assertEqual(row["category_ids"], "01;04")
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
        self.assertEqual(direction, 1)
        self.assertEqual(mistakes, 0)

    def test_schedule_keeps_direction_for_new_cards(self):
        card = fake_card(box=0, mistakes=0, direction=0)

        box, direction, _, _ = brainwave.schedule(card, remembered=True)

        self.assertEqual(box, 1)
        self.assertEqual(direction, 0)

    def test_schedule_flips_direction_from_first_box(self):
        card = fake_card(box=1, mistakes=0, direction=0)

        box, direction, _, _ = brainwave.schedule(card, remembered=True)

        self.assertEqual(box, 3)
        self.assertEqual(direction, 1)

    def test_schedule_missed_card_comes_back_in_same_session(self):
        card = fake_card(box=7, mistakes=0, direction=1)

        _, direction, _, due_at = brainwave.schedule(card, remembered=False)

        delay = brainwave.parse_time(due_at) - brainwave.now_utc()
        self.assertLessEqual(delay, dt.timedelta(minutes=10))
        self.assertGreater(delay, dt.timedelta(minutes=9))
        self.assertEqual(direction, 1)

    def test_schedule_caps_due_date_before_exam(self):
        exam = (brainwave.now_utc() + dt.timedelta(days=5)).strftime("%Y-%m-%d")
        card = fake_card(box=7, mistakes=0, direction=0)

        with mock.patch.dict(os.environ, {brainwave.EXAM_DATE_ENV: exam}):
            _, _, _, due_at = brainwave.schedule(card, remembered=True)
            deadline = brainwave.exam_review_deadline()

        self.assertEqual(brainwave.parse_time(due_at), deadline)

    def test_word_info_gives_type_gender_and_spoken_forms(self):
        info = brainwave.word_info("Aarbecht")
        self.assertEqual(info["type"], "noun")
        self.assertEqual(info["gender"], "f.")
        self.assertEqual(info["forms"], ["Aarbechten"])
        self.assertEqual(info["forms_label"], "plural")
        verb = brainwave.word_info("kafen")
        self.assertEqual(verb["type"], "verb")
        self.assertEqual(verb["gender"], "")
        self.assertIn("kaaft", verb["forms"])

    def test_word_info_uses_hand_checked_types_and_phrases(self):
        self.assertEqual(brainwave.word_info("Kanner")["type"], "noun (plural)")
        self.assertEqual(brainwave.word_info("Fotoe maachen")["type"], "phrase")

    def test_card_audio_prefers_real_recording_then_computer_voice(self):
        urls, tts = brainwave.card_audio("Aarbecht")
        self.assertEqual((urls, tts), (["/audio/AARBECHT1.m4a"], False))
        urls, tts = brainwave.card_audio("Kanner")
        self.assertTrue(tts)
        self.assertEqual(len(urls), 1)
        self.assertTrue(urls[0].startswith("/audio/TTS_"))

    def test_audio_url_uses_lod_recordings(self):
        with tempfile.TemporaryDirectory() as tmp:
            lod_dir = Path(tmp)
            (lod_dir / "audio").mkdir()
            (lod_dir / "audio" / "MOIEN1.m4a").write_bytes(b"x")
            (lod_dir / "lod_vocabulary.csv").write_text(
                "luxembourgish,audio_file\nMoien,audio/MOIEN1.m4a\nNeen,audio/MISSING.m4a\n",
                encoding="utf-8",
            )
            with mock.patch.object(brainwave, "LOD_DIR", lod_dir), \
                    mock.patch.object(brainwave, "LOD_AUDIO_DIR", lod_dir / "audio"), \
                    mock.patch.object(brainwave, "_audio_index", None), \
                    mock.patch.object(brainwave, "_tts_index", None):
                self.assertEqual(brainwave.audio_url_for("Moien"), "/audio/MOIEN1.m4a")
                self.assertEqual(brainwave.audio_url_for(" moien "), "/audio/MOIEN1.m4a")
                self.assertIsNone(brainwave.audio_url_for("Neen"))
                self.assertEqual(brainwave.audio_urls_for("Moien"), ["/audio/MOIEN1.m4a"])
                self.assertEqual(brainwave.audio_urls_for("Moien, moien!"), ["/audio/MOIEN1.m4a"] * 2)
                self.assertEqual(brainwave.audio_urls_for("Moien Neen"), [])

    def test_schedule_ignores_invalid_exam_date(self):
        card = fake_card(box=7, mistakes=0, direction=0)

        with mock.patch.dict(os.environ, {brainwave.EXAM_DATE_ENV: "06/01/2027"}), \
                mock.patch("sys.stderr"):
            box, _, _, due_at = brainwave.schedule(card, remembered=True)

        self.assertEqual(box, 15)
        delay = brainwave.parse_time(due_at) - brainwave.now_utc()
        self.assertGreater(delay, dt.timedelta(days=14))

    def test_schedule_ignores_exam_date_when_disabled_or_past(self):
        card = fake_card(box=7, mistakes=0, direction=0)
        for value in ("", "2000-01-01"):
            with mock.patch.dict(os.environ, {brainwave.EXAM_DATE_ENV: value}):
                _, _, _, due_at = brainwave.schedule(card, remembered=True)
            delay = brainwave.parse_time(due_at) - brainwave.now_utc()
            self.assertGreater(delay, dt.timedelta(days=14))

    def test_schedule_remembered_decreases_mistake_count(self):
        card = fake_card(box=7, mistakes=3, direction=0)

        _, _, mistakes, _ = brainwave.schedule(card, remembered=True)

        self.assertEqual(mistakes, 2)

    def test_schedule_remembered_does_not_go_below_zero_mistakes(self):
        card = fake_card(box=7, mistakes=0, direction=0)

        _, _, mistakes, _ = brainwave.schedule(card, remembered=True)

        self.assertEqual(mistakes, 0)

    def test_step_for_box_maps_eight_boxes_into_five_steps(self):
        self.assertEqual(brainwave.step_for_box(0), 1)
        self.assertEqual(brainwave.step_for_box(1), 2)
        self.assertEqual(brainwave.step_for_box(3), 2)
        self.assertEqual(brainwave.step_for_box(7), 3)
        self.assertEqual(brainwave.step_for_box(15), 3)
        self.assertEqual(brainwave.step_for_box(30), 4)
        self.assertEqual(brainwave.step_for_box(60), 4)
        self.assertEqual(brainwave.step_for_box(120), 5)

    def test_import_csv_updates_card_text_without_touching_progress(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,luxembourgish,translation,note\n"
                "Basics,Moien,hello,first\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")
            with brainwave.connect(db) as conn:
                card_id = conn.execute("SELECT id FROM cards").fetchone()["id"]
            reviewed = brainwave.review_card(db, user_id, card_id, remembered=True)
            self.assertEqual(reviewed["box"], 1)

            csv_file.write_text(
                "category,luxembourgish,translation,note\n"
                "Basics,Moien,hello,updated\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            with brainwave.connect(db) as conn:
                row = conn.execute("SELECT note FROM cards WHERE id = ?", (card_id,)).fetchone()
                progress = conn.execute(
                    "SELECT box FROM user_card_progress WHERE user_id = ? AND card_id = ?",
                    (user_id, card_id),
                ).fetchone()

            self.assertEqual(row["note"], "updated")
            self.assertEqual(progress["box"], 1)

    def test_import_csv_merges_duplicate_fronts_and_maps_exam_categories(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,category_ids,luxembourgish,translation,note\n"
                "Basics,,Moien,hello,starter\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            csv_file.write_text(
                "category,category_ids,luxembourgish,translation,note\n"
                "Introduction & Personal Background,01;04,Moien,hello,official\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            with brainwave.connect(db) as conn:
                total = conn.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
                mapped = conn.execute(
                    "SELECT category_id FROM card_exam_categories ORDER BY category_id"
                ).fetchall()
                row = conn.execute("SELECT category, note FROM cards").fetchone()

            self.assertEqual(total, 1)
            self.assertEqual([item["category_id"] for item in mapped], ["01", "04"])
            self.assertEqual(row["category"], "Introduction & Personal Background")
            self.assertEqual(row["note"], "official")

    def test_stats_rows_reports_official_category_progress(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,category_ids,luxembourgish,translation\n"
                "Languages,04,Sprooch,language\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")
            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")

            rows = brainwave.stats_rows(db, user_id)
            languages = next(row for row in rows if row["id"] == "04")

            self.assertEqual(languages["category"], "Languages")
            self.assertEqual(languages["total"], 1)

    def test_stats_rows_surfaces_uncategorized_cards(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,luxembourgish,translation\n"
                "Basics,Moien,hello\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")
            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")

            rows = brainwave.stats_rows(db, user_id)
            uncategorized = next(row for row in rows if row["id"] == brainwave.UNCATEGORIZED_ID)

            self.assertEqual(uncategorized["category"], brainwave.UNCATEGORIZED_NAME)
            self.assertEqual(uncategorized["total"], 1)

            overall = brainwave.overall_stats(db, user_id)
            self.assertEqual(overall["total"], 1)

    def test_overall_stats_does_not_double_count_multi_category_cards(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,category_ids,luxembourgish,translation\n"
                "Introduction & Personal Background,01;04,Moien,hello\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")
            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")

            overall = brainwave.overall_stats(db, user_id)
            self.assertEqual(overall["total"], 1)

    def test_fresh_database_never_takes_the_legacy_migration_path(self):
        with temp_db() as db:
            with brainwave.connect(db) as conn:
                cols = {row["name"] for row in conn.execute("PRAGMA table_info(cards)")}
            self.assertNotIn("box", cols)
            self.assertFalse(Path(str(db) + ".pre-multiuser-backup").exists())

    def test_migration_preserves_progress_and_attaches_to_first_user(self):
        with temp_db() as db:
            make_legacy_shaped_database(db)

            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")

            with brainwave.connect(db) as conn:
                cols = {row["name"] for row in conn.execute("PRAGMA table_info(cards)")}
                self.assertNotIn("box", cols)

                card_count = conn.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
                self.assertEqual(card_count, 2)

                progress = {
                    row["card_id"]: (row["box"], row["mistakes"])
                    for row in conn.execute(
                        "SELECT card_id, box, mistakes FROM user_card_progress WHERE user_id = ? ORDER BY card_id",
                        (user_id,),
                    )
                }
                self.assertEqual(progress, {1: (7, 2), 2: (0, 0)})

                legacy_table = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'legacy_card_progress'"
                ).fetchone()
                self.assertIsNone(legacy_table)

            self.assertTrue(Path(str(db) + ".pre-multiuser-backup").exists())

            # A second user must not inherit any of the migrated progress.
            second_user_id = brainwave.create_user(db, "second", "correcthorsebattery")
            with brainwave.connect(db) as conn:
                second_progress = conn.execute(
                    "SELECT COUNT(*) FROM user_card_progress WHERE user_id = ?", (second_user_id,)
                ).fetchone()[0]
            self.assertEqual(second_progress, 0)

    def test_two_users_study_the_same_card_independently(self):
        with temp_db() as db:
            csv_file = db.parent / "words.csv"
            csv_file.write_text(
                "category,luxembourgish,translation\nBasics,Moien,hello\n",
                encoding="utf-8",
            )
            brainwave.import_csv(db, csv_file, "Fallback")

            alice = brainwave.create_user(db, "alice", "correcthorsebattery")
            bob = brainwave.create_user(db, "bob", "correcthorsebattery")

            with brainwave.connect(db) as conn:
                card_id = conn.execute("SELECT id FROM cards").fetchone()["id"]

            brainwave.review_card(db, alice, card_id, remembered=True)
            brainwave.review_card(db, alice, card_id, remembered=True)
            brainwave.review_card(db, bob, card_id, remembered=False)

            with brainwave.connect(db) as conn:
                alice_row = conn.execute(
                    "SELECT box, mistakes FROM user_card_progress WHERE user_id = ? AND card_id = ?",
                    (alice, card_id),
                ).fetchone()
                bob_row = conn.execute(
                    "SELECT box, mistakes FROM user_card_progress WHERE user_id = ? AND card_id = ?",
                    (bob, card_id),
                ).fetchone()

            self.assertEqual(alice_row["box"], 3)
            self.assertEqual(alice_row["mistakes"], 0)
            self.assertEqual(bob_row["box"], 0)
            self.assertEqual(bob_row["mistakes"], 1)

    def test_password_hash_roundtrip(self):
        salt = b"0123456789abcdef"
        hashed = brainwave.hash_password("correcthorsebattery", salt, iterations=1000)

        self.assertTrue(brainwave.verify_password("correcthorsebattery", salt, 1000, hashed))
        self.assertFalse(brainwave.verify_password("wrong-password", salt, 1000, hashed))

    def test_create_user_rejects_duplicate_username_case_insensitively(self):
        with temp_db() as db:
            brainwave.create_user(db, "milad", "correcthorsebattery")
            with self.assertRaises(ValueError):
                brainwave.create_user(db, "Milad", "anotherpassword")

    def test_create_user_rejects_short_password(self):
        with temp_db() as db:
            with self.assertRaises(ValueError):
                brainwave.create_user(db, "milad", "short")

    def test_authenticate_user_rejects_wrong_password(self):
        with temp_db() as db:
            brainwave.create_user(db, "milad", "correcthorsebattery")
            self.assertIsNone(brainwave.authenticate_user(db, "milad", "wrong-password"))
            self.assertIsNotNone(brainwave.authenticate_user(db, "milad", "correcthorsebattery"))

    def test_session_lifecycle(self):
        with temp_db() as db:
            user_id = brainwave.create_user(db, "milad", "correcthorsebattery")
            token, csrf_token = brainwave.create_session(db, user_id)

            session = brainwave.session_user(db, token)
            self.assertEqual(session["user_id"], user_id)
            self.assertEqual(session["csrf_token"], csrf_token)

            brainwave.delete_session(db, token)
            self.assertIsNone(brainwave.session_user(db, token))


def temp_db():
    class _TempDb:
        def __enter__(self):
            self._temp_dir = tempfile.TemporaryDirectory()
            path = Path(self._temp_dir.name) / "brainwave.db"
            return path

        def __exit__(self, *exc_info):
            self._temp_dir.cleanup()

    return _TempDb()


def make_legacy_shaped_database(path: Path) -> None:
    """Build a database in the pre-multiuser shape to exercise the migration path."""
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE cards (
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

        CREATE TABLE exam_categories (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            sort_order INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE card_exam_categories (
            card_id INTEGER NOT NULL,
            category_id TEXT NOT NULL,
            PRIMARY KEY (card_id, category_id)
        );
        """
    )
    stamp = "2026-01-01T00:00:00Z"
    conn.execute(
        """
        INSERT INTO cards (id, category, luxembourgish, translation, box, due_at, mistakes, direction, created_at, updated_at)
        VALUES (1, 'Basics', 'Moien', 'hello', 7, ?, 2, 0, ?, ?)
        """,
        (stamp, stamp, stamp),
    )
    conn.execute(
        """
        INSERT INTO cards (id, category, luxembourgish, translation, box, due_at, mistakes, direction, created_at, updated_at)
        VALUES (2, 'Basics', 'Merci', 'thank you', 0, ?, 0, 0, ?, ?)
        """,
        (stamp, stamp, stamp),
    )
    conn.commit()
    conn.close()


def fake_card(box, mistakes, direction):
    return {
        "box": box,
        "mistakes": mistakes,
        "direction": direction,
    }


if __name__ == "__main__":
    unittest.main()
