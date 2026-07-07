#!/usr/bin/env python3
"""Local web app for BrainWave."""

from __future__ import annotations

import argparse
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import brainwave


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"


class BrainWaveHandler(BaseHTTPRequestHandler):
    database = brainwave.DEFAULT_DATABASE

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        self.serve_static(parsed.path, head_only=True)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/stats":
            self.send_json({"categories": brainwave.stats_rows(self.database)})
            return

        if parsed.path == "/api/next":
            query = parse_qs(parsed.query)
            category = single(query, "category") or None
            mistakes_only = single(query, "mistakes") == "1"
            random_any = single(query, "random") == "1"
            card = brainwave.get_due_card(self.database, category, mistakes_only, random_any)
            self.send_json({"card": card})
            return

        if parsed.path == "/api/cards":
            query = parse_qs(parsed.query)
            category = single(query, "category") or None
            self.send_json({"cards": brainwave.browse_cards(self.database, category)})
            return

        self.serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            payload = self.read_json()
            if parsed.path == "/api/review":
                card = brainwave.review_card(
                    self.database,
                    int(payload["id"]),
                    bool(payload["remembered"]),
                )
                self.send_json({"card": card})
                return

            if parsed.path == "/api/import":
                path = Path(str(payload["path"])).expanduser()
                if not path.is_absolute():
                    path = ROOT / path
                category = str(payload.get("category") or "Luxembourgish")
                brainwave.import_csv(self.database, path, category)
                self.send_json({"ok": True, "categories": brainwave.stats_rows(self.database)})
                return

            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
        except (KeyError, ValueError) as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except FileNotFoundError as exc:
            self.send_json({"error": f"File not found: {exc.filename}"}, HTTPStatus.BAD_REQUEST)

    def serve_static(self, path: str, head_only: bool = False) -> None:
        if path in {"", "/"}:
            path = "/index.html"

        target = (WEB_ROOT / path.lstrip("/")).resolve()
        if not str(target).startswith(str(WEB_ROOT.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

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
    return parser


def main() -> int:
    args = build_parser().parse_args()
    BrainWaveHandler.database = args.db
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
