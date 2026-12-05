# <img src="https://play.pokemonshowdown.com/iconbeta.png" alt="" width="32" height="32"> Showdown Music

Paste a Pokémon Showdown battle or replay link and find out which background music that battle plays, then listen to it right away.

![Showdown Music](docs/screenshot.jpg)

## How it works

The official Showdown client picks the battle music from the battle number:

```text
track = 1 + (battle number % 15)
```

Then it applies a few exceptions. When a public replay exists, Showdown Music downloads its log and checks them too:

| Exception | Track |
| --- | --- |
| Special tournaments (Smogon Premier League, World Cup of Pokemon, …) | Elite Four Theme |
| Two or more Ludicolo on the same side of team preview | Miror B. Battle (Colosseum) |
| Two or more Ludicolo/Lombre on the same side of team preview | Miror B. Battle (XD) |
| A Koffing nicknamed "Dogars" on the field | Homika/Roxie "Dogars" Theme, while it is active |

Team preview is checked after tournaments, so a Ludicolo team overrides the tournament theme, just like the client. The rule comes from [`battle-animations.ts`](https://github.com/smogon/pokemon-showdown-client/blob/master/play.pokemonshowdown.com/src/battle-animations.ts) in the official client.

Accepted input: battle links (including private ones with a token), replay links (including server-prefixed and `…pw` private replays), room IDs like `battle-gen9ou-123` or just the number.

## Run it

Python 3.9 or newer, no dependencies.

```sh
python3 -B app.py --open
```

The interface opens at [127.0.0.1:8766](http://127.0.0.1:8766/). Paste a link and press **Enter** or click **Find**. Uncheck **Check public replay** to skip the replay request. Your last 8 battles stay under **Recent battles**, saved only in the browser's `localStorage`; click one to look it up again or **Clear** to erase them. Use **Ctrl+C** in the terminal to stop it.

**From the terminal**

```sh
python3 -B showdown_music.py 'https://play.pokemonshowdown.com/battle-gen9randombattle-2653086262'
```

```text
Battle number : 2653086262
Formula       : 1 + (2653086262 % 15) = 8
Track         : Battle! Kanto Gym Leader — Pokémon Black 2 & White 2
Audio         : https://play.pokemonshowdown.com/audio/bw2-kanto-gym-leader.mp3
Replay        : not publicly available
```

Add `--json` for machine-readable output or `--no-replay` to skip the replay check. Without an argument, it asks for the link.

## Security

The server listens only on `127.0.0.1`, rejects requests whose `Host` is not a loopback name (DNS rebinding), serves a fixed allowlist of static files and sends a strict Content-Security-Policy. Replay IDs are validated before any request, and logs are capped at 4 MB. Audio streams directly from Showdown's own server; this project does not host any music.

## Development

[showdown_music.py](showdown_music.py) holds the rule, the link parser, the replay checks and the CLI. [app.py](app.py) serves the page and the `/api/music` endpoint. The interface is in [static/](static/) and the tests in [tests/](tests/).

```sh
python3 -B -m unittest discover -s tests
node --check static/app.js
```

Not affiliated with Pokémon Showdown, Smogon, Nintendo or The Pokémon Company.
