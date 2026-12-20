const REQUIRED_STRINGS = [
  "evidence_id",
  "map",
  "mode",
  "user_brawler",
  "opponent_brawler",
  "source_name",
  "source_url",
  "retrieved_at",
  "scope",
  "confidence",
  "rationale"
];

export function validateEvidenceRecord(record) {
  const errors = [];
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    return { valid: false, errors: ["Evidence record must be an object."] };
  }

  for (const field of REQUIRED_STRINGS) {
    if (typeof record[field] !== "string" || record[field].trim() === "") {
      errors.push(`${field} is required and must be a non-empty string.`);
    }
  }

  if (!Number.isFinite(record.advantage) || record.advantage < -2 || record.advantage > 2) {
    errors.push("advantage must be a number from -2 to +2, from the user's team perspective.");
  }
  if (!["ranked", "professional_esports", "game_reference"].includes(record.scope)) {
    errors.push("scope must be ranked, professional_esports, or game_reference.");
  }
  if (!["verified", "partial", "unverified"].includes(record.confidence)) {
    errors.push("confidence must be verified, partial, or unverified.");
  }
  if (record.status !== "active") {
    errors.push('Only records with status "active" may enter the evidence registry.');
  }
  if (typeof record.source_url === "string" && !/^https:\/\//.test(record.source_url)) {
    errors.push("source_url must use HTTPS.");
  }
  if (typeof record.retrieved_at === "string" && Number.isNaN(Date.parse(record.retrieved_at))) {
    errors.push("retrieved_at must be a valid date/time.");
  }

  return { valid: errors.length === 0, errors };
}

export function findDraftEvidence(draft, records = []) {
  const userPicks = draft.picks.filter(pick => pick.team === draft.userTeam);
  const opponentTeam = draft.userTeam === "user" ? "opponent" : "user";
  const opponentPicks = draft.picks.filter(pick => pick.team === opponentTeam);
  const matches = [];
  const rejected = [];

  for (const userPick of userPicks) {
    for (const opponentPick of opponentPicks) {
      const candidates = records.filter(record =>
        record.map === draft.map &&
        record.mode === draft.mode &&
        record.user_brawler === userPick.brawler &&
        record.opponent_brawler === opponentPick.brawler
      );

      for (const record of candidates) {
        const validation = validateEvidenceRecord(record);
        if (validation.valid && record.scope === "ranked" && record.confidence === "verified") {
          matches.push({
            evidence_id: record.evidence_id,
            user_brawler: record.user_brawler,
            opponent_brawler: record.opponent_brawler,
            advantage: record.advantage,
            rationale: record.rationale,
            source_name: record.source_name,
            source_url: record.source_url,
            retrieved_at: record.retrieved_at
          });
        } else {
          rejected.push({
            evidence_id: record.evidence_id ?? null,
            errors: validation.errors,
            reason: "Scoring lookup accepts only active, verified Ranked evidence."
          });
        }
      }
    }
  }

  return {
    matched_pairs: matches,
    rejected_records: rejected,
    possible_pairs: userPicks.length * opponentPicks.length,
    covered_pairs: new Set(matches.map(item => `${item.user_brawler}::${item.opponent_brawler}`)).size
  };
}
