// Browser port of showdown_music.py. Both are checked against tests/cases.json.
export const AUDIO_BASE = "https://play.pokemonshowdown.com/";
export const REPLAY_BASE = "https://replay.pokemonshowdown.com";
export const SOURCE_URL =
  "https://github.com/smogon/pokemon-showdown-client/blob/master/play.pokemonshowdown.com/src/battle-animations.ts";

export const TRACKS = {
  "-101": ["Elite Four Theme — Smogon Premier League", "audio/spl-elite4.mp3"],
  "-3": ["Miror B. Battle — Pokémon Colosseum", "audio/colosseum-miror-b.mp3"],
  "-2": ["Miror B. Battle — Pokémon XD: Gale of Darkness", "audio/xd-miror-b.mp3"],
  "-1": ["Homika/Roxie 'Dogars' Theme — Pokémon Black 2 & White 2", "audio/bw2-homika-dogars.mp3"],
  1: ["Battle! Trainer — Pokémon Diamond, Pearl & Platinum", "audio/dpp-trainer.mp3"],
  2: ["Battle! Rival — Pokémon Diamond, Pearl & Platinum", "audio/dpp-rival.mp3"],
  3: ["Battle! Trainer (Johto) — Pokémon HeartGold & SoulSilver", "audio/hgss-johto-trainer.mp3"],
  4: ["Battle! Trainer (Kanto) — Pokémon HeartGold & SoulSilver", "audio/hgss-kanto-trainer.mp3"],
  5: ["Battle! Trainer — Pokémon Black & White", "audio/bw-trainer.mp3"],
  6: ["Battle! Rival — Pokémon Black & White", "audio/bw-rival.mp3"],
  7: ["Battle! Subway Trainer — Pokémon Black & White", "audio/bw-subway-trainer.mp3"],
  8: ["Battle! Kanto Gym Leader — Pokémon Black 2 & White 2", "audio/bw2-kanto-gym-leader.mp3"],
  9: ["Battle! Rival — Pokémon Black 2 & White 2", "audio/bw2-rival.mp3"],
  10: ["Battle! Trainer — Pokémon X & Y", "audio/xy-trainer.mp3"],
  11: ["Battle! Rival — Pokémon X & Y", "audio/xy-rival.mp3"],
  12: ["Battle! Trainer — Pokémon Omega Ruby & Alpha Sapphire", "audio/oras-trainer.mp3"],
  13: ["Battle! Rival — Pokémon Omega Ruby & Alpha Sapphire", "audio/oras-rival.mp3"],
  14: ["Battle! Trainer — Pokémon Sun & Moon", "audio/sm-trainer.mp3"],
  15: ["Battle! Rival — Pokémon Sun & Moon", "audio/sm-rival.mp3"],
};

const SPECIAL_TOURNAMENTS =
  /^\|rated\|(Smogon Premier League|National Pokemon Association|World Cup of Pokemon|Smogon Champions League)/m;
const DOGARS = /^\|(switch|drag|replace)\|p[1-4][a-c]?: [^|]*dogars[^|]*\|Koffing[,|]/im;
const SEGMENT = /^[a-z0-9-]+$/;
const MAX_INPUT = 2048;
const MAX_LOG = 4_000_000;

export class LinkError extends Error {}

export function parseLink(raw) {
  let text = String(raw ?? "").trim();
  if (!text || text.length > MAX_INPUT) throw new LinkError("Paste a battle link, replay link or battle number.");
  text = text.split("#", 1)[0].split("?", 1)[0].replace(/\/+$/, "");
  // Battle numbers exceed 2^53 only in theory; BigInt keeps the modulo exact anyway.
  if (/^\d+$/.test(text)) return [BigInt(text), null];

  let segment = text.slice(text.lastIndexOf("/") + 1).toLowerCase();
  if (segment.endsWith(".log")) segment = segment.slice(0, -4);
  if (segment.startsWith("battle-")) segment = segment.slice("battle-".length);
  const parts = SEGMENT.test(segment) ? segment.split("-") : [];
  const numeric = parts.flatMap((part, i) => (/^\d+$/.test(part) ? [i] : []));
  const i = numeric.at(-1);
  if (i === undefined || i === 0) throw new LinkError("Could not find the battle number in this link.");

  let replayId = parts.slice(0, i + 1).join("-");
  // Private replays keep their "<token>pw" suffix in the log URL.
  if (parts.length === i + 2 && parts.at(-1).endsWith("pw")) replayId += "-" + parts.at(-1);
  return [BigInt(parts[i]), replayId];
}

export const baseTrack = (number) => 1 + Number(BigInt(number) % 15n);

function teamPreviewOverride(log) {
  const ludicolo = {};
  const dancing = {};
  for (const line of log.split(/\r?\n/)) {
    const fields = line.split("|");
    if (fields.length < 4 || fields[1] !== "poke") continue;
    const side = fields[2];
    const species = fields[3].split(",", 1)[0];
    if (species === "Ludicolo") ludicolo[side] = (ludicolo[side] || 0) + 1;
    if (species === "Ludicolo" || species === "Lombre") dancing[side] = (dancing[side] || 0) + 1;
  }
  for (const side of ["p1", "p2", "p3", "p4"]) {
    if ((ludicolo[side] || 0) >= 2) return [-3, "two or more Ludicolo on the same side of team preview"];
    if ((dancing[side] || 0) >= 2) return [-2, "two or more Ludicolo/Lombre on the same side of team preview"];
  }
  return null;
}

export function inspectReplay(log) {
  let override = null;
  let reason = "";
  if (SPECIAL_TOURNAMENTS.test(log)) [override, reason] = [-101, "special tournament detected in the replay"];
  // Team preview runs after the tournament BGM, so it can replace it.
  if (("\n" + log).includes("\n|teampreview|")) {
    const preview = teamPreviewOverride(log);
    if (preview) [override, reason] = preview;
  }
  return [override, reason, DOGARS.test(log)];
}

export async function fetchReplayLog(replayId, timeoutMs = 8000) {
  if (!replayId || !SEGMENT.test(replayId)) return null;
  try {
    const response = await fetch(`${REPLAY_BASE}/${replayId}.log`, { signal: AbortSignal.timeout(timeoutMs) });
    if (!response.ok) return null;
    const text = await response.text();
    return text.slice(0, MAX_LOG);
  } catch {
    return null;
  }
}

export async function resolve(link, { useReplay = true, fetchLog = fetchReplayLog } = {}) {
  const [number, replayId] = parseLink(link);
  const base = baseTrack(number);
  const result = {
    battle_number: number.toString(),
    formula: `1 + (${number} % 15) = ${base}`,
    base_track: base,
    track: base,
    reason: "",
    dogars: false,
    replay_id: replayId,
    replay: "not checked",
    source: SOURCE_URL,
  };
  if (useReplay && replayId) {
    const log = await fetchLog(replayId);
    if (log === null) {
      result.replay = "not publicly available";
    } else {
      result.replay = "found";
      const [override, reason, dogars] = inspectReplay(log);
      if (override !== null) [result.track, result.reason] = [override, reason];
      result.dogars = dogars;
    }
  }
  const [name, file] = TRACKS[result.track];
  Object.assign(result, { name, file, audio_url: AUDIO_BASE + file });
  if (result.dogars) result.dogars_track = TRACKS[-1][0];
  return result;
}
