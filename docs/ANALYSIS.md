# Draft Analysis

BrawlFish combines structural validation with the verified Ranked matchup evidence registry.

## API

`analyzeDraft(draft, playerPool, evidenceRecords)` is exported from `src/draft/analyze.js`.

The result includes:
- `context`: a separate, non-scoring interpretation of pick timing, opening/closing pick ownership, and bans that remove brawlers from the configured player pool.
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
