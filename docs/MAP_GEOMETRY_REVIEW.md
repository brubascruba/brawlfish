# Ranked map geometry review queue

`data/map_geometry_review_queue.json` contains provisional visual annotations
for all 24 maps in the core Ranked Season 52 pool (four each for Gem Grab,
Brawl Ball, Hot Zone, Heist, Bounty, and Knockout).

## Asset provenance

The map names and current-season membership are cross-referenced against the
Season 52 Ranked listing at BrawlZone. Each record links to the corresponding
Brawlify CDN map-layout image. The Brawlify CDN project states that its map
assets are extracted directly from the game. These are fan-maintained assets,
not a Supercell-endorsed data feed.

## Important status

Every candidate is marked `needs_human_review` and `confidence: provisional`.
The feature levels and short notes are visual first-pass annotations, not
official game data. They are intentionally stored outside
`data/map_geometry.json` and are not eligible for `analyzeMapGeometry`.

Before promotion to the production registry, a maintainer must compare each
layout with the current in-game map, verify the interpretation of destructible
and indestructible objects, review the ordinal levels, and record a dated
review decision. If the current layout cannot be confirmed, leave the map
unpopulated.

## Feature scale

- `open_sightlines`: 0 very obstructed, 1 mostly obstructed, 2 mixed, 3 mostly open
- `wall_density`: 0 none, 1 sparse, 2 moderate, 3 dense
- `bush_density`: 0 none, 1 sparse, 2 moderate, 3 dense
- `water_barriers`: 0 none, 1 isolated, 2 multiple/route-shaping, 3 dominant
- `choke_points`: 0 none, 1 few, 2 several, 3 pronounced/multiple
- `destructible_cover`: 0 none, 1 sparse, 2 moderate, 3 dense

These are descriptive ordinal tags. They are not measured performance effects,
win-rate modifiers, or brawler recommendations.

## Tests

`test/map-geometry-review-queue.test.js` checks the 24-map coverage, unique
asset references, provisional-only status, valid ordinal ranges, and separation
from the production registry.
