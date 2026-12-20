import test from "node:test";
import assert from "node:assert/strict";
import { analyzeDraft } from "../src/draft/analyze.js";

const draft = {
  map: "Example Map",
  mode: "Gem Grab",
  firstPickTeam: "user",
  userTeam: "user",
  bans: [],
  picks: [
    { step: 1, team: "user", brawler: "Chester" },
    { step: 2, team: "opponent", brawler: "colt" },
    { step: 3, team: "opponent", brawler: "bull" },
    { step: 4, team: "user", brawler: "frank" },
    { step: 5, team: "user", brawler: "stu" },
    { step: 6, team: "opponent", brawler: "gus" }
  ]
};

const evidence = [];
for (const userBrawler of ["Chester", "frank", "stu"]) {
  for (const opponentBrawler of ["colt", "bull", "gus"]) {
    evidence.push({
      evidence_id: `EV-${userBrawler}-${opponentBrawler}`,
      map: "Example Map",
      mode: "Gem Grab",
      user_brawler: userBrawler,
      opponent_brawler: opponentBrawler,
      advantage: 1,
      status: "active",
      scope: "ranked",
      confidence: "verified",
      source_name: "Test fixture",
      source_url: "https://example.com/evidence",
      retrieved_at: "2026-12-20T00:00:00Z",
      rationale: "Synthetic fixture only; not a real matchup claim."
    });
  }
}

test("withholds score when evidence coverage is incomplete", () => {
  const result = analyzeDraft(draft, [], evidence.slice(0, 2));
  assert.equal(result.score, null);
  assert.equal(result.status, "insufficient_matchup_data");
  assert.equal(result.coverage.possible_pairs, 9);
  assert.equal(result.context.status, "context_only");
  assert.equal(result.context.pick_timing.length, 6);
});

test("scores only with complete, unambiguous evidence coverage", () => {
  const result = analyzeDraft(draft, [], evidence);
  assert.equal(result.status, "scored");
  assert.equal(result.coverage.covered_pairs, 9);
  assert.equal(result.score, 5);
});

test("withholds score when evidence conflicts for a pair", () => {
  const result = analyzeDraft(draft, [], [...evidence, { ...evidence[0], evidence_id: "EV-CONFLICT", advantage: -1 }]);
  assert.equal(result.score, null);
  assert.equal(result.conflicts.length, 1);
});

test("rejects structurally invalid drafts", () => {
  const result = analyzeDraft({ ...draft, picks: [] }, [], evidence);
  assert.equal(result.status, "invalid_draft");
  assert.equal(result.score, null);
});

const mapProfile = {
  profile_id: "MAP-TEST",
  map: "Example Map",
  mode: "Gem Grab",
  scope: "game_reference",
  confidence: "verified",
  status: "active",
  geometry: {
    open_sightlines: 3,
    wall_density: 1,
    bush_density: 2,
    water_barriers: 0,
    choke_points: 2,
    destructible_cover: 1,
    lane_structure: "open"
  },
  source_name: "Synthetic fixture",
  source_url: "https://example.com/map",
  retrieved_at: "2026-12-20T00:00:00Z"
};

test("includes descriptive map geometry when an exact verified profile exists", () => {
  const result = analyzeDraft(draft, [], evidence, [mapProfile]);
  assert.equal(result.map_geometry.status, "available");
  assert.equal(result.map_geometry.map_context.geometry.open_sightlines, 3);
  assert.equal(result.score, 5);
});

test("keeps matchup score independent when map geometry is missing", () => {
  const result = analyzeDraft(draft, [], evidence, []);
  assert.equal(result.map_geometry.status, "insufficient_map_data");
  assert.equal(result.score, 5);
});

const brawlerProfile = {
  profile_id: "PROFILE-TEST",
  brawler: "Chester",
  traits: [{
    trait: "range_class",
    value: "medium",
    source_name: "Synthetic fixture",
    source_url: "https://example.com/brawler",
    retrieved_at: "2026-12-20T00:00:00Z",
    scope: "game_reference",
    confidence: "verified",
    status: "active"
  }]
};

test("includes sourced brawler traits as separate descriptive context", () => {
  const result = analyzeDraft(draft, [], evidence, [], [brawlerProfile]);
  assert.equal(result.brawler_profiles.status, "partial");
  assert.equal(result.brawler_profiles.brawlers[0].traits.range_class.value, "medium");
  assert.equal(result.score, 5);
  assert.equal("score" in result.brawler_profiles, false);
});

test("keeps matchup score unchanged when brawler profiles are missing", () => {
  const result = analyzeDraft(draft, [], evidence, [], []);
  assert.equal(result.brawler_profiles.status, "insufficient_brawler_data");
  assert.equal(result.score, 5);
});

const mapFitRule = {
  rule_id: "FIT-ANALYSIS-TEST",
  trait: "range_class",
  trait_value: "medium",
  geometry_feature: "open_sightlines",
  geometry_level: 3,
  effect: "supports",
  rationale: "Synthetic fixture only; not a real map-fit claim.",
  scope: "expert_review",
  confidence: "verified",
  status: "active",
  source_name: "Synthetic fixture",
  source_url: "https://example.com/map-fit",
  retrieved_at: "2026-12-20T00:00:00Z"
};

test("integrates qualitative map fit without changing matchup score", () => {
  const result = analyzeDraft(draft, [], evidence, [mapProfile], [brawlerProfile], [mapFitRule]);
  assert.equal(result.map_fit.status, "partial");
  assert.equal(result.map_fit.map_fit[0].findings[0].effect, "supports");
  assert.equal(result.score, 5);
  assert.equal("score" in result.map_fit, false);
});

test("withholds map fit when geometry or reviewed rules are missing", () => {
  const result = analyzeDraft(draft, [], evidence, [], [brawlerProfile], []);
  assert.equal(result.map_fit.status, "insufficient_context");
  assert.equal(result.score, 5);
});