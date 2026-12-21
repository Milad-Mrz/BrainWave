#!/usr/bin/env python3
"""Local multi-user web app for BrainWave."""

from __future__ import annotations

import argparse
import hmac
import json
import mimetypes
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import brainwave


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"

SESSION_COOKIE = "bw_session"
# Personal files ("My answers" and their audio): served only to a signed-in
# user (and only to --answers-user when it is set), never to anyone else.
PERSONAL_FILES = {"/my_answers.js", "/my_answers_audio.js"}
PERSONAL_AUDIO_PREFIXES = ("/audio/P_", "/audio/PS_")
SESSION_MAX_AGE = brainwave.SESSION_LIFETIME_DAYS * 24 * 60 * 60
MAX_CSV_UPLOAD_BYTES = 2 * 1024 * 1024


class AuthError(Exception):
    """Raised to short-circuit a handler with a JSON error response."""

    def __init__(self, status: HTTPStatus, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class BrainWaveHandler(BaseHTTPRequestHandler):
    database = brainwave.DEFAULT_DATABASE
    allow_signup = True
    answers_user: str | None = None

    # -- routing -----------------------------------------------------------

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        self.serve_static(parsed.path, head_only=True)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/me":
                session = self.current_session()
                if not session:
                    raise AuthError(HTTPStatus.UNAUTHORIZED, "not signed in")
                self.send_json({"username": session["username"], "csrf_token": session["csrf_token"]})
                return

            if parsed.path == "/api/stats":
                session = self.require_session()
                self.send_json(
                    {
                        "categories": brainwave.stats_rows(self.database, session["user_id"]),
                        "overall": brainwave.overall_stats(self.database, session["user_id"]),
                    }
                )
                return

            if parsed.path == "/api/leitner":
                session = self.require_session()
                self.send_json({"steps": brainwave.leitner_step_counts(self.database, session["user_id"])})
                return

            if parsed.path == "/api/preferences":
                session = self.require_session()
                self.send_json(brainwave.get_preferences(self.database, session["user_id"]))
                return

            if parsed.path == "/api/grammar/progress":
                session = self.require_session()
                self.send_json({"progress": brainwave.grammar_progress(self.database, session["user_id"])})
                return

            if parsed.path == "/api/next":
                session = self.require_session()
                query = parse_qs(parsed.query)
                category = single(query, "category") or None
                mistakes_only = single(query, "mistakes") == "1"
                random_any = single(query, "random") == "1"
                card = brainwave.get_due_card(self.database, session["user_id"], category, mistakes_only, random_any)
                self.send_json({"card": card})
                return
        except AuthError as exc:
            self.send_json({"error": exc.message}, exc.status)
            return

        self.serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/import":
                # Body may legitimately exceed the general JSON size assumption,
                # so this route reads it (with a size cap) inside its own handler.
                session = self.require_session()
                self.require_csrf(session)
                self.handle_import(session)
                return

            # Every route below is small JSON; read the body once up front so
            # it's always drained, even for routes (like logout) that ignore it.
            payload = self.read_json()

            if parsed.path == "/api/register":
                if not self.allow_signup:
                    raise AuthError(HTTPStatus.FORBIDDEN, "sign-up is turned off on this server")
                self.handle_register(payload)
                return

            if parsed.path == "/api/login":
                self.handle_login(payload)
                return

            # Every remaining POST route needs an authenticated session with a
            # matching CSRF token (defense in depth on top of SameSite=Lax).
            session = self.require_session()
            self.require_csrf(session)

            if parsed.path == "/api/logout":
                self.handle_logout(session)
                return

            if parsed.path == "/api/review":
                card = brainwave.review_card(
                    self.database,
                    session["user_id"],
                    int(payload["id"]),
                    bool(payload["remembered"]),
                )
                self.send_json({"card": card})
                return

            if parsed.path == "/api/grammar/review":
                card = brainwave.review_grammar_card(
                    self.database,
                    session["user_id"],
                    str(payload["key"]),
                    bool(payload["remembered"]),
                )
                self.send_json({"card": card})
                return

            if parsed.path == "/api/preferences":
                updated = brainwave.set_preferences(self.database, session["user_id"], payload)
                self.send_json(updated)
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
        except AuthError as exc:
            self.send_json({"error": exc.message}, exc.status)
        except (KeyError, ValueError) as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    # -- route handlers ------------------------------------------------------

    def handle_register(self, payload: dict[str, object]) -> None:
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", ""))
        try:
            user_id = brainwave.create_user(self.database, username, password)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        token, csrf_token = brainwave.create_session(self.database, user_id)
        self.set_session_cookie(token)
        self.send_json({"username": username, "csrf_token": csrf_token})

    def handle_login(self, payload: dict[str, object]) -> None:
        username = str(payload.get("username", "")).strip()
        password = str(payload.get("password", ""))
        user_id = brainwave.authenticate_user(self.database, username, password)
        if user_id is None:
            self.send_json({"error": "invalid username or password"}, HTTPStatus.UNAUTHORIZED)
            return

        token, csrf_token = brainwave.create_session(self.database, user_id)
        self.set_session_cookie(token)
        self.send_json({"username": username, "csrf_token": csrf_token})

    def handle_logout(self, session: dict[str, object]) -> None:
        token = self.session_token()
        if token:
            brainwave.delete_session(self.database, token)
        self.clear_session_cookie()
        self.send_json({"ok": True})

    def handle_import(self, session: dict[str, object]) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_CSV_UPLOAD_BYTES:
            raise AuthError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "CSV upload is too large (2 MB max)")

        payload = self.read_json()
        content = str(payload.get("content", ""))
        if not content.strip():
            self.send_json({"error": "no CSV content received"}, HTTPStatus.BAD_REQUEST)
            return

        category = str(payload.get("category") or "Luxembourgish")
        try:
            summary = brainwave.import_csv_text(self.database, content, category)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        self.send_json(
            {
                "ok": True,
                "summary": summary,
                "categories": brainwave.stats_rows(self.database, session["user_id"]),
                "overall": brainwave.overall_stats(self.database, session["user_id"]),
            }
        )

    # -- auth/session plumbing ---------------------------------------------

    def session_token(self) -> str | None:
        cookie_header = self.headers.get("Cookie")
        if not cookie_header:
            return None
        cookie = SimpleCookie()
        cookie.load(cookie_header)
        morsel = cookie.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def current_session(self) -> dict[str, object] | None:
        return brainwave.session_user(self.database, self.session_token())

    def require_session(self) -> dict[str, object]:
        session = self.current_session()
        if not session:
            raise AuthError(HTTPStatus.UNAUTHORIZED, "not signed in")
        return session

    def may_see_personal(self) -> bool:
        session = self.current_session()
        if not session:
            return False
        return self.answers_user is None or session["username"] == self.answers_user

    def require_csrf(self, session: dict[str, object]) -> None:
        provided = self.headers.get("X-CSRF-Token", "")
        expected = str(session["csrf_token"])
        if not provided or not hmac.compare_digest(provided, expected):
            raise AuthError(HTTPStatus.FORBIDDEN, "missing or invalid CSRF token")

    def set_session_cookie(self, token: str) -> None:
        cookie = SimpleCookie()
        cookie[SESSION_COOKIE] = token
        cookie[SESSION_COOKIE]["path"] = "/"
        cookie[SESSION_COOKIE]["httponly"] = True
        cookie[SESSION_COOKIE]["samesite"] = "Lax"
        cookie[SESSION_COOKIE]["max-age"] = SESSION_MAX_AGE
        self._pending_set_cookie = cookie[SESSION_COOKIE].OutputString()

    def clear_session_cookie(self) -> None:
        cookie = SimpleCookie()
        cookie[SESSION_COOKIE] = ""
        cookie[SESSION_COOKIE]["path"] = "/"
        cookie[SESSION_COOKIE]["httponly"] = True
        cookie[SESSION_COOKIE]["samesite"] = "Lax"
        cookie[SESSION_COOKIE]["max-age"] = 0
        self._pending_set_cookie = cookie[SESSION_COOKIE].OutputString()

    # -- static files, JSON I/O ---------------------------------------------

    def serve_static(self, path: str, head_only: bool = False) -> None:
        if path in {"", "/"}:
            path = "/index.html"

        if (path in PERSONAL_FILES or path.startswith(PERSONAL_AUDIO_PREFIXES)) and not self.may_see_personal():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        root, relative = WEB_ROOT, path.lstrip("/")
        if path.startswith("/audio/"):
            root, relative = brainwave.LOD_AUDIO_DIR, path[len("/audio/"):]

        target = (root / relative).resolve()
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        if target.suffix == ".m4a":
            content_type = "audio/mp4"
        else:
            content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        body = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def read_json(self) -> dict[str, object]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def send_json(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        pending_cookie = getattr(self, "_pending_set_cookie", None)
        if pending_cookie:
            self.send_header("Set-Cookie", pending_cookie)
            self._pending_set_cookie = None
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")


def single(query: dict[str, list[str]], key: str) -> str:
    values = query.get(key, [""])
    return values[0].strip()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the BrainWave local web app")
    parser.add_argument("--db", type=Path, default=brainwave.DEFAULT_DATABASE)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--allow-signup", action=argparse.BooleanOptionalAction, default=None,
        help="allow new accounts (default: only when the host is 127.0.0.1 / localhost)",
    )
    parser.add_argument("--answers-user", help="the only account that may see My answers (default: any signed-in user)")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    BrainWaveHandler.database = args.db
    local = args.host in {"127.0.0.1", "localhost", "::1"}
    BrainWaveHandler.allow_signup = local if args.allow_signup is None else args.allow_signup
    BrainWaveHandler.answers_user = args.answers_user
    server = ThreadingHTTPServer((args.host, args.port), BrainWaveHandler)
    print(f"BrainWave web app running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
