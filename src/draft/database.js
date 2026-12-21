import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const DEFAULT_DATA_DIR = fileURLToPath(new URL("../../data/", import.meta.url));

const FILES = Object.freeze({
  player: "brawlfish.json",
  mapPool: "ranked_map_pool_2026-12-20.json",
  matchups: "matchup_evidence.json",
  synergies: "synergy_evidence.json",
  mapGeometry: "map_geometry.json",
  brawlerProfiles: "brawler_profiles.json",
  mapFit: "map_fit_rules.json",
  metaSnapshot: "meta_snapshot_2026-12-20.json",
  tournaments: "tournaments_2026.json"
});

function assertObject(value, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new TypeError(`${label} must contain a JSON object.`);
  }
}

function assertStringArray(value, label) {
  if (!Array.isArray(value) || value.some(item => typeof item !== "string" || !item.trim())) {
    throw new TypeError(`${label} must be an array of non-empty strings.`);
  }
}

function assertRecordArray(value, label) {
  if (!Array.isArray(value) || value.some(item => !item || typeof item !== "object" || Array.isArray(item))) {
    throw new TypeError(`${label} must be an array of objects.`);
  }
}

async function readJson(dataDir, filename) {
  const fullPath = path.resolve(dataDir, filename);
  let raw;
  try {
    raw = await readFile(fullPath, "utf8");
  } catch (error) {
    throw new Error(`Unable to read database file "${filename}": ${error.message}`, { cause: error });
  }
  try {
    return JSON.parse(raw);
  } catch (error) {
    throw new SyntaxError(`Database file "${filename}" contains invalid JSON: ${error.message}`, { cause: error });
  }
}

function validateDatabase(data) {
  assertObject(data.player, FILES.player);
  assertObject(data.player.player_profile, "player_profile");
  assertStringArray(data.player.player_profile.brawlers, "player_profile.brawlers");
  if (new Set(data.player.player_profile.brawlers).size !== data.player.player_profile.brawlers.length) {
    throw new TypeError("player_profile.brawlers must not contain duplicate names.");
  }
  if (!Array.isArray(data.player.matches)) throw new TypeError("matches must be an array.");

  assertObject(data.mapPool, FILES.mapPool);
  if (!Array.isArray(data.mapPool.modes) || data.mapPool.modes.length === 0) {
    throw new TypeError("Ranked map pool must contain at least one mode.");
  }
  const seenModes = new Set();
  for (const entry of data.mapPool.modes) {
    assertObject(entry, "Ranked map pool mode");
    if (typeof entry.mode !== "string" || !entry.mode.trim() || seenModes.has(entry.mode)) {
      throw new TypeError("Ranked map pool modes must have unique, non-empty names.");
    }
    assertStringArray(entry.maps, `maps for mode "${entry.mode}"`);
    if (new Set(entry.maps).size !== entry.maps.length) {
      throw new TypeError(`Maps for mode "${entry.mode}" must be unique.`);
    }
    seenModes.add(entry.mode);
  }

  for (const key of ["matchups", "synergies"]) {
    assertObject(data[key], FILES[key]);
    assertRecordArray(data[key].records, `${key}.records`);
  }
  for (const key of ["mapGeometry", "brawlerProfiles", "mapFit"]) {
    assertObject(data[key], FILES[key]);
    const arrayKey = key === "mapGeometry" ? "profiles" : key === "brawlerProfiles" ? "profiles" : "rules";
    assertRecordArray(data[key][arrayKey], `${key}.${arrayKey}`);
  }
  assertObject(data.metaSnapshot, FILES.metaSnapshot);
  assertObject(data.tournaments, FILES.tournaments);
  if (!Array.isArray(data.tournaments.events)) throw new TypeError("tournaments.events must be an array.");
}

function countMapPoolMaps(mapPool) {
  return mapPool.modes.reduce((total, entry) => total + entry.maps.length, 0);
}

/**
 * Load and structurally validate the versioned BrawlFish data files.
 * This loader does not activate provisional review-queue records or turn
 * meta/tournament context into Ranked matchup evidence.
 */
export async function loadBrawlFishDatabase({ dataDir = DEFAULT_DATA_DIR } = {}) {
  const entries = await Promise.all(
    Object.entries(FILES).map(async ([key, filename]) => [key, await readJson(dataDir, filename)])
  );
  const data = Object.fromEntries(entries);
  validateDatabase(data);

  return {
    ...data,
    summary: {
      player_brawlers: data.player.player_profile.brawlers.length,
      ranked_modes: data.mapPool.modes.length,
      ranked_maps: countMapPoolMaps(data.mapPool),
      matchup_records: data.matchups.records.length,
      synergy_records: data.synergies.records.length,
      map_geometry_profiles: data.mapGeometry.profiles.length,
      brawler_profiles: data.brawlerProfiles.profiles.length,
      map_fit_rules: data.mapFit.rules.length,
      professional_events: data.tournaments.events.length
    },
    policy: {
      ranked_matchups_only: true,
      professional_events_separate: true,
      review_queues_excluded: true,
      empty_evidence_stays_empty: true
    }
  };
}

export { FILES as BRAWLFISH_DATABASE_FILES };
