import test from "node:test";
import assert from "node:assert/strict";
import { analyzeDraftContext } from "../src/draft/context.js";

const makeDraft = (firstPickTeam = "user") => {
  const teams = firstPickTeam === "user"
    ? ["user", "opponent", "opponent", "user", "user", "opponent"]
    : ["opponent", "user", "user", "opponent", "opponent", "user"];
  return {
    mode: "Gem Grab",
    map: "Example Map",
    firstPickTeam,
    userTeam: "user",
    bans: ["Chester", "enemy-ban"],
    picks: teams.map((team, index) => ({
      step: index + 1,
      team,
      brawler: ["colt", "bull", "gus", "frank", "stu", "bo"][index]
    }))
  };
}

test("describes pick timing in the 1-2-2-1 sequence", () => {
  const result = analyzeDraftContext(makeDraft(), ["Chester", "colt", "frank", "stu"]);
  assert.equal(result.status, "context_only");
  assert.deepEqual(result.pick_timing.map(item => item.role), [
    "opening_pick", "response_pick", "response_pick",
    "middle_pick", "middle_pick", "closing_pick"
  ]);
});

test("identifies opening and closing pick ownership when user picks first", () => {
  const result = analyzeDraftContext(makeDraft("user"), []);
  assert.equal(result.user_has_opening_pick, true);
  assert.equal(result.user_has_closing_pick, false);
});

test("identifies opening and closing pick ownership when opponent picks first", () => {
  const result = analyzeDraftContext(makeDraft("opponent"), []);
  assert.equal(result.user_has_opening_pick, false);
  assert.equal(result.user_has_closing_pick, true);
});

test("reports only bans that remove configured pool brawlers", () => {
  const result = analyzeDraftContext(makeDraft(), ["Chester", "colt", "frank", "stu"]);
  assert.deepEqual(result.ban_impact.user_pool_brawlers_banned, ["Chester"]);
  assert.equal(result.ban_impact.count, 1);
});

test("does not claim pick strength or emit a numeric score", () => {
  const result = analyzeDraftContext(makeDraft(), []);
  assert.equal("score" in result, false);
  assert.ok(result.limitations.some(note => note.includes("Pick timing describes information order")));
});

test("rejects an invalid draft rather than generating context", () => {
  const draft = makeDraft();
  draft.picks.pop();
  const result = analyzeDraftContext(draft, []);
  assert.equal(result.status, "invalid_draft");
  assert.deepEqual(result.pick_timing, []);
});
