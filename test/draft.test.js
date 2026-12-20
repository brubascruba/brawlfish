import test from "node:test";
import assert from "node:assert/strict";
import { validateDraft, evaluateDraft, expectedPickTeams } from "../src/draft/index.js";

const pool = ["Chester", "colt", "frank"];
const draft = {
  mode: "Gem Grab",
  map: "Example Map",
  firstPickTeam: "user",
  userTeam: "user",
  bans: ["bull"],
  picks: [
    { step: 1, team: "user", brawler: "Chester" },
    { step: 2, team: "opponent", brawler: "enemy-a" },
    { step: 3, team: "opponent", brawler: "enemy-b" },
    { step: 4, team: "user", brawler: "colt" },
    { step: 5, team: "user", brawler: "frank" },
    { step: 6, team: "opponent", brawler: "enemy-c" }
  ]
};

test("models the 1-2-2-1 pick sequence", () => {
  assert.deepEqual(expectedPickTeams("user"), ["user", "opponent", "opponent", "user", "user", "opponent"]);
  assert.deepEqual(expectedPickTeams("opponent"), ["opponent", "user", "user", "opponent", "opponent", "user"]);
});
test("accepts a structurally valid draft", () => assert.equal(validateDraft(draft, pool).valid, true));
test("rejects a user pick outside the player pool", () => {
  const changed = structuredClone(draft);
  changed.picks[0].brawler = "not-owned";
  assert.equal(validateDraft(changed, pool).valid, false);
});
test("rejects duplicate brawlers across bans and picks", () => {
  const changed = structuredClone(draft);
  changed.picks[0].brawler = "bull";
  assert.equal(validateDraft(changed, pool).valid, false);
});
test("withholds a numeric score without matchup evidence", () => {
  const result = evaluateDraft(draft, pool);
  assert.equal(result.status, "insufficient_matchup_data");
  assert.equal(result.score, null);
});
