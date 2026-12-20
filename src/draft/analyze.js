import { validateDraft } from "./index.js";
import { findDraftEvidence } from "./evidence.js";
import { analyzeDraftContext } from "./context.js";
import { analyzeMapGeometry } from "./map-geometry.js";
import { analyzeBrawlerProfiles } from "./brawler-profiles.js";
import { analyzeMapFit } from "./map-fit.js";

/**
 * Analyze a complete draft against the verified Ranked evidence registry.
 * Scores are withheld unless every user-vs-opponent pick pair has exactly
 * one unambiguous evidence value for the exact map and mode.
 */
export function analyzeDraft(draft, playerPool = [], evidenceRecords = [], mapProfiles = [], brawlerProfiles = [], mapFitRules = []) {
  const validation = validateDraft(draft, playerPool);

  if (!validation.valid) {
    return {
      status: "invalid_draft",
      score: null,
      scale: [-10, 10],
      validation,
      context: analyzeDraftContext(draft, playerPool),
      map_geometry: analyzeMapGeometry(draft, mapProfiles),
      brawler_profiles: analyzeBrawlerProfiles(draft, brawlerProfiles),
      map_fit: analyzeMapFit(draft, analyzeMapGeometry(draft, mapProfiles), analyzeBrawlerProfiles(draft, brawlerProfiles), mapFitRules),
      coverage: { possible_pairs: 0, covered_pairs: 0, ratio: 0 },
      evidence: [],
      conflicts: [],
      rationale: ["Fix draft validation errors before analysis."]
    };
  }

  const context = analyzeDraftContext(draft, playerPool);
  const lookup = findDraftEvidence(draft, evidenceRecords);
  const byPair = new Map();

  for (const item of lookup.matched_pairs) {
    const key = `${item.user_brawler}::${item.opponent_brawler}`;
    const values = byPair.get(key) ?? new Set();
    values.add(item.advantage);
    byPair.set(key, values);
  }

  const conflicts = [...byPair.entries()]
    .filter(([, values]) => values.size > 1)
    .map(([pair, values]) => ({ pair, advantages: [...values].sort((a, b) => a - b) }));

  const coveredPairs = byPair.size;
  const possiblePairs = lookup.possible_pairs;
  const ratio = possiblePairs === 0 ? 0 : coveredPairs / possiblePairs;
  const complete = possiblePairs > 0 && coveredPairs === possiblePairs && conflicts.length === 0;

  let score = null;
  let status = "insufficient_matchup_data";
  const rationale = [];

  if (complete) {
    const total = [...byPair.values()].reduce((sum, values) => sum + [...values][0], 0);
    score = Math.round((total / possiblePairs) * 5 * 100) / 100;
    status = "scored";
    rationale.push("Every user-vs-opponent pick pair has exactly one verified Ranked evidence value.");
    rationale.push("Score is the mean pairwise advantage scaled from -2..+2 to -10..+10.");
  } else {
    rationale.push("A numeric score is withheld until every opposing pick pair has verified Ranked evidence.");
    if (conflicts.length) rationale.push("Conflicting verified records exist for one or more pairs; resolve them before scoring.");
  }

  return {
    status,
    score,
    scale: [-10, 10],
    validation,
    context,
    map_geometry: analyzeMapGeometry(draft, mapProfiles),
    brawler_profiles: analyzeBrawlerProfiles(draft, brawlerProfiles),
    map_fit: analyzeMapFit(draft, analyzeMapGeometry(draft, mapProfiles), analyzeBrawlerProfiles(draft, brawlerProfiles), mapFitRules),
    coverage: {
      possible_pairs: possiblePairs,
      covered_pairs: coveredPairs,
      ratio: Math.round(ratio * 1000) / 1000
    },
    evidence: lookup.matched_pairs,
    rejected_records: lookup.rejected_records,
    conflicts,
    rationale
  };
}
