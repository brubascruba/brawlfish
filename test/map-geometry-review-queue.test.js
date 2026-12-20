import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const queue = JSON.parse(readFileSync(new URL("../data/map_geometry_review_queue.json", import.meta.url), "utf8"));
const requiredModes = ["Gem Grab", "Brawl Ball", "Hot Zone", "Heist", "Bounty", "Knockout"];
const geometryKeys = ["open_sightlines", "wall_density", "bush_density", "water_barriers", "choke_points", "destructible_cover"];

test("review queue covers all 24 core Ranked Season 52 maps", () => {
  assert.equal(queue.maps.length, 24);
  assert.deepEqual([...new Set(queue.maps.map(item => item.mode))].sort(), [...requiredModes].sort());
  for (const mode of requiredModes) assert.equal(queue.maps.filter(item => item.mode === mode).length, 4);
});

test("every map has a unique layout asset and HTTPS provenance", () => {
  const ids = queue.maps.map(item => item.asset_id);
  assert.equal(new Set(ids).size, 24);
  for (const item of queue.maps) {
    assert.match(item.image_url, /^https:\/\/cdn\.brawlify\.com\/maps\/regular\/\d+\.png$/);
    assert.ok(item.image_url.endsWith(`/${item.asset_id}.png`));
  }
});

test("candidate annotations are explicitly provisional and not engine eligible", () => {
  assert.equal(queue.status, "provisional_not_engine_eligible");
  for (const item of queue.maps) {
    assert.equal(item.review_status, "needs_human_review");
    assert.equal(item.confidence, "provisional");
    for (const key of geometryKeys) {
      assert.ok(Number.isInteger(item.candidate_geometry[key]));
      assert.ok(item.candidate_geometry[key] >= 0 && item.candidate_geometry[key] <= 3);
    }
  }
});

test("all provisional candidates remain separate from the production geometry registry", () => {
  const production = JSON.parse(readFileSync(new URL("../data/map_geometry.json", import.meta.url), "utf8"));
  assert.deepEqual(production.profiles, []);
});
