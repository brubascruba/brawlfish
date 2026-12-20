import test from "node:test";
import assert from "node:assert/strict";
import { validateEvidenceRecord, findDraftEvidence } from "../src/draft/evidence.js";

const record = {
  evidence_id: "EV-0001",
  map: "Example Map",
  mode: "Gem Grab",
  user_brawler: "Chester",
  opponent_brawler: "colt",
  advantage: 1,
  status: "active",
  scope: "ranked",
  confidence: "verified",
  source_name: "Reviewed match notes",
  source_url: "https://example.com/evidence",
  retrieved_at: "2026-12-20T00:00:00Z",
  rationale: "Example test fixture only; not a real matchup claim."
};

const draft = {
  map: "Example Map",
  mode: "Gem Grab",
  userTeam: "user",
  picks: [
    { team: "user", brawler: "Chester" },
    { team: "user", brawler: "frank" },
    { team: "user", brawler: "stu" },
    { team: "opponent", brawler: "colt" },
    { team: "opponent", brawler: "bull" },
    { team: "opponent", brawler: "gus" }
  ]
};

test("accepts a complete active verified evidence record", () => {
  assert.equal(validateEvidenceRecord(record).valid, true);
});

test("rejects out-of-range advantage and missing provenance", () => {
  const changed = { ...record, advantage: 4, source_url: "", retrieved_at: "not-a-date" };
  assert.equal(validateEvidenceRecord(changed).valid, false);
});

test("returns only active verified Ranked evidence", () => {
  const ranked = findDraftEvidence(draft, [record]);
  assert.equal(ranked.covered_pairs, 1);
  assert.equal(ranked.matched_pairs[0].evidence_id, "EV-0001");

  const esports = findDraftEvidence(draft, [{ ...record, evidence_id: "EV-0002", scope: "professional_esports" }]);
  assert.equal(esports.covered_pairs, 0);
  assert.equal(esports.rejected_records.length, 1);
});

test("does not match evidence from a different map", () => {
  const result = findDraftEvidence(draft, [{ ...record, map: "Other Map" }]);
  assert.equal(result.covered_pairs, 0);
});
