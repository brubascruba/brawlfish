# Draft Analysis

BrawlFish combines structural validation with the verified Ranked matchup evidence registry.

## API

`analyzeDraft(draft, playerPool, evidenceRecords, mapProfiles, brawlerProfiles, mapFitRules)` is exported from `src/draft/analyze.js`. The fourth and fifth arguments are optional and default to empty profile lists.

The result includes:
- `context`: a separate, non-scoring interpretation of pick timing, opening/closing pick ownership, and bans that remove brawlers from the configured player pool.
- `map_geometry`: descriptive geometry for the exact map and mode when an active, verified game-reference profile is supplied; otherwise `insufficient_map_data`. This component never changes matchup score.
- `status`: `invalid_draft`, `insufficient_matchup_data`, or `scored`
- `score`: numeric value from -10 to +10, or `null`
- `coverage`: covered opposing pick pairs versus all possible opposing pick pairs
- `evidence`: the exact verified Ranked records used
- `conflicts`: pairs with contradictory verified advantage values
- `rationale`: explanation of the scoring decision

## Scoring gate

A score is produced only when all user-team picks have a verified Ranked evidence record against every opponent-team pick for the exact map and mode. Each pair must have one unambiguous advantage value. Missing evidence or conflicting values means `score: null`.

The score is the mean of the nine pairwise advantage values (for a standard 3v3 draft), scaled by 5 from the evidence scale of -2..+2 to the presentation scale of -10..+10.

This is a deliberately conservative first scoring model. It does not yet model pick order, bans, synergy, map geometry, first/last pick leverage, or current meta trends. Those require separately sourced evidence and explicit model components before being included.

## Data integrity

Test fixtures use `example.com` and synthetic values solely to test behavior. They are not real Brawl Stars matchup claims and must never be copied into the production evidence registry.

## Map geometry integration

Map geometry is supplied through the separate `data/map_geometry.json` registry
and evaluated by `analyzeMapGeometry`. It is exposed as context only; it is
not folded into the matchup score. Missing or conflicting geometry never
changes the score or gets silently inferred from the map name.


## Brawler profile context

The optional fifth argument to `analyzeDraft` is a brawler-profile array.
The result includes `brawler_profiles`, which attaches only active, verified,
trait-level records to the six selected picks. Missing profiles remain missing;
contradictory verified values are reported. This context is descriptive and
does not alter matchup scoring, synergy, or map geometry.

## Qualitative map-fit integration

The optional sixth argument supplies reviewed map-fit rules. The result includes
`map_fit`, which joins exact verified brawler trait values to exact map-geometry
feature levels. It reports per-brawler qualitative findings only. Missing
geometry or brawler context, missing rules, and contradictory rules are
explicitly surfaced. Map-fit findings never alter matchup scores or create a
pick ranking. See `docs/MAP_FIT.md`.
