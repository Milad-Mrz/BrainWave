import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

import brainwave
import webapp


class BrainWaveWebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        webapp.BrainWaveHandler.database = Path(cls.temp_dir.name) / "brainwave.db"
        cls.server = webapp.ThreadingHTTPServer(("127.0.0.1", 0), webapp.BrainWaveHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.temp_dir.cleanup()

    def request(self, method, path, body=None, cookie=None, csrf=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        headers = {"Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        if csrf:
            headers["X-CSRF-Token"] = csrf
        data = json.dumps(body).encode("utf-8") if body is not None else None
        conn.request(method, path, body=data, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        set_cookie = response.getheader("Set-Cookie")
        conn.close()
        parsed = json.loads(raw) if raw else None
        return response.status, parsed, (set_cookie.split(";")[0] if set_cookie else None)

    def register(self, username, password="correcthorsebattery"):
        status, body, cookie = self.request("POST", "/api/register", {"username": username, "password": password})
        self.assertEqual(status, 200, body)
        return cookie, body["csrf_token"]

    def get_raw(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("GET", path)
        response = conn.getresponse()
        raw = response.read()
        conn.close()
        return response.status, response.getheader("Content-Type"), raw

    def test_grammar_page_data_is_served(self):
        status, content_type, raw = self.get_raw("/grammar.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", content_type)
        self.assertIn(b"window.GRAMMAR", raw)

    def get_with_cookie(self, path, cookie=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("GET", path, headers={"Cookie": cookie} if cookie else {})
        response = conn.getresponse()
        raw = response.read()
        conn.close()
        return response.status, raw

    def test_personal_answers_need_a_signed_in_user(self):
        web = Path(self.temp_dir.name) / "web"
        web.mkdir(exist_ok=True)
        (web / "my_answers.js").write_text("window.MY_ANSWERS = {};", encoding="utf-8")
        old_root = webapp.WEB_ROOT
        webapp.WEB_ROOT = web
        try:
            status, _ = self.get_with_cookie("/my_answers.js")
            self.assertEqual(status, 404)
            status, _ = self.get_with_cookie("/audio/P_000000000000.m4a")
            self.assertEqual(status, 404)
            cookie, _ = self.register("answers_owner")
            status, raw = self.get_with_cookie("/my_answers.js", cookie)
            self.assertEqual(status, 200)
            self.assertIn(b"MY_ANSWERS", raw)
            # With --answers-user, other accounts do not see them.
            webapp.BrainWaveHandler.answers_user = "someone_else"
            status, _ = self.get_with_cookie("/my_answers.js", cookie)
            self.assertEqual(status, 404)
        finally:
            webapp.WEB_ROOT = old_root
            webapp.BrainWaveHandler.answers_user = None

    def test_signup_can_be_turned_off(self):
        webapp.BrainWaveHandler.allow_signup = False
        try:
            status, body, _ = self.request("POST", "/api/register", {"username": "late_user", "password": "correcthorsebattery"})
            self.assertEqual(status, 403)
            self.assertIn("sign-up", body["error"])
        finally:
            webapp.BrainWaveHandler.allow_signup = True

    def test_audio_route_does_not_leave_the_audio_folder(self):
        status, _, _ = self.get_raw("/audio/../../brainwave.py")
        self.assertEqual(status, 404)

    def test_protected_routes_require_a_session(self):
        for path in ("/api/stats", "/api/next", "/api/leitner", "/api/preferences"):
            status, body, _ = self.request("GET", path)
            self.assertEqual(status, 401, path)

    def test_register_then_duplicate_username_rejected(self):
        self.register("dup_user")
        status, body, _ = self.request("POST", "/api/register", {"username": "dup_user", "password": "correcthorsebattery"})
        self.assertEqual(status, 400)
        self.assertIn("taken", body["error"])

    def test_login_rejects_wrong_password(self):
        self.register("login_user")
        status, body, _ = self.request("POST", "/api/login", {"username": "login_user", "password": "wrong-password"})
        self.assertEqual(status, 401)

    def test_login_succeeds_with_correct_password(self):
        self.register("login_ok_user", password="correcthorsebattery")
        status, body, cookie = self.request(
            "POST", "/api/login", {"username": "login_ok_user", "password": "correcthorsebattery"}
        )
        self.assertEqual(status, 200)
        self.assertIsNotNone(cookie)

    def test_review_requires_matching_csrf_token(self):
        cookie, csrf = self.register("csrf_user")
        status, body, _ = self.request("POST", "/api/review", {"id": 1, "remembered": True}, cookie=cookie)
        self.assertEqual(status, 403)

        status, body, _ = self.request(
            "POST", "/api/review", {"id": 1, "remembered": True}, cookie=cookie, csrf="wrong-token"
        )
        self.assertEqual(status, 403)

    def test_logout_invalidates_the_session(self):
        cookie, csrf = self.register("logout_user")
        status, _, _ = self.request("GET", "/api/stats", cookie=cookie)
        self.assertEqual(status, 200)

        status, _, _ = self.request("POST", "/api/logout", cookie=cookie, csrf=csrf)
        self.assertEqual(status, 200)

        status, _, _ = self.request("GET", "/api/stats", cookie=cookie)
        self.assertEqual(status, 401)

    def test_csv_upload_rejects_malformed_rows_with_a_clean_summary(self):
        cookie, csrf = self.register("import_user")
        content = (
            "category,luxembourgish,translation\n"
            "Basics,Moien,hello\n"
            "Basics,,missing luxembourgish\n"
        )
        status, body, _ = self.request(
            "POST", "/api/import", {"content": content, "category": "Basics"}, cookie=cookie, csrf=csrf
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["summary"], {"inserted": 1, "updated": 0, "skipped": 1})

    def test_csv_upload_rejects_oversized_content(self):
        cookie, csrf = self.register("big_import_user")
        huge_content = "category,luxembourgish,translation\n" + ("Basics,x,y\n" * 200_000)
        status, body, _ = self.request(
            "POST", "/api/import", {"content": huge_content, "category": "Basics"}, cookie=cookie, csrf=csrf
        )
        self.assertEqual(status, 413)

    def test_grammar_cards_have_their_own_per_user_leitner_box(self):
        cookie_a, csrf_a = self.register("grammar_alice")
        cookie_b, _ = self.register("grammar_bob")
        key = "present|form|sinn (be) · du"

        status, body, _ = self.request("POST", "/api/grammar/review", {"key": key, "remembered": True})
        self.assertEqual(status, 401)
        status, body, _ = self.request("POST", "/api/grammar/review", {"key": key, "remembered": True}, cookie=cookie_a)
        self.assertEqual(status, 403)

        status, body, _ = self.request(
            "POST", "/api/grammar/review", {"key": key, "remembered": True}, cookie=cookie_a, csrf=csrf_a
        )
        self.assertEqual(status, 200)
        self.assertEqual((body["card"]["box"], body["card"]["step"]), (1, 2))
        status, body, _ = self.request(
            "POST", "/api/grammar/review", {"key": key, "remembered": False}, cookie=cookie_a, csrf=csrf_a
        )
        self.assertEqual((body["card"]["box"], body["card"]["mistakes"]), (0, 1))

        status, body, _ = self.request("GET", "/api/grammar/progress", cookie=cookie_a)
        self.assertEqual(status, 200)
        self.assertEqual(body["progress"][key]["step"], 1)
        status, body, _ = self.request("GET", "/api/grammar/progress", cookie=cookie_b)
        self.assertEqual(body["progress"], {})

        # Grammar answers never touch the word Leitner box.
        status, body, _ = self.request("GET", "/api/leitner", cookie=cookie_a)
        self.assertEqual(sum(step["count"] for step in body["steps"][1:]), 0)

    def test_grammar_review_rejects_a_bad_key(self):
        cookie, csrf = self.register("grammar_badkey")
        for key in ["", "x" * 301]:
            status, _, _ = self.request(
                "POST", "/api/grammar/review", {"key": key, "remembered": True}, cookie=cookie, csrf=csrf
            )
            self.assertEqual(status, 400)

    def test_two_users_have_independent_review_state_for_the_same_card(self):
        cookie_a, csrf_a = self.register("isolation_alice")
        cookie_b, csrf_b = self.register("isolation_bob")

        self.request(
            "POST", "/api/import",
            {"content": "category,luxembourgish,translation\nBasics,Moien,hello\n", "category": "Basics"},
            cookie=cookie_a, csrf=csrf_a,
        )

        with brainwave.connect(webapp.BrainWaveHandler.database) as conn:
            card_id = conn.execute(
                "SELECT id FROM cards WHERE luxembourgish = 'Moien'"
            ).fetchone()["id"]

        status, body, _ = self.request(
            "POST", "/api/review", {"id": card_id, "remembered": True}, cookie=cookie_a, csrf=csrf_a
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["card"]["box"], 1)

        status, body, _ = self.request("GET", "/api/next", cookie=cookie_b)
        self.assertEqual(status, 200)
        # Bob has never reviewed this card, so it must still show his own (untouched) progress.
        matching = [c for c in [body["card"]] if c and c["id"] == card_id]
        if matching:
            self.assertEqual(matching[0]["box"], 0)


if __name__ == "__main__":
    unittest.main()
