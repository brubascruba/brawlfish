const GEOMETRY_KEYS = [
  "open_sightlines",
  "wall_density",
  "bush_density",
  "water_barriers",
  "choke_points",
  "destructible_cover"
];

const LANES = ["open","mixed","closed","unknown"];

export function validateMapGeometryProfile(record) {
  const errors = [];
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    return { valid:false, errors:["Map geometry profile must be an object."] };
  }
  for (const field of ["map","mode","source_name","source_url","retrieved_at"]) {
    if (typeof record[field] !== "string" || !record[field].trim()) {
      errors.push(`${field} is required and must be a non-empty string.`);
    }
  }
  if (record.scope !== "game_reference") {
    errors.push('scope must be "game_reference"; Ranked performance data belongs in a separate registry.');
  }
  if (record.confidence !== "verified") errors.push('confidence must be "verified" to be used.');
  if (record.status !== "active") errors.push('status must be "active" to be used.');
  if (typeof record.source_url === "string" && !/^https:\/\//.test(record.source_url)) {
    errors.push("source_url must use HTTPS.");
  }
  if (typeof record.retrieved_at === "string" && Number.isNaN(Date.parse(record.retrieved_at))) {
    errors.push("retrieved_at must be a valid date/time.");
  }
  if (!record.geometry || typeof record.geometry !== "object" || Array.isArray(record.geometry)) {
    errors.push("geometry must be an object containing the required map features.");
  } else {
    for (const key of GEOMETRY_KEYS) {
      const value = record.geometry[key];
      if (!Number.isInteger(value) || value < 0 || value > 3) {
        errors.push(`geometry.${key} must be an integer from 0 to 3.`);
      }
    }
    if (!LANES.includes(record.geometry.lane_structure)) {
      errors.push(`geometry.lane_structure must be one of: ${LANES.join(", ")}.`);
    }
  }
  return { valid:errors.length===0, errors };
}

function stableGeometry(geometry) {
  return JSON.stringify(GEOMETRY_KEYS.reduce((out,key)=>({...out,[key]:geometry[key]}),{
    lane_structure:geometry.lane_structure
  }));
}

/**
 * Return verified descriptive geometry for an exact map/mode.
 * This module intentionally does not rank brawlers or produce a draft score.
 */
export function analyzeMapGeometry(draft, profiles = []) {
  if (!draft || typeof draft !== "object" ||
      typeof draft.map !== "string" || !draft.map.trim() ||
      typeof draft.mode !== "string" || !draft.mode.trim() ||
      !Array.isArray(profiles)) {
    return { status:"invalid_input", map_context:null, sources:[], conflicts:[], errors:["A map, mode, and profile array are required."] };
  }

  const matching = profiles.filter(record =>
    record && record.map === draft.map && record.mode === draft.mode
  );
  const verified = matching.filter(record => validateMapGeometryProfile(record).valid);
  const variants = new Map();
  for (const record of verified) {
    const key = stableGeometry(record.geometry);
    const entries = variants.get(key) ?? [];
    entries.push(record);
    variants.set(key,entries);
  }

  if (variants.size > 1) {
    return {
      status:"conflict",
      map_context:null,
      sources:[],
      conflicts:[...variants.values()].map(records=>({
        geometry:records[0].geometry,
        source_names:records.map(record=>record.source_name)
      })),
      errors:["Verified sources disagree about this map/mode geometry; resolve the conflict before using it."]
    };
  }
  if (variants.size === 0) {
    return {
      status:"insufficient_map_data",
      map_context:null,
      sources:[],
      conflicts:[],
      errors:["No active, verified game-reference geometry profile exists for this exact map and mode."]
    };
  }

  const records=[...variants.values()][0];
  const geometry=records[0].geometry;
  const observations=[];
  if (geometry.open_sightlines >= 2) observations.push("The profile describes relatively open sightlines.");
  if (geometry.wall_density >= 2) observations.push("The profile describes substantial wall cover.");
  if (geometry.bush_density >= 2) observations.push("The profile describes substantial bush coverage.");
  if (geometry.water_barriers >= 2) observations.push("The profile describes significant water barriers.");
  if (geometry.choke_points >= 2) observations.push("The profile describes several or pronounced choke points.");
  if (geometry.destructible_cover >= 2) observations.push("The profile describes meaningful destructible cover.");
  if (observations.length===0) observations.push("No geometry feature is marked as high (2 or 3) in this profile.");

  return {
    status:"available",
    map_context:{map:draft.map,mode:draft.mode,geometry,observations},
    sources:records.map(record=>({
      source_name:record.source_name,
      source_url:record.source_url,
      retrieved_at:record.retrieved_at
    })),
    conflicts:[],
    errors:[],
    limitations:[
      "Feature levels are descriptive tags, not measured win-rate effects.",
      "This module does not recommend brawlers or calculate draft advantage.",
      "Only exact map/mode profiles with active verified game-reference provenance are used."
    ]
  };
}

export const MAP_GEOMETRY_FEATURES = [...GEOMETRY_KEYS, "lane_structure"];
