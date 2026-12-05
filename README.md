# <img src="https://play.pokemonshowdown.com/iconbeta.png" alt="" width="32" height="32"> Showdown Music

Paste a Pokémon Showdown battle or replay link and find out which background music that battle plays, then listen to it right away.

**[Open Showdown Music](https://showdown-music.dsdp-eng22.workers.dev)**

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

## Run it locally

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

The page is fully static: the rule runs in the browser, which reads public replay logs straight from Showdown (they allow cross-origin reads). The same strict Content-Security-Policy is sent locally and on Cloudflare, allowing only Showdown's replay, audio and image hosts. The local server listens only on `127.0.0.1`, rejects requests whose `Host` is not a loopback name (DNS rebinding) and serves a fixed allowlist of files. Replay IDs are validated before any request, and logs are capped at 4 MB. Audio streams directly from Showdown's own server; this project does not host any music.

## Development

[showdown_music.py](showdown_music.py) holds the rule and the CLI, and [static/music.js](static/music.js) is its browser port. Both are checked against the same cases in [tests/cases.json](tests/cases.json), so the terminal and the page always agree. [app.py](app.py) serves [static/](static/) locally.

```sh
python3 -B -m unittest discover -s tests
node --test tests/music.test.mjs
```

The site is deployed as a Cloudflare Worker with static assets ([wrangler.jsonc](wrangler.jsonc)), and security headers come from [static/_headers](static/_headers).

```sh
npx wrangler deploy
```

Not affiliated with Pokémon Showdown, Smogon, Nintendo or The Pokémon Company.
