const REQUIRED_MODES = ["Gem Grab", "Brawl Ball", "Hot Zone", "Heist", "Bounty", "Knockout"];

export function validateRankedMapPool(dataset) {
  const errors = [];
  if (!dataset || typeof dataset !== "object" || Array.isArray(dataset)) {
    return { valid:false, errors:["Ranked map pool must be an object."] };
  }
  for (const field of ["snapshot_date", "season", "scope"]) {
    if (typeof dataset[field] !== "string" || !dataset[field].trim()) {
      errors.push(`${field} is required.`);
    }
  }
  if (dataset.scope !== "ranked_3v3") errors.push('scope must be "ranked_3v3".');
  if (!Number.isInteger(dataset.maps_per_mode) || dataset.maps_per_mode < 1) {
    errors.push("maps_per_mode must be a positive integer.");
  }
  if (!Array.isArray(dataset.modes)) {
    errors.push("modes must be an array.");
  } else {
    const seenModes = new Set();
    const seenPairs = new Set();
    for (const entry of dataset.modes) {
      if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
        errors.push("Every mode entry must be an object.");
        continue;
      }
      if (typeof entry.mode !== "string" || !entry.mode.trim()) {
        errors.push("Every mode entry needs a mode name.");
        continue;
      }
      if (seenModes.has(entry.mode)) errors.push(`Duplicate mode: ${entry.mode}.`);
      seenModes.add(entry.mode);
      if (!Array.isArray(entry.maps) || entry.maps.length !== dataset.maps_per_mode) {
        errors.push(`${entry.mode} must contain exactly ${dataset.maps_per_mode} maps.`);
        continue;
      }
      const local = new Set();
      for (const map of entry.maps) {
        if (typeof map !== "string" || !map.trim()) {
          errors.push(`${entry.mode} contains an invalid map name.`);
          continue;
        }
        if (local.has(map)) errors.push(`${entry.mode} contains duplicate map ${map}.`);
        local.add(map);
        const pair = `${entry.mode}::${map}`;
        if (seenPairs.has(pair)) errors.push(`Duplicate mode/map pair: ${pair}.`);
        seenPairs.add(pair);
      }
    }
    for (const mode of REQUIRED_MODES) {
      if (!seenModes.has(mode)) errors.push(`Required Ranked mode is missing: ${mode}.`);
    }
    for (const mode of seenModes) {
      if (!REQUIRED_MODES.includes(mode)) errors.push(`Unsupported mode in core Ranked pool: ${mode}.`);
    }
  }
  if (!Array.isArray(dataset.sources) || dataset.sources.length === 0) {
    errors.push("At least one source is required.");
  } else {
    for (const source of dataset.sources) {
      if (!source || typeof source.name !== "string" || !source.name.trim() ||
          typeof source.url !== "string" || !/^https:\/\//.test(source.url) ||
          typeof source.retrieved_at !== "string" || Number.isNaN(Date.parse(source.retrieved_at))) {
        errors.push("Every source needs a name, HTTPS URL, and valid retrieved_at date.");
      }
    }
  }
  return { valid:errors.length === 0, errors };
}

export function isRankedMap(mode, map, dataset) {
  if (typeof mode !== "string" || typeof map !== "string" ||
      !validateRankedMapPool(dataset).valid) return false;
  return dataset.modes.some(entry => entry.mode === mode && entry.maps.includes(map));
}

export function getRankedMapsForMode(mode, dataset) {
  if (typeof mode !== "string" || !validateRankedMapPool(dataset).valid) return [];
  const entry = dataset.modes.find(item => item.mode === mode);
  return entry ? [...entry.maps] : [];
}

export const CORE_RANKED_MODES = [...REQUIRED_MODES];
