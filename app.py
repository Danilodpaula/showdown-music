#!/usr/bin/env python3
"""Serve the Showdown Music page locally. Python standard library only.

The page runs the rule in the browser (static/music.js), so the same files deploy
unchanged to Cloudflare. The CLI lives in showdown_music.py.
"""
import argparse
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STATIC = Path(__file__).resolve().parent / "static"
FILES = {"/": "index.html", "/style.css": "style.css", "/app.js": "app.js", "/music.js": "music.js"}
CSP = "default-src 'self'; connect-src https://replay.pokemonshowdown.com; media-src https://play.pokemonshowdown.com; img-src https://play.pokemonshowdown.com; style-src 'self'; script-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
mimetypes.add_type("text/javascript", ".js")


class Handler(BaseHTTPRequestHandler):
    server_version = "showdown-music"

    def log_message(self, *args):
        pass

    def allowed_host(self):
        # Rejects DNS-rebinding requests: only loopback names are served.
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

    def do_GET(self):
        if not self.allowed_host():
            return self.send(HTTPStatus.FORBIDDEN, b"Forbidden host.", "text/plain; charset=utf-8")
        name = FILES.get(urlsplit(self.path).path)
        if not name:
            return self.send(HTTPStatus.NOT_FOUND, b"Not found.", "text/plain; charset=utf-8")
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if kind.startswith("text/"):
            kind += "; charset=utf-8"
        self.send(HTTPStatus.OK, (STATIC / name).read_bytes(), kind)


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
