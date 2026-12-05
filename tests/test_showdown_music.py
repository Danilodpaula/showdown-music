import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import showdown_music as sm  # noqa: E402


def preview(*pokes, rated=""):
    lines = [f"|rated|{rated}"] if rated else []
    lines += [f"|poke|{side}|{species}, L50|" for side, species in pokes]
    lines.append("|teampreview|")
    return "\n".join(lines) + "\n"


class ParseLink(unittest.TestCase):
    def test_battle_links(self):
        cases = {
            "https://play.pokemonshowdown.com/battle-gen9randombattle-2653086262": (2653086262, "gen9randombattle-2653086262"),
            "https://play.pokemonshowdown.com/battle-gen9ou-123-abcdef/?x=1#top": (123, "gen9ou-123"),
            "battle-gen9ou-0042": (42, "gen9ou-0042"),
            "https://replay.pokemonshowdown.com/dawn-gen9vgc2025regg-278377": (278377, "dawn-gen9vgc2025regg-278377"),
            "https://replay.pokemonshowdown.com/gen9ou-99-secrettokenpw": (99, "gen9ou-99-secrettokenpw"),
            "https://replay.pokemonshowdown.com/gen9ou-99.log": (99, "gen9ou-99"),
            " 2653086262 ": (2653086262, None),
        }
        for link, expected in cases.items():
            with self.subTest(link=link):
                self.assertEqual(sm.parse_link(link), expected)

    def test_rejects_bad_input(self):
        for link in ["", "   ", "https://play.pokemonshowdown.com/", "battle-gen9ou", "../../etc/passwd", "x" * 3000]:
            with self.subTest(link=link[:30]):
                with self.assertRaises(sm.LinkError):
                    sm.parse_link(link)


class Rule(unittest.TestCase):
    def test_base_track_covers_all_15(self):
        self.assertEqual(sm.base_track(0), 1)
        self.assertEqual(sm.base_track(14), 15)
        self.assertEqual(sm.base_track(15), 1)
        self.assertEqual({sm.base_track(n) for n in range(30)}, set(range(1, 16)))
        self.assertTrue(all(n in sm.TRACKS for n in range(1, 16)))

    def test_known_battle(self):
        result = sm.resolve("battle-gen9randombattle-2653086262", use_replay=False)
        self.assertEqual(result["formula"], "1 + (2653086262 % 15) = 8")
        self.assertEqual(result["file"], "audio/bw2-kanto-gym-leader.mp3")
        self.assertEqual(result["audio_url"], "https://play.pokemonshowdown.com/audio/bw2-kanto-gym-leader.mp3")
        self.assertEqual(result["replay"], "not checked")


class Exceptions(unittest.TestCase):
    def test_no_exception(self):
        self.assertEqual(sm.inspect_replay(preview(("p1", "Pikachu"), ("p2", "Ludicolo"))), (None, "", False))

    def test_tournament(self):
        log = "|rated|Smogon Premier League\n"
        self.assertEqual(sm.inspect_replay(log)[0], -101)

    def test_ludicolo_beats_tournament(self):
        log = preview(("p2", "Ludicolo"), ("p2", "Ludicolo"), rated="World Cup of Pokemon")
        self.assertEqual(sm.inspect_replay(log)[0], -3)

    def test_lombre_dance(self):
        self.assertEqual(sm.inspect_replay(preview(("p1", "Lombre"), ("p1", "Ludicolo")))[0], -2)

    def test_first_side_wins(self):
        log = preview(("p1", "Lombre"), ("p1", "Lombre"), ("p2", "Ludicolo"), ("p2", "Ludicolo"))
        self.assertEqual(sm.inspect_replay(log)[0], -2)

    def test_preview_needed(self):
        log = "|poke|p1|Ludicolo, L50|\n|poke|p1|Ludicolo, L50|\n"
        self.assertIsNone(sm.inspect_replay(log)[0])

    def test_dogars(self):
        log = "|switch|p1a: Dogars|Koffing, L83|100/100\n"
        self.assertTrue(sm.inspect_replay(log)[2])
        self.assertFalse(sm.inspect_replay("|switch|p1a: Dogars|Weezing|100/100\n")[2])


class Resolve(unittest.TestCase):
    def test_uses_replay_override(self):
        log = preview(("p1", "Ludicolo"), ("p1", "Ludicolo"))
        result = sm.resolve("battle-gen9ou-15", fetch=lambda _: log)
        self.assertEqual((result["base_track"], result["track"]), (1, -3))
        self.assertEqual(result["replay"], "found")
        self.assertIn("Ludicolo", result["reason"])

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
