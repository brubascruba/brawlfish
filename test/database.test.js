import test from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, mkdir, writeFile, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { loadBrawlFishDatabase } from "../src/draft/database.js";

test("loads and validates the checked-in BrawlFish database", async () => {
  const database = await loadBrawlFishDatabase();

  assert.equal(database.player.player_profile.brawlers.length, 21);
  assert.equal(database.mapPool.modes.length, 6);
  assert.equal(database.summary.ranked_maps, 24);
  assert.equal(database.summary.matchup_records, 0);
  assert.equal(database.summary.synergy_records, 0);
  assert.equal(database.policy.professional_events_separate, true);
  assert.equal(database.policy.review_queues_excluded, true);
});

test("rejects malformed JSON with the filename in the error", async () => {
  const dataDir = await mkdtemp(path.join(os.tmpdir(), "brawlfish-db-"));
  try {
    await writeFile(path.join(dataDir, "brawlfish.json"), "{not-json", "utf8");
    await assert.rejects(
      loadBrawlFishDatabase({ dataDir }),
      error => error instanceof SyntaxError && error.message.includes("brawlfish.json")
    );
  } finally {
    await rm(dataDir, { recursive: true, force: true });
  }
});

test("rejects duplicate brawler names in the player pool", async () => {
  const dataDir = await mkdtemp(path.join(os.tmpdir(), "brawlfish-db-"));
  try {
    const fixtures = {
      "brawlfish.json": {
        player_profile: { brawlers: ["Colt", "Colt"] },
        matches: []
      },
      "ranked_map_pool_2026-12-20.json": {
        modes: [{ mode: "Gem Grab", maps: ["Hard Rock Mine"] }]
      },
      "matchup_evidence.json": { records: [] },
      "synergy_evidence.json": { records: [] },
      "map_geometry.json": { profiles: [] },
      "brawler_profiles.json": { profiles: [] },
      "map_fit_rules.json": { rules: [] },
      "meta_snapshot_2026-12-20.json": {},
      "tournaments_2026.json": { events: [] }
    };
    for (const [filename, value] of Object.entries(fixtures)) {
      await writeFile(path.join(dataDir, filename), JSON.stringify(value), "utf8");
    }

    await assert.rejects(
      loadBrawlFishDatabase({ dataDir }),
      /player_profile\.brawlers must not contain duplicate names/
    );
  } finally {
    await rm(dataDir, { recursive: true, force: true });
  }
});

test("reports missing files instead of silently substituting empty data", async () => {
  const dataDir = await mkdtemp(path.join(os.tmpdir(), "brawlfish-db-"));
  try {
    await mkdir(dataDir, { recursive: true });
    await assert.rejects(loadBrawlFishDatabase({ dataDir }), /Unable to read database file/);
  } finally {
    await rm(dataDir, { recursive: true, force: true });
  }
});
