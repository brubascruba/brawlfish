/**
 * BrawlFish Draft Engine
 *
 * This first version validates draft structure and player-pool constraints.
 * It deliberately does not invent matchup scores or win probabilities.
 */

export const DRAFT_BLOCKS = [1, 2, 2, 1];
export const EVALUATION_TAGS = ["!!", "!", "?!", "?", "??"];

const VALID_TEAMS = new Set(["user", "opponent"]);

function issue(code, message, details = {}) {
  return { code, message, ...details };
}

function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0;
}

/**
 * Expected sequence is expressed explicitly as team labels.
 * For a first-pick team of "user", the blocks are:
 * user, opponent/opponent, user/user, opponent.
 */
export function expectedPickTeams(firstPickTeam) {
  if (!VALID_TEAMS.has(firstPickTeam)) {
    throw new TypeError('firstPickTeam must be "user" or "opponent"');
  }

  const other = firstPickTeam === "user" ? "opponent" : "user";
  return [
    ...Array(DRAFT_BLOCKS[0]).fill(firstPickTeam),
    ...Array(DRAFT_BLOCKS[1]).fill(other),
    ...Array(DRAFT_BLOCKS[2]).fill(firstPickTeam),
    ...Array(DRAFT_BLOCKS[3]).fill(other)
  ];
}

/**
 * Validate a completed 6-pick draft.
 *
 * Input:
 * {
 *   firstPickTeam: "user" | "opponent",
 *   playerPool: string[],
 *   bans: string[],
 *   picks: [{ step: 1..6, team: "user"|"opponent", brawler: string }]
 * }
 */
export function validateDraft(input) {
  const issues = [];

  if (!input || typeof input !== "object") {
    return { valid: false, issues: [issue("INVALID_INPUT", "Draft input must be an object.")] };
  }

  const { firstPickTeam, playerPool, bans, picks } = input;

  if (!VALID_TEAMS.has(firstPickTeam)) {
    issues.push(issue("INVALID_FIRST_PICK_TEAM", 'firstPickTeam must be "user" or "opponent".'));
  }

  if (!Array.isArray(playerPool) || playerPool.some((name) => !isNonEmptyString(name))) {
    issues.push(issue("INVALID_PLAYER_POOL", "playerPool must be an array of non-empty brawler names."));
  }

  if (!Array.isArray(bans)) {
    issues.push(issue("INVALID_BANS", "bans must be an array."));
  }

  if (!Array.isArray(picks)) {
    issues.push(issue("INVALID_PICKS", "picks must be an array."));
  }

  if (issues.length > 0) return { valid: false, issues };

  const pool = new Set(playerPool);
  const banned = new Set();
  for (const name of bans) {
    if (!isNonEmptyString(name)) {
      issues.push(issue("INVALID_BAN_NAME", "Every ban must have a non-empty brawler name."));
      continue;
    }
    if (banned.has(name)) {
      issues.push(issue("DUPLICATE_BAN", `Brawler "${name}" is banned more than once.`, { brawler: name }));
    }
    banned.add(name);
  }

  if (picks.length !== 6) {
    issues.push(issue("PICK_COUNT", "A completed 1-2-2-1 draft must contain exactly 6 picks.", { actual: picks.length }));
  }

  const expected = expectedPickTeams(firstPickTeam);
  const seenPicks = new Set();

  picks.forEach((pick, index) => {
    const expectedStep = index + 1;
    if (!pick || typeof pick !== "object") {
      issues.push(issue("INVALID_PICK", `Pick at index ${index} must be an object.`));
      return;
    }

    if (pick.step !== expectedStep) {
      issues.push(issue("INVALID_STEP", `Expected pick step ${expectedStep}.`, { actual: pick.step }));
    }

    if (!VALID_TEAMS.has(pick.team)) {
      issues.push(issue("INVALID_TEAM", `Pick ${expectedStep} has an invalid team.`, { actual: pick.team }));
    } else if (expected[ index ] && pick.team !== expected[index]) {
      issues.push(issue("PICK_ORDER", `Pick ${expectedStep} should belong to ${expected[index]} under 1-2-2-1 order.`, {
        expectedTeam: expected[index],
        actualTeam: pick.team
      }));
    }

    if (!isNonEmptyString(pick.brawler)) {
      issues.push(issue("INVALID_BRAWLER_NAME", `Pick ${expectedStep} needs a brawler name.`));
      return;
    }

    if (seenPicks.has(pick.brawler)) {
      issues.push(issue("DUPLICATE_PICK", `Brawler "${pick.brawler}" is picked more than once.`, { brawler: pick.brawler }));
    }
    seenPicks.add(pick.brawler);

    if (banned.has(pick.brawler)) {
      issues.push(issue("PICKED_BANNED_BRAWLER", `Brawler "${pick.brawler}" was banned and cannot be picked.`, { brawler: pick.brawler }));
    }

    if (pick.team === "user" && !pool.has(pick.brawler)) {
      issues.push(issue("OUT_OF_POOL", `"${pick.brawler}" is not in the player's configured power-11 pool.`, { brawler: pick.brawler }));
    }
  });

  return { valid: issues.length === 0, issues };
}

/**
 * Returns a conservative baseline. A numerical score is withheld until
 * verified map/mode matchup and synergy evidence is supplied in a later layer.
 */
export function evaluateDraft(input) {
  const validation = validateDraft(input);

  if (!validation.valid) {
    return {
      status: "invalid_draft",
      score: null,
      tag: null,
      confidence: "none",
      validation
    };
  }

  return {
    status: "insufficient_matchup_data",
    score: null,
    tag: null,
    confidence: "not_scored",
    validation,
    explanation: "Draft structure is valid, but no verified map/mode matchup, synergy, or counter-pick dataset is configured. BrawlFish will not fabricate a score.",
    nextDataNeeded: ["mode", "map", "verified_brawler_matchups", "team_synergy_rules", "source_provenance"]
  };
}
