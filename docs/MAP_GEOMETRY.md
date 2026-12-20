# Map geometry profiles

The descriptive map-geometry component lives in `src/draft/map-geometry.js`.

## Profile contract

A profile is specific to an exact map and mode. It requires a source name,
HTTPS source URL, retrieval timestamp, `scope: "game_reference"`,
`confidence: "verified"`, and `status: "active"`.

Feature levels use an ordinal 0..3 scale. The required features are
`open_sightlines`, `wall_density`, `bush_density`, `water_barriers`,
`choke_points`, and `destructible_cover`. `lane_structure` is one of
`open`, `mixed`, `closed`, or `unknown`.

These values are descriptive annotations, not measured performance effects.
They must be populated from verified map references and reviewed before
production use. The repository's profile registry starts empty.

## Evaluation

`analyzeMapGeometry(draft, profiles)` uses only active, verified
game-reference profiles matching the exact map and mode. It returns
`insufficient_map_data` when none exist and `conflict` when verified
profiles disagree. It never ranks brawlers and never emits a draft score.

Map geometry must remain separate from Ranked win-rate evidence, professional
tournament observations, matchup evidence, and team-synergy evidence.
Synthetic test fixtures are not real map data.
