const TEAMS = ["user", "opponent"];

export function expectedPickTeams(firstPickTeam) {
  const other = firstPickTeam === "user" ? "opponent" : "user";
  return [firstPickTeam, other, other, firstPickTeam, firstPickTeam, other];
}

export function validateDraft(draft, playerPool = []) {
  const errors = [];
  const warnings = [];
  const nonEmpty = value => typeof value === "string" && value.trim().length > 0;

  if (!draft || typeof draft !== "object" || Array.isArray(draft)) {
    return { valid: false, errors: ["Draft must be an object."], warnings };
  }
  if (!nonEmpty(draft.mode)) errors.push("mode is required.");
  if (!nonEmpty(draft.map)) errors.push("map is required.");
  if (!TEAMS.includes(draft.firstPickTeam)) errors.push('firstPickTeam must be "user" or "opponent".');
  if (!TEAMS.includes(draft.userTeam)) errors.push('userTeam must be "user" or "opponent".');

  const bans = Array.isArray(draft.bans) ? draft.bans : [];
  if (!Array.isArray(draft.bans)) errors.push("bans must be an array.");
  if (bans.some(name => !nonEmpty(name))) errors.push("Every ban must be a non-empty brawler name.");
  const seen = new Set(bans.filter(nonEmpty));
  if (seen.size !== bans.length) errors.push("Duplicate or invalid brawlers found in bans.");

  const picks = Array.isArray(draft.picks) ? draft.picks : [];
  if (!Array.isArray(draft.picks)) errors.push("picks must be an array.");
  if (picks.length !== 6) errors.push("A complete 1-2-2-1 draft must contain exactly 6 picks.");

  if (TEAMS.includes(draft.firstPickTeam) && picks.length === 6) {
    const expected = expectedPickTeams(draft.firstPickTeam);
    picks.forEach((pick, index) => {
      if (!pick || typeof pick !== "object") {
        errors.push(`Pick ${index + 1} must be an object.`);
        return;
      }
      if (pick.step !== undefined && pick.step !== index + 1) errors.push(`Pick ${index + 1} must have step ${index + 1}.`);
      if (pick.team !== expected[index]) errors.push(`Pick ${index + 1} must belong to team "${expected[index]}".`);
      if (!nonEmpty(pick.brawler)) {
        errors.push(`Pick ${index + 1} needs a brawler name.`);
        return;
      }
      if (seen.has(pick.brawler)) errors.push(`Brawler "${pick.brawler}" appears more than once across bans and picks.`);
      seen.add(pick.brawler);
      if (pick.team === draft.userTeam && playerPool.length > 0 && !playerPool.includes(pick.brawler)) {
        errors.push(`User pick "${pick.brawler}" is outside the configured player pool.`);
      }
    });
  }

  if (playerPool.length === 0) warnings.push("Player pool was not supplied; pool restrictions were not checked.");
  if (draft.userSlot === undefined) warnings.push("userSlot is not supplied; seat-specific constraints were not checked.");
  return { valid: errors.length === 0, errors, warnings };
}

export function evaluateDraft(draft, playerPool = []) {
  const validation = validateDraft(draft, playerPool);
  if (!validation.valid) {
    return { status: "invalid_draft", score: null, scale: [-10, 10], validation, components: [], rationale: ["Fix validation errors before evaluation."] };
  }
  return {
    status: "insufficient_matchup_data",
    score: null,
    scale: [-10, 10],
    validation,
    components: [],
    rationale: [
      "Draft structure is valid.",
      "No verified map/mode matchup, synergy, counter, or current-meta dataset is configured.",
      "A numeric advantage score is withheld rather than fabricated."
    ]
  };
}
