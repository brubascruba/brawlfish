import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const queue = JSON.parse(readFileSync(new URL("../data/brawler_profile_review_queue.json", import.meta.url), "utf8"));
const production = JSON.parse(readFileSync(new URL("../data/brawler_profiles.json", import.meta.url), "utf8"));
const profile = JSON.parse(readFileSync(new URL("../data/brawlfish.json", import.meta.url), "utf8"));

test("review queue contains only provisional, non-engine-eligible class candidates", () => {
  assert.equal(queue.policy.engine_eligible, false);
  assert.equal(queue.policy.review_status, "needs_human_review");
  assert.ok(queue.confirmed_candidates.length >= 10);
  for (const item of queue.confirmed_candidates) {
    assert.equal(item.engine_eligible, false);
    assert.equal(item.review_status, "needs_human_review");
    assert.equal(item.candidate_trait.trait, "role_tags");
    assert.equal(item.candidate_trait.confidence, "provisional");
    assert.equal(item.candidate_trait.status, "needs_human_review");
    assert.match(item.candidate_trait.source_url, /^https:\/\//);
    assert.ok(queue.class_mapping[item.game_class]);
    assert.equal(item.candidate_trait.value, queue.class_mapping[item.game_class]);
  }
});

test("ambiguous and not-yet-reviewed pool names remain explicit", () => {
  const pending = new Set(queue.pending_identity_checks.map(item => item.player_pool_name.toLowerCase()));
  assert.ok(pending.has("thunderfrogs"));
  const thunderfrogs = queue.pending_identity_checks.find(item => item.player_pool_name.toLowerCase() === "thunderfrogs");
  assert.match(thunderfrogs.reason, /User confirmed the English, non-localized name.*Thunderfrogs/i);
  assert.match(thunderfrogs.reason, /Exact game-data identity and ID remain unverified/i);
  assert.ok(profile.player_profile.brawlers.some(name => name.toLowerCase() === "thunderfrogs"));
  assert.ok(pending.has("otis"));
  assert.ok(pending.has("janet"));
  assert.ok(pending.has("edgar"));
  assert.ok(pending.has("draco"));
});

test("provisional candidates never leak into production profile registry", () => {
  assert.deepEqual(production.profiles, []);
});
