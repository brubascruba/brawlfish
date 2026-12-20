# BrawlFish

BrawlFish is a draft-analysis project for Brawl Stars Ranked. Its goal is to evaluate bans and picks using map geometry, game mode, pick order, team synergy, counter-picks, current meta context, and the player's available brawler pool.

## Project status

**Stage:** draft validation engine v0.1

- [x] Initial player profile and match database
- [x] Draft evaluation scale and match record contract
- [ ] Source adapters
- [x] Draft structure validation engine (v0.1; numeric matchup scoring pending)
- [ ] Match import and analytics
- [ ] Analytics and reporting

The project is intentionally being built in small, verifiable steps. No match outcomes, pick statistics, or meta claims are fabricated.

## Draft engine v0.1

The initial engine validates the six-pick 1-2-2-1 sequence, bans, duplicate brawlers, and player-pool eligibility. It intentionally returns `score: null` until verified matchup evidence is available. See [docs/DRAFT_ENGINE.md](docs/DRAFT_ENGINE.md). Run tests with `npm test` (Node.js 20+).

## Matchup evidence

The provenance-first registry lives in `data/matchup_evidence.json`. It is intentionally empty until map/mode matchup observations have been reviewed and source metadata has been recorded. Only active, verified Ranked evidence is eligible for lookup; professional esports data is kept separate. See [docs/MATCHUP_EVIDENCE.md](docs/MATCHUP_EVIDENCE.md).

## Repository layout

```text
data/
  brawlfish.json       # Player profile, draft methodology, match store, statistics placeholders
src/draft/index.js   # Draft validation and conservative evaluation contract
src/draft/evidence.js # Evidence validation and exact matchup lookup
test/draft.test.js   # Draft validation tests
test/evidence.test.js # Evidence registry tests
docs/
  DATA_SOURCES.md     # Source reliability, access constraints, and integration plan
  DRAFT_ENGINE.md     # Draft engine contract and limitations
  MATCHUP_EVIDENCE.md # Evidence schema and provenance policy
data/
  matchup_evidence.json # Curated matchup evidence registry (starts empty)
package.json         # Node test command
README.md
```

## Data principles

1. Preserve player-provided brawler names exactly until ambiguous names are verified.
2. Keep Ranked data separate from professional tournament data.
3. Label facts from external sources separately from expert draft evaluations.
4. Store source, retrieval time, and relevant version/context for imported data.
5. Never infer missing bans, picks, maps, or match results.

## Draft evaluation

The draft score ranges from **-10 to +10**:
- Positive: advantage for the user's team.
- Negative: advantage for the opposing team.

Practical recommendations must use the player's pool in `data/brawlfish.json`. Out-of-pool meta picks may be discussed only as clearly labeled theoretical references.

## Data sources

See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for the source plan and limitations.

## Security

API keys and personal access tokens must never be committed. Use environment variables or the hosting platform's secret manager when an integration is implemented. Do not put real credentials in `.env.example`.

## Current limitations

- BrawlFish does not yet connect to any game-data provider.
- BrawlZone API availability has not been verified.
- Liquipedia access depends on its current API approval, plan, and terms.
- The current match database is empty; all statistics are placeholders.
