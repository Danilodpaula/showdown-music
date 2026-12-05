import json
import sys
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402
import showdown_music as sm  # noqa: E402


class FakeHandler(app.Handler):
    resolve = staticmethod(lambda link, use_replay=True: sm.resolve(link, use_replay, fetch=lambda _: None))


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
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

    def test_page_and_assets(self):
        response, body = self.get("/")
        self.assertEqual(response.status, 200)
        self.assertIn(b"Showdown Music", body)
        self.assertIn("default-src 'self'", response.getheader("Content-Security-Policy"))
        for name in app.ASSETS:
            self.assertEqual(self.get("/assets/" + name)[0].status, 200)

    def test_api(self):
        response, body = self.get("/api/music?link=battle-gen9ou-16")
        data = json.loads(body)
        self.assertEqual(response.status, 200)
        self.assertEqual(data["track"], 2)
        self.assertEqual(data["replay"], "not publicly available")

    def test_api_error(self):
        response, body = self.get("/api/music?link=nope")
        self.assertEqual(response.status, 400)
        self.assertIn("battle number", json.loads(body)["error"])

    def test_blocks_foreign_host_and_traversal(self):
        self.assertEqual(self.get("/", host="evil.example")[0].status, 403)
        self.assertEqual(self.get("/assets/../app.py")[0].status, 404)
        self.assertEqual(self.get("/assets/index.html")[0].status, 404)


if __name__ == "__main__":
    unittest.main()
