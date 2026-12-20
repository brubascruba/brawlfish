import test from "node:test";
import assert from "node:assert/strict";
import { rankNextPickCandidates } from "../src/draft/recommendations.js";

const draft = {
  map: "Example Map",
  mode: "Gem Grab",
  firstPickTeam: "user",
  userTeam: "user",
  bans: ["bull"],
  picks: [
    { step: 1, team: "user", brawler: "Chester" },
    { step: 2, team: "opponent", brawler: "colt" },
    { step: 3, team: "opponent", brawler: "gus" }
  ]
};
const pool = ["Chester", "colt", "bull", "frank", "stu"];
function record(userBrawler, opponentBrawler, advantage, id = "EV") {
  return {
    evidence_id: `${id}-${userBrawler}-${opponentBrawler}`,
    map: "Example Map",
    mode: "Gem Grab",
    user_brawler: userBrawler,
    opponent_brawler: opponentBrawler,
    advantage,
    status: "active",
    scope: "ranked",
    confidence: "verified",
    source_name: "Synthetic test fixture",
    source_url: "https://example.com/evidence",
    retrieved_at: "2026-12-20T00:00:00Z",
    rationale: "Synthetic fixture only; not a real matchup claim."
  };
}

test("ranks candidates only with complete verified evidence against revealed opponents", () => {
  const evidence = [
    record("frank", "colt", 2), record("frank", "gus", 1),
    record("stu", "colt", -1), record("stu", "gus", 0)
  ];
  const result = rankNextPickCandidates(draft, pool, evidence);
  assert.equal(result.status, "ranked");
  assert.deepEqual(result.recommendations.map(x => x.brawler), ["frank", "stu"]);
  assert.equal(result.recommendations[0].score, 7.5);
  assert.equal(result.recommendations[1].score, -2.5);
});

test("does not recommend a banned, already-picked, or out-of-pool brawler", () => {
  const evidence = [
    record("frank", "colt", 1), record("frank", "gus", 1),
    record("stu", "colt", 1), record("stu", "gus", 1)
  ];
  const result = rankNextPickCandidates(draft, pool, evidence);
  const names = result.recommendations.map(x => x.brawler);
  assert.equal(names.includes("bull"), false);
  assert.equal(names.includes("Chester"), false);
  assert.equal(names.includes("colt"), false);
});

test("withholds ranking when any revealed-opponent matchup is missing", () => {
  const result = rankNextPickCandidates(draft, pool, [record("frank", "colt", 2)]);
  assert.equal(result.status, "insufficient_matchup_data");
  assert.deepEqual(result.recommendations, []);
});

test("withholds ranking for conflicting evidence", () => {
  const evidence = [
    record("frank", "colt", 2, "A"), record("frank", "colt", -2, "B"),
    record("frank", "gus", 1)
  ];
  const result = rankNextPickCandidates(draft, pool, evidence);
  assert.equal(result.status, "insufficient_matchup_data");
  assert.equal(result.recommendations.length, 0);
  assert.ok(result.rejected_candidates.some(x => x.reason === "conflicting_verified_evidence"));
});

test("returns not_user_turn when the next slot belongs to the opponent", () => {
  const changed = { ...draft, picks: draft.picks.slice(0, 1) };
  const result = rankNextPickCandidates(changed, pool, []);
  assert.equal(result.status, "not_user_turn");
  assert.equal(result.next_step, 2);
});

test("rejects malformed partial draft sequences", () => {
  const changed = { ...draft, picks: [{ step: 2, team: "opponent", brawler: "colt" }] };
  const result = rankNextPickCandidates(changed, pool, []);
  assert.equal(result.status, "invalid_draft");
});

test("rejects duplicate player-pool entries", () => {
  const result = rankNextPickCandidates(draft, [...pool, "frank"], []);
  assert.equal(result.status, "invalid_draft");
  assert.ok(result.errors.some(x => x.includes("duplicate brawler names")));
});

test("rejects non-array evidence input instead of throwing", () => {
  const result = rankNextPickCandidates(draft, pool, null);
  assert.equal(result.status, "invalid_draft");
  assert.ok(result.errors.some(x => x.includes("evidenceRecords must be an array")));
});

test("does not score evidence outside the exact map and mode", () => {
  const wrongContext = [
    { ...record("frank", "colt", 2), map: "Different Map" },
    { ...record("frank", "gus", 2), mode: "Knockout" }
  ];
  const result = rankNextPickCandidates(draft, pool, wrongContext);
  assert.equal(result.status, "insufficient_matchup_data");
  assert.deepEqual(result.recommendations, []);
});
