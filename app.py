#!/usr/bin/env python3
"""Local web interface for showdown_music. Python standard library only."""
import argparse
import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import showdown_music

STATIC = Path(__file__).resolve().parent / "static"
ASSETS = {"style.css", "app.js"}
CSP = (
    "default-src 'self'; media-src https://play.pokemonshowdown.com; "
    "img-src https://play.pokemonshowdown.com; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'self'"
)


class Handler(BaseHTTPRequestHandler):
    server_version = "showdown-music"
    resolve = staticmethod(showdown_music.resolve)

    def log_message(self, *args):
        pass

    def allowed_host(self):
        # Rejects DNS-rebinding requests: only loopback names reach the API.
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in {"127.0.0.1", "localhost", "::1"}

    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        self.send(status, json.dumps(payload, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if not self.allowed_host():
            return self.send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden host."})
        url = urlsplit(self.path)
        if url.path == "/":
            return self.send(HTTPStatus.OK, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path.startswith("/assets/") and url.path[8:] in ASSETS:
            name = url.path[8:]
            kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
            return self.send(HTTPStatus.OK, (STATIC / name).read_bytes(), kind)
        if url.path == "/api/music":
            query = parse_qs(url.query)
            link = query.get("link", [""])[0]
            use_replay = query.get("replay", ["1"])[0] != "0"
            try:
                return self.send_json(HTTPStatus.OK, self.resolve(link, use_replay=use_replay))
            except showdown_music.LinkError as error:
                return self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})


def main(argv=None):
    parser = argparse.ArgumentParser(description="Open the Showdown Music web interface.")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--open", action="store_true", help="open the browser")
    args = parser.parse_args(argv)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Showdown Music running at {url} (Ctrl+C to stop)")
    if args.open:
        threading.Timer(0.3, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
