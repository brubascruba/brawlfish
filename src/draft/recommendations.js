import { validateEvidenceRecord } from "./evidence.js";
import { expectedPickTeams } from "./index.js";

function isName(value) {
  return typeof value === "string" && value.trim().length > 0;
}

/**
 * Rank available player-pool brawlers for the user's next pick.
 * This is a narrow matchup-only helper: it does not claim to model synergy,
 * bans' strategic value, pick-order leverage, geometry, or the current meta.
 */
export function rankNextPickCandidates(draft, playerPool = [], evidenceRecords = []) {
  const errors = [];
  if (!draft || typeof draft !== "object" || Array.isArray(draft)) {
    return { status: "invalid_draft", recommendations: [], errors: ["Draft must be an object."] };
  }
  for (const field of ["map", "mode"]) {
    if (!isName(draft[field])) errors.push(`${field} is required.`);
  }
  if (!["user", "opponent"].includes(draft.firstPickTeam)) errors.push('firstPickTeam must be "user" or "opponent".');
  if (!["user", "opponent"].includes(draft.userTeam)) errors.push('userTeam must be "user" or "opponent".');
  if (!Array.isArray(playerPool) || playerPool.length === 0 || playerPool.some(name => !isName(name))) {
    errors.push("A non-empty playerPool of brawler names is required.");
  } else if (new Set(playerPool).size !== playerPool.length) {
    errors.push("playerPool must not contain duplicate brawler names.");
  }
  if (!Array.isArray(evidenceRecords)) errors.push("evidenceRecords must be an array.");
  if (!Array.isArray(draft.picks) || draft.picks.length > 5) {
    errors.push("picks must be an array containing zero to five completed picks.");
  }
  if (!Array.isArray(draft.bans)) errors.push("bans must be an array.");
  if (errors.length) return { status: "invalid_draft", recommendations: [], errors };

  const bans = draft.bans;
  const picks = draft.picks;
  const used = new Set();
  for (const name of bans) {
    if (!isName(name) || used.has(name)) errors.push("Bans must contain unique, non-empty brawler names.");
    used.add(name);
  }
  const expected = expectedPickTeams(draft.firstPickTeam);
  for (let i = 0; i < picks.length; i++) {
    const pick = picks[i];
    if (!pick || typeof pick !== "object" || pick.step !== i + 1 ||
        pick.team !== expected[i] || !isName(pick.brawler)) {
      errors.push(`Pick ${i + 1} does not match the required 1-2-2-1 sequence.`);
      continue;
    }
    if (used.has(pick.brawler)) errors.push(`Brawler "${pick.brawler}" is duplicated in bans or picks.`);
    used.add(pick.brawler);
    if (pick.team === draft.userTeam && !playerPool.includes(pick.brawler)) {
      errors.push(`User pick "${pick.brawler}" is outside the configured player pool.`);
    }
  }
  if (errors.length) return { status: "invalid_draft", recommendations: [], errors };

  const nextTeam = expected[picks.length];
  if (nextTeam !== draft.userTeam) {
    return {
      status: "not_user_turn",
      next_step: picks.length + 1,
      next_team: nextTeam,
      recommendations: [],
      errors: []
    };
  }

  const revealedOpponents = picks
    .filter(pick => pick.team !== draft.userTeam)
    .map(pick => pick.brawler);
  if (revealedOpponents.length === 0) {
    return {
      status: "insufficient_matchup_data",
      next_step: picks.length + 1,
      next_team: nextTeam,
      recommendations: [],
      errors: [],
      rationale: ["No opposing picks have been revealed yet; matchup-based candidate ranking is not possible."]
    };
  }

  const candidates = playerPool.filter(name => !used.has(name));
  const recommendations = [];
  const rejected = [];

  for (const candidate of candidates) {
    const values = [];
    let complete = true;
    const candidateEvidence = [];

    for (const opponent of revealedOpponents) {
      const records = evidenceRecords.filter(record =>
        record?.map === draft.map &&
        record?.mode === draft.mode &&
        record?.user_brawler === candidate &&
        record?.opponent_brawler === opponent
      );
      const valid = records.filter(record => {
        const check = validateEvidenceRecord(record);
        return check.valid && record.scope === "ranked" && record.confidence === "verified";
      });
      const advantages = [...new Set(valid.map(record => record.advantage))];
      if (advantages.length !== 1) {
        complete = false;
        rejected.push({
          brawler: candidate,
          opponent_brawler: opponent,
          reason: advantages.length > 1 ? "conflicting_verified_evidence" : "missing_verified_ranked_evidence"
        });
        break;
      }
      values.push(advantages[0]);
      candidateEvidence.push(...valid.filter(record => record.advantage === advantages[0]).map(record => ({
        evidence_id: record.evidence_id,
        opponent_brawler: opponent,
        advantage: record.advantage,
        source_name: record.source_name,
        source_url: record.source_url
      })));
    }

    if (complete && values.length === revealedOpponents.length) {
      const score = Math.round((values.reduce((sum, value) => sum + value, 0) / values.length) * 5 * 100) / 100;
      recommendations.push({
        brawler: candidate,
        score,
        evidence_coverage: { covered: values.length, required: revealedOpponents.length },
        evidence: candidateEvidence
      });
    }
  }

  recommendations.sort((a, b) => b.score - a.score || a.brawler.localeCompare(b.brawler));

  return {
    status: recommendations.length ? "ranked" : "insufficient_matchup_data",
    next_step: picks.length + 1,
    next_team: nextTeam,
    revealed_opponents: revealedOpponents,
    recommendations,
    rejected_candidates: rejected,
    errors: [],
    rationale: recommendations.length
      ? [
          "Candidates are ranked only when every revealed opposing pick has one unambiguous verified Ranked matchup value for this exact map and mode.",
          "Scores are matchup-only means scaled from -2..+2 to -10..+10; they are not full draft evaluations."
        ]
      : ["No remaining candidate has complete, unambiguous verified Ranked evidence against every revealed opposing pick."]
  };
}
