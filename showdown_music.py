#!/usr/bin/env python3
"""Find which background music a Pokémon Showdown battle plays.

The official client picks the track as 1 + (battle number % 15), then applies a few
exceptions (special tournaments, Ludicolo teams, the "Dogars" Koffing easter egg).
Source: pokemon-showdown-client, play.pokemonshowdown.com/src/battle-animations.ts
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request

AUDIO_BASE = "https://play.pokemonshowdown.com/"
REPLAY_BASE = "https://replay.pokemonshowdown.com"
SOURCE_URL = (
    "https://github.com/smogon/pokemon-showdown-client/blob/master/"
    "play.pokemonshowdown.com/src/battle-animations.ts"
)

TRACKS = {
    -101: ("Elite Four Theme — Smogon Premier League", "audio/spl-elite4.mp3"),
    -3: ("Miror B. Battle — Pokémon Colosseum", "audio/colosseum-miror-b.mp3"),
    -2: ("Miror B. Battle — Pokémon XD: Gale of Darkness", "audio/xd-miror-b.mp3"),
    -1: ("Homika/Roxie 'Dogars' Theme — Pokémon Black 2 & White 2", "audio/bw2-homika-dogars.mp3"),
    1: ("Battle! Trainer — Pokémon Diamond, Pearl & Platinum", "audio/dpp-trainer.mp3"),
    2: ("Battle! Rival — Pokémon Diamond, Pearl & Platinum", "audio/dpp-rival.mp3"),
    3: ("Battle! Trainer (Johto) — Pokémon HeartGold & SoulSilver", "audio/hgss-johto-trainer.mp3"),
    4: ("Battle! Trainer (Kanto) — Pokémon HeartGold & SoulSilver", "audio/hgss-kanto-trainer.mp3"),
    5: ("Battle! Trainer — Pokémon Black & White", "audio/bw-trainer.mp3"),
    6: ("Battle! Rival — Pokémon Black & White", "audio/bw-rival.mp3"),
    7: ("Battle! Subway Trainer — Pokémon Black & White", "audio/bw-subway-trainer.mp3"),
    8: ("Battle! Kanto Gym Leader — Pokémon Black 2 & White 2", "audio/bw2-kanto-gym-leader.mp3"),
    9: ("Battle! Rival — Pokémon Black 2 & White 2", "audio/bw2-rival.mp3"),
    10: ("Battle! Trainer — Pokémon X & Y", "audio/xy-trainer.mp3"),
    11: ("Battle! Rival — Pokémon X & Y", "audio/xy-rival.mp3"),
    12: ("Battle! Trainer — Pokémon Omega Ruby & Alpha Sapphire", "audio/oras-trainer.mp3"),
    13: ("Battle! Rival — Pokémon Omega Ruby & Alpha Sapphire", "audio/oras-rival.mp3"),
    14: ("Battle! Trainer — Pokémon Sun & Moon", "audio/sm-trainer.mp3"),
    15: ("Battle! Rival — Pokémon Sun & Moon", "audio/sm-rival.mp3"),
}

SPECIAL_TOURNAMENTS = re.compile(
    r"^\|rated\|(Smogon Premier League|National Pokemon Association|"
    r"World Cup of Pokemon|Smogon Champions League)",
    re.M,
)
DOGARS = re.compile(r"^\|(switch|drag|replace)\|p[1-4][a-c]?: [^|]*dogars[^|]*\|Koffing[,|]", re.M | re.I)
SEGMENT = re.compile(r"^[a-z0-9-]+$")
MAX_INPUT = 2048


class LinkError(ValueError):
    pass


def parse_link(raw):
    """Return (battle_number, replay_id or None) from a battle/replay link, room ID or number."""
    text = (raw or "").strip()
    if not text or len(text) > MAX_INPUT:
        raise LinkError("Paste a battle link, replay link or battle number.")
    text = text.split("#", 1)[0].split("?", 1)[0].rstrip("/")
    if text.isdigit():
        return int(text), None

    segment = text.rsplit("/", 1)[-1].lower()
    if segment.endswith(".log"):
        segment = segment[:-4]
    if segment.startswith("battle-"):
        segment = segment[len("battle-"):]
    parts = segment.split("-") if SEGMENT.match(segment) else []
    numeric = [i for i, part in enumerate(parts) if part.isdigit()]
    if not numeric or numeric[-1] == 0:
        raise LinkError("Could not find the battle number in this link.")

    i = numeric[-1]
    replay_id = "-".join(parts[: i + 1])
    # Private replays keep their "<token>pw" suffix in the log URL.
    if len(parts) == i + 2 and parts[-1].endswith("pw"):
        replay_id += "-" + parts[-1]
    return int(parts[i]), replay_id


def base_track(number):
    return 1 + number % 15


def team_preview_override(log):
    """Ludicolo teams switch to Miror B.; the client checks p1..p4 and keeps the first hit."""
    ludicolo, dancing = {}, {}
    for line in log.splitlines():
        fields = line.split("|")
        if len(fields) < 4 or fields[1] != "poke":
            continue
        side, species = fields[2], fields[3].split(",", 1)[0]
        if species == "Ludicolo":
            ludicolo[side] = ludicolo.get(side, 0) + 1
        if species in ("Ludicolo", "Lombre"):
            dancing[side] = dancing.get(side, 0) + 1
    for side in ("p1", "p2", "p3", "p4"):
        if ludicolo.get(side, 0) >= 2:
            return -3, "two or more Ludicolo on the same side of team preview"
        if dancing.get(side, 0) >= 2:
            return -2, "two or more Ludicolo/Lombre on the same side of team preview"
    return None


def inspect_replay(log):
    """Return (override track or None, reason, dogars_found) for a replay log."""
    override, reason = None, ""
    if SPECIAL_TOURNAMENTS.search(log):
        override, reason = -101, "special tournament detected in the replay"
    # Team preview runs after the tournament BGM, so it can replace it.
    if "\n|teampreview|" in "\n" + log:
        preview = team_preview_override(log)
        if preview:
            override, reason = preview
    return override, reason, bool(DOGARS.search(log))


def fetch_replay_log(replay_id, timeout=8):
    """Return the public replay log, or None when it is not available."""
    if not replay_id or not SEGMENT.match(replay_id):
        return None
    request = urllib.request.Request(
        f"{REPLAY_BASE}/{replay_id}.log", headers={"User-Agent": "showdown-music"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(4_000_000).decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def resolve(link, use_replay=True, fetch=fetch_replay_log):
    number, replay_id = parse_link(link)
    base = base_track(number)
    result = {
        "battle_number": number,
        "formula": f"1 + ({number} % 15) = {base}",
        "base_track": base,
        "track": base,
        "reason": "",
        "dogars": False,
        "replay_id": replay_id,
        "replay": "not checked",
        "source": SOURCE_URL,
    }
    if use_replay and replay_id:
        log = fetch(replay_id)
        if log is None:
            result["replay"] = "not publicly available"
        else:
            result["replay"] = "found"
            override, reason, dogars = inspect_replay(log)
            if override is not None:
                result["track"], result["reason"] = override, reason
            result["dogars"] = dogars
    name, path = TRACKS[result["track"]]
    result.update(name=name, file=path, audio_url=AUDIO_BASE + path)
    if result["dogars"]:
        result["dogars_track"] = TRACKS[-1][0]
    return result


def format_result(result):
    lines = [
        f"Battle number : {result['battle_number']}",
        f"Formula       : {result['formula']}",
    ]
    if result["track"] != result["base_track"]:
        lines.append(f"Exception     : {result['reason']}")
    lines += [
        f"Track         : {result['name']}",
        f"Audio         : {result['audio_url']}",
    ]
    if result["replay_id"]:
        lines.append(f"Replay        : {result['replay']}")
    if result["dogars"]:
        lines.append(
            "Note          : a Koffing nicknamed \"Dogars\" switches the music to "
            f"{result['dogars_track']} while it is active on the near side."
        )
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find the background music of a Pokémon Showdown battle.")
    parser.add_argument("link", nargs="?", help="battle link, replay link, room ID or battle number")
    parser.add_argument("--no-replay", action="store_true", help="skip the public replay check")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    link = args.link if args.link is not None else input("Paste the Showdown battle link:\n> ")
    try:
        result = resolve(link, use_replay=not args.no_replay)
    except LinkError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
