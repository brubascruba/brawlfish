import { validateDraft } from "./index.js";

const PICK_ROLES = [
  "opening_pick",
  "response_pick",
  "response_pick",
  "middle_pick",
  "middle_pick",
  "closing_pick"
];

const ROLE_NOTES = {
  opening_pick: "Opening selection: establishes the first visible choice, but cannot be judged strong or weak without map/mode matchup evidence.",
  response_pick: "Response window: this pick is part of the opposing team's two-pick response block; evaluate the pair together when synergy and counter evidence exists.",
  middle_pick: "Middle selection: this pick is made after the opponent has shown two choices; its quality depends on the revealed matchup and remaining pool.",
  closing_pick: "Closing selection: the final pick has the most draft information available, but its quality still requires verified matchup evidence."
};

/**
 * Describe draft timing and pool effects without inventing matchup strength.
 * This module intentionally emits no numeric advantage score.
 */
export function analyzeDraftContext(draft, playerPool = []) {
  const validation = validateDraft(draft, playerPool);
  if (!validation.valid) {
    return {
      status: "invalid_draft",
      validation,
      pick_timing: [],
      ban_impact: { user_pool_brawlers_banned: [], count: 0 },
      first_pick_team: draft?.firstPickTeam ?? null,
      user_has_opening_pick: null,
      user_has_closing_pick: null,
      limitations: ["Correct validation errors before interpreting draft context."]
    };
  }

  const pickTiming = draft.picks.map((pick, index) => ({
    step: pick.step,
    team: pick.team,
    brawler: pick.brawler,
    role: PICK_ROLES[index],
    note: ROLE_NOTES[PICK_ROLES[index]]
  }));

  const userPoolBrawlersBanned = draft.bans.filter(name => playerPool.includes(name));
  const userHasOpeningPick = draft.firstPickTeam === draft.userTeam;
  const userHasClosingPick = !userHasOpeningPick;

  return {
    status: "context_only",
    validation,
    pick_timing: pickTiming,
    ban_impact: {
      user_pool_brawlers_banned: userPoolBrawlersBanned,
      count: userPoolBrawlersBanned.length,
      note: userPoolBrawlersBanned.length
        ? "These bans remove brawlers from the configured player pool; this does not measure how valuable the bans were."
        : "No configured player-pool brawlers were banned."
    },
    first_pick_team: draft.firstPickTeam,
    user_has_opening_pick: userHasOpeningPick,
    user_has_closing_pick: userHasClosingPick,
    draft_order_note: userHasOpeningPick
      ? "Your team has the opening pick; the opponent receives the final pick."
      : "The opponent has the opening pick; your team receives the final pick.",
    limitations: [
      "Pick timing describes information order, not pick quality.",
      "No counter, synergy, map-geometry, or meta-strength claim is made without matching verified evidence.",
      "Bans are reported only as pool availability changes; ban value is not inferred."
    ]
  };
}
