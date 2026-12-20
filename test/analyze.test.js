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
