const TRAIT_VALUES = {
  range_class: ["very_short","short","medium","long","very_long","variable","unknown"],
  mobility: ["low","medium","high","very_high","unknown"],
  wall_interaction: ["limited","breaks_walls","destroys_cover","wall_dependent","neutral","unknown"],
  bush_interaction: ["weak","situational","strong","reveals_bushes","unknown"],
  area_control: ["low","medium","high","very_high","unknown"],
  objective_pressure: ["low","medium","high","very_high","unknown"],
  survivability: ["low","medium","high","very_high","unknown"],
  role_tags: ["lane","controller","assassin","support","tank","damage","thrower","sniper","hybrid","unknown"]
};
const SCOPES = ["game_reference","expert_review"];

export function validateBrawlerProfile(record) {
  const errors = [];
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    return { valid:false, errors:["Brawler profile must be an object."] };
  }
  for (const field of ["brawler","profile_id"]) {
    if (typeof record[field] !== "string" || !record[field].trim()) {
      errors.push(`${field} is required and must be a non-empty string.`);
    }
  }
  if (!Array.isArray(record.traits) || record.traits.length === 0) {
    errors.push("traits must be a non-empty array of sourced trait records.");
  } else {
    for (const [index, trait] of record.traits.entries()) {
      if (!trait || typeof trait !== "object" || Array.isArray(trait)) {
        errors.push(`traits[${index}] must be an object.`);
        continue;
      }
      if (!Object.hasOwn(TRAIT_VALUES, trait.trait)) {
        errors.push(`traits[${index}].trait is not a supported trait.`);
      } else if (!TRAIT_VALUES[trait.trait].includes(trait.value)) {
        errors.push(`traits[${index}].value is invalid for ${trait.trait}.`);
      }
      for (const field of ["source_name","source_url","retrieved_at"]) {
        if (typeof trait[field] !== "string" || !trait[field].trim()) {
          errors.push(`traits[${index}].${field} is required.`);
        }
      }
      if (!SCOPES.includes(trait.scope)) {
        errors.push(`traits[${index}].scope must be game_reference or expert_review.`);
      }
      if (trait.confidence !== "verified") {
        errors.push(`traits[${index}].confidence must be verified before use.`);
      }
      if (trait.status !== "active") {
        errors.push(`traits[${index}].status must be active before use.`);
      }
      if (typeof trait.source_url === "string" && !/^https:\/\//.test(trait.source_url)) {
        errors.push(`traits[${index}].source_url must use HTTPS.`);
      }
      if (typeof trait.retrieved_at === "string" && Number.isNaN(Date.parse(trait.retrieved_at))) {
        errors.push(`traits[${index}].retrieved_at must be a valid date/time.`);
      }
    }
    const keys = record.traits.map(item => item?.trait).filter(Boolean);
    if (new Set(keys).size !== keys.length) errors.push("A profile cannot contain duplicate entries for the same trait.");
  }
  return { valid:errors.length===0, errors };
}

/**
 * Attach reviewed descriptive traits to the six selected picks.
 * Missing or conflicting traits stay explicit; this module never scores picks.
 */
export function analyzeBrawlerProfiles(draft, profiles = []) {
  if (!draft || typeof draft !== "object" || !Array.isArray(draft.picks) || !Array.isArray(profiles)) {
    return { status:"invalid_input", brawlers:[], conflicts:[], errors:["A draft with picks and a profile array are required."] };
  }
  const picks = draft.picks.filter(pick => pick && typeof pick.brawler === "string" && pick.brawler.trim());
  if (picks.length !== 6) {
    return { status:"invalid_draft_context", brawlers:[], conflicts:[], errors:["Exactly six named picks are required for brawler-profile context."] };
  }
  const brawlers = [];
  const conflicts = [];
  for (const pick of picks) {
    const candidates = profiles.filter(profile => profile?.brawler === pick.brawler)
      .filter(profile => validateBrawlerProfile(profile).valid);
    const traitMap = new Map();
    for (const profile of candidates) for (const trait of profile.traits) {
      const values = traitMap.get(trait.trait) ?? new Map();
      const sources = values.get(trait.value) ?? [];
      sources.push({source_name:trait.source_name,source_url:trait.source_url,scope:trait.scope,retrieved_at:trait.retrieved_at});
      values.set(trait.value,sources);
      traitMap.set(trait.trait,values);
    }
    const traits = {};
    for (const [name, values] of traitMap) {
      if (values.size > 1) {
        conflicts.push({brawler:pick.brawler,trait:name,values:[...values.keys()].sort()});
      } else {
        const [value,sources] = [...values.entries()][0];
        traits[name] = {value,sources};
      }
    }
    brawlers.push({
      step:pick.step ?? null,
      team:pick.team ?? null,
      brawler:pick.brawler,
      status:candidates.length===0?"missing_profile":conflicts.some(item=>item.brawler===pick.brawler)?"conflict":"available",
      traits
    });
  }
  const available = brawlers.filter(item=>item.status==="available").length;
  return {
    status:conflicts.length?"conflict":available===0?"insufficient_brawler_data":available===brawlers.length?"available":"partial",
    brawlers,
    conflicts,
    errors:[],
    limitations:[
      "Traits are descriptive annotations, not win-rate effects or pick recommendations.",
      "Only active, verified trait records with HTTPS provenance are used.",
      "Game-reference facts and expert-review labels retain separate scope metadata.",
      "No trait is inferred for a brawler with missing profile data."
    ]
  };
}

export const BRAWLER_TRAIT_VALUES = Object.fromEntries(
  Object.entries(TRAIT_VALUES).map(([key,values])=>[key,[...values]])
);
