import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { inspectReplay, LinkError, parseLink, baseTrack, resolve, TRACKS } from "../static/music.js";

const CASES = JSON.parse(readFileSync(new URL("./cases.json", import.meta.url)));

test("links", () => {
  for (const c of CASES.links) {
    const [number, replayId] = parseLink(c.input);
    assert.deepEqual([number.toString(), replayId], [c.number, c.replay_id], c.input);
    assert.equal(baseTrack(number), c.track, c.input);
  }
});

test("invalid input", () => {
  for (const link of CASES.invalid) assert.throws(() => parseLink(link), LinkError, link.slice(0, 30));
});

test("replays", () => {
  for (const c of CASES.replays) {
    const [override, , dogars] = inspectReplay(c.log);
    assert.deepEqual([override, dogars], [c.override, c.dogars], c.name);
  }
});

test("resolve", async () => {
  for (let n = 1; n <= 15; n++) assert.ok(TRACKS[n]);
  const ludicolo = "|poke|p1|Ludicolo, L50|\n|poke|p1|Ludicolo, L50|\n|teampreview|\n";
  const found = await resolve("battle-gen9ou-15", { fetchLog: async () => ludicolo });
  assert.deepEqual([found.base_track, found.track, found.replay], [1, -3, "found"]);
  const missing = await resolve("battle-gen9ou-15", { fetchLog: async () => null });
  assert.equal(missing.replay, "not publicly available");
  let called = false;
  await resolve("15", { fetchLog: async () => (called = true) });
  assert.equal(called, false);
  const plain = await resolve("battle-gen9ou-16", { useReplay: false });
  assert.equal(plain.audio_url, "https://play.pokemonshowdown.com/audio/dpp-rival.mp3");
});
