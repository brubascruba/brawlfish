# Core Ranked map pool

The current 3v3 Ranked map pool is stored as a dated snapshot in
`data/ranked_map_pool_2026-12-20.json`. The snapshot records Ranked Season 52
as checked on 2026-12-20.

## Covered modes

- Gem Grab
- Brawl Ball
- Hot Zone
- Heist
- Bounty
- Knockout

The snapshot contains four maps per mode (24 total). It was cross-checked
against the current-season listings from BrawlZone and TrophyCoach. Supercell's
November 2026 release notes are included as official context for the community
map additions, but those additions are not assumed to be active in Ranked
merely because they were added to the game.

## Code

`src/draft/ranked-map-pool.js` exports:

- `validateRankedMapPool(dataset)`
- `isRankedMap(mode, map, dataset)`
- `getRankedMapsForMode(mode, dataset)`
- `CORE_RANKED_MODES`

The validator checks the six core modes, four maps per mode, duplicates, and
source provenance. The lookup is exact-match only.

## Boundaries

This dataset records map-pool membership only. It does not contain geometry,
brawler traits, map-specific win rates, matchup evidence, or recommendations.
Those require separate source-backed records. Ranked snapshots must be refreshed
when the season rotates; Trophy rotation and temporary event modes are out of
scope.
