import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import showdown_music as sm  # noqa: E402

CASES = json.loads((ROOT / "tests" / "cases.json").read_text())


class SharedCases(unittest.TestCase):
    """Same cases as tests/music.test.mjs, so the CLI and the web page agree."""

    def test_links(self):
        for case in CASES["links"]:
            with self.subTest(link=case["input"]):
                number, replay_id = sm.parse_link(case["input"])
                self.assertEqual((str(number), replay_id), (case["number"], case["replay_id"]))
                self.assertEqual(sm.base_track(number), case["track"])

    def test_invalid(self):
        for link in CASES["invalid"]:
            with self.subTest(link=link[:30]):
                with self.assertRaises(sm.LinkError):
                    sm.parse_link(link)

    def test_replays(self):
        for case in CASES["replays"]:
            with self.subTest(case["name"]):
                override, _, dogars = sm.inspect_replay(case["log"])
                self.assertEqual((override, dogars), (case["override"], case["dogars"]))


class Resolve(unittest.TestCase):
    def test_tracks(self):
        self.assertTrue(all(n in sm.TRACKS for n in range(1, 16)))
        result = sm.resolve("battle-gen9randombattle-2653086262", use_replay=False)
        self.assertEqual(result["audio_url"], "https://play.pokemonshowdown.com/audio/bw2-kanto-gym-leader.mp3")
        self.assertEqual(result["replay"], "not checked")

    def test_uses_replay_override(self):
        log = "|poke|p1|Ludicolo, L50|\n|poke|p1|Ludicolo, L50|\n|teampreview|\n"
        result = sm.resolve("battle-gen9ou-15", fetch=lambda _: log)
        self.assertEqual((result["base_track"], result["track"], result["replay"]), (1, -3, "found"))

    def test_missing_replay(self):
        result = sm.resolve("battle-gen9ou-15", fetch=lambda _: None)
        self.assertEqual((result["track"], result["replay"]), (1, "not publicly available"))

    def test_number_only_skips_replay(self):
        calls = []
        sm.resolve("15", fetch=calls.append)
        self.assertEqual(calls, [])

    def test_fetch_refuses_unsafe_id(self):
        self.assertIsNone(sm.fetch_replay_log("../admin"))

    def test_cli(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = sm.main(["--no-replay", "battle-gen9ou-16"])
        self.assertEqual(code, 0)
        self.assertIn("Battle! Rival — Pokémon Diamond, Pearl & Platinum", out.getvalue())


if __name__ == "__main__":
    unittest.main()
