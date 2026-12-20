import test from "node:test";
import assert from "node:assert/strict";
import { evaluateDraft, expectedPickTeams, validateDraft } from "../src/draft-engine.js";

const playerPool = ["Chester", "colt", "frank", "stu", "gus", "dynamike"];

function validDraft() {
  const teams = expectedPickTeams("user");
  const names = ["Chester", "colt", "frank", "stu", "gus", "dynamike"];
  return {
    firstPickTeam: "user",
    playerPool,
    bans: ["edgar"],
    picks: names.map((brawler, index) => ({
      step: index + 1,
      team: teams[index],
      brawler
    }))
  };
}

test("accepts a structurally valid 1-2-2-1 draft", () => {
  assert.equal(validateDraft(validDraft()).valid, true);
});

test("rejects a pick outside the player's pool", () => {
  const draft = validDraft();
  draft.picks[0].brawler = "unknown-brawler";
  const result = validateDraft(draft);
  assert.equal(result.valid, false);
  assert.ok(result.issues.some((item) => item.code === "OUT_OF_POOL"));
});

test("rejects duplicate picks", () => {
  const draft = validDraft();
  draft.picks[1].brawler = draft.picks[0].brawler;
  const result = validateDraft(draft);
  assert.ok(result.issues.some((item) => item.code === "DUPLICATE_PICK"));
});

test("rejects a banned brawler being picked", () => {
  const draft = validDraft();
  draft.picks[0].brawler = "edgar";
  const result = validateDraft(draft);
  assert.ok(result.issues.some((item) => item.code === "PICKED_BANNED_BRAWLER"));
});

test("rejects incorrect 1-2-2-1 team sequence", () => {
  const draft = validDraft();
  draft.picks[1].team = "user";
  const result = validateDraft(draft);
  assert.ok(result.issues.some((item) => item.code === "PICK_ORDER"));
});

test("does not invent a numerical score without matchup data", () => {
  const result = evaluateDraft(validDraft());
  assert.equal(result.status, "insufficient_matchup_data");
  assert.equal(result.score, null);
});
