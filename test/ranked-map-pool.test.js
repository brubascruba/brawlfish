import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const dataset = JSON.parse(readFileSync(new URL("../data/ranked_map_pool_2026-12-20.json", import.meta.url), "utf8"));
import { validateRankedMapPool, isRankedMap, getRankedMapsForMode, CORE_RANKED_MODES } from "../src/draft/ranked-map-pool.js";

test("current snapshot contains the six core Ranked modes and 24 maps", () => {
  assert.equal(validateRankedMapPool(dataset).valid, true);
  assert.deepEqual(dataset.modes.map(item => item.mode).sort(), [...CORE_RANKED_MODES].sort());
  assert.equal(dataset.modes.reduce((sum, item) => sum + item.maps.length, 0), 24);
});

test("each core mode contains four maps", () => {
  for (const entry of dataset.modes) assert.equal(entry.maps.length, 4);
});

test("recognizes an exact Ranked mode/map pair", () => {
  assert.equal(isRankedMap("Hot Zone", "Ring of Fire", dataset), true);
  assert.equal(isRankedMap("Heist", "Ring of Fire", dataset), false);
});

test("returns a defensive copy of maps for a mode", () => {
  const maps = getRankedMapsForMode("Gem Grab", dataset);
  assert.equal(maps.length, 4);
  maps.push("not a real map");
  assert.equal(getRankedMapsForMode("Gem Grab", dataset).length, 4);
});

test("returns false for an unknown mode or map", () => {
  assert.equal(isRankedMap("Showdown", "Skull Creek", dataset), false);
  assert.equal(isRankedMap("Gem Grab", "Unknown Map", dataset), false);
});

test("rejects duplicate maps and duplicate modes", () => {
  const invalid = structuredClone(dataset);
  invalid.modes[0].maps[1] = invalid.modes[0].maps[0];
  invalid.modes[1].mode = invalid.modes[0].mode;
  assert.equal(validateRankedMapPool(invalid).valid, false);
});

test("rejects missing core modes and malformed provenance", () => {
  const invalid = structuredClone(dataset);
  invalid.modes = invalid.modes.filter(entry => entry.mode !== "Bounty");
  invalid.sources[0].url = "http://example.com";
  const result = validateRankedMapPool(invalid);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("Bounty")));
  assert.ok(result.errors.some(error => error.includes("HTTPS")));
});

test("does not accept an invalid dataset for lookup", () => {
  assert.deepEqual(getRankedMapsForMode("Gem Grab", {}), []);
});
