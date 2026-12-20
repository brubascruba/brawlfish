import { BRAWLER_TRAIT_VALUES } from "./brawler-profiles.js";

const EFFECTS = ["supports","constrains","situational"];
const GEOMETRY_LEVELS = [0,1,2,3];
const GEOMETRY_FEATURES = [
  "open_sightlines","wall_density","bush_density","water_barriers",
  "choke_points","destructible_cover"
];

export function validateMapFitRule(rule) {
  const errors = [];
  if (!rule || typeof rule !== "object" || Array.isArray(rule)) {
    return {valid:false,errors:["Map-fit rule must be an object."]};
  }
  for (const field of ["rule_id","trait","trait_value","geometry_feature","rationale","source_name","source_url","retrieved_at"]) {
    if (typeof rule[field] !== "string" || !rule[field].trim()) {
      errors.push(`${field} is required and must be a non-empty string.`);
    }
  }
  if (!Object.hasOwn(BRAWLER_TRAIT_VALUES, rule.trait)) {
    errors.push("trait is not a supported brawler trait.");
  } else if (!BRAWLER_TRAIT_VALUES[rule.trait].includes(rule.trait_value)) {
    errors.push("trait_value is invalid for the selected brawler trait.");
  }
  if (typeof rule.geometry_level !== "number" || !GEOMETRY_LEVELS.includes(rule.geometry_level)) {
    errors.push("geometry_level must be an integer from 0 to 3.");
  }
  if (!GEOMETRY_FEATURES.includes(rule.geometry_feature)) {
    errors.push("geometry_feature is not a supported map feature.");
  }
  if (!EFFECTS.includes(rule.effect)) {
    errors.push(`effect must be one of: ${EFFECTS.join(", ")}.`);
  }
  if (rule.scope !== "expert_review") {
    errors.push('scope must be "expert_review"; this registry stores reviewed strategic interpretations, not game-mechanics facts.');
  }
  if (rule.confidence !== "verified" || rule.status !== "active") {
    errors.push("Only active, verified rules are eligible for analysis.");
  }
  if (typeof rule.source_url === "string" && !/^https:\/\//.test(rule.source_url)) {
    errors.push("source_url must use HTTPS.");
  }
  if (typeof rule.retrieved_at === "string" && Number.isNaN(Date.parse(rule.retrieved_at))) {
    errors.push("retrieved_at must be a valid date/time.");
  }
  return {valid:errors.length===0,errors};
}

function ruleKey(rule) {
  return [rule.trait,rule.trait_value,rule.geometry_feature,rule.geometry_level].join("|");
}

/**
 * Join reviewed trait/geometry interaction rules to the exact picks and map.
 * This is qualitative context only; it never creates a score or pick ranking.
 */
export function analyzeMapFit(draft, mapGeometry, brawlerContext, rules = []) {
  if (!draft || typeof draft !== "object" || !mapGeometry || typeof mapGeometry !== "object" ||
      !brawlerContext || typeof brawlerContext !== "object" || !Array.isArray(rules)) {
    return {status:"invalid_input",map_fit:[],conflicts:[],errors:["Draft, map geometry, brawler context, and a rules array are required."]};
  }
  if (mapGeometry.status !== "available" || !mapGeometry.map_context) {
    return {status:"insufficient_context",map_fit:[],conflicts:[],errors:["Verified map geometry is required before evaluating map fit."]};
  }
  if (mapGeometry.map_context.map !== draft.map || mapGeometry.map_context.mode !== draft.mode) {
    return {status:"insufficient_context",map_fit:[],conflicts:[],errors:["Map geometry must match the exact draft map and mode."]};
  }
  if (!["available","partial","conflict"].includes(brawlerContext.status) || !Array.isArray(brawlerContext.brawlers)) {
    return {status:"insufficient_context",map_fit:[],conflicts:[],errors:["Valid brawler-profile context is required before evaluating map fit."]};
  }

  const geometry = mapGeometry.map_context.geometry;
  const eligible = rules.filter(rule=>validateMapFitRule(rule).valid);
  const conflicts = [];
  const map_fit = [];
  for (const picked of brawlerContext.brawlers) {
    const matched = [];
    for (const [trait,traitRecord] of Object.entries(picked.traits ?? {})) {
      for (const rule of eligible) {
        if (rule.trait === trait && rule.trait_value === traitRecord.value &&
            geometry[rule.geometry_feature] === rule.geometry_level) {
          matched.push(rule);
        }
      }
    }
    const grouped = new Map();
    for (const rule of matched) {
      const key = ruleKey(rule);
      const values = grouped.get(key) ?? new Map();
      const entries = values.get(rule.effect) ?? [];
      entries.push(rule);
      values.set(rule.effect,entries);
      grouped.set(key,values);
    }
    const findings = [];
    for (const [key,values] of grouped) {
      if (values.size > 1) {
        conflicts.push({brawler:picked.brawler,condition:key,effects:[...values.keys()].sort()});
        continue;
      }
      const [effect,records] = [...values.entries()][0];
      findings.push({
        effect,
        trait:records[0].trait,
        trait_value:records[0].trait_value,
        geometry_feature:records[0].geometry_feature,
        geometry_level:records[0].geometry_level,
        rationale:records[0].rationale,
        sources:records.map(record=>({source_name:record.source_name,source_url:record.source_url,retrieved_at:record.retrieved_at}))
      });
    }
    map_fit.push({
      brawler:picked.brawler,
      status:conflicts.some(item=>item.brawler===picked.brawler)?"conflict":findings.length?"available":"no_reviewed_interaction_rule",
      findings
    });
  }
  const withFindings=map_fit.filter(item=>item.status==="available").length;
  return {
    status:conflicts.length?"conflict":withFindings===0?"no_reviewed_rules":withFindings===map_fit.length?"available":"partial",
    map:{map:mapGeometry.map_context.map,mode:mapGeometry.map_context.mode},
    map_fit,
    conflicts,
    errors:[],
    limitations:[
      "Effects are qualitative expert-review annotations, not measured win-rate or causal effects.",
      "Only exact trait-value and geometry-level matches are considered.",
      "Missing traits, missing rules, and conflicting rules are never guessed or scored.",
      "No overall draft score or pick recommendation is produced."
    ]
  };
}

export const MAP_FIT_EFFECTS = [...EFFECTS];
export const MAP_FIT_GEOMETRY_FEATURES = [...GEOMETRY_FEATURES];
