import sys
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path, host=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", path, headers={"Host": host or f"127.0.0.1:{self.port}"})
        response = conn.getresponse()
        body = response.read()
        conn.close()
        return response, body

    def test_page_and_files(self):
        response, body = self.get("/")
        self.assertEqual(response.status, 200)
        self.assertIn(b"Showdown Music", body)
        self.assertIn("connect-src https://replay.pokemonshowdown.com", response.getheader("Content-Security-Policy"))
        for path in ("/style.css", "/app.js", "/music.js"):
            self.assertEqual(self.get(path)[0].status, 200, path)
        self.assertTrue(self.get("/music.js")[0].getheader("Content-Type").startswith("text/javascript"))

    def test_same_csp_as_cloudflare(self):
        headers = (Path(app.STATIC) / "_headers").read_text()
        self.assertIn(app.CSP, headers)

    def test_blocks_foreign_host_and_other_files(self):
        self.assertEqual(self.get("/", host="evil.example")[0].status, 403)
        for path in ("/../app.py", "/_headers", "/index.html.bak", "/api/music"):
            self.assertEqual(self.get(path)[0].status, 404, path)


if __name__ == "__main__":
    unittest.main()
