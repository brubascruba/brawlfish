# BrawlFish

BrawlFish is a draft-analysis project for Brawl Stars Ranked. Its goal is to evaluate bans and picks using map geometry, game mode, pick order, team synergy, counter-picks, current meta context, and the player's available brawler pool.

## Project status

**Stage:** modular evidence-gated draft engine prototype

- [x] Initial player profile and match database schema
- [x] Draft evaluation scale and match record contract
- [ ] Source adapters and production data ingestion
- [x] Draft structure validation
- [x] Matchup evidence validation and conservative scoring gate
- [x] Next-pick recommendation logic with evidence coverage gates
- [x] Team-synergy evidence component (kept separate from matchup scoring)
- [x] Map-geometry profile validation and descriptive context
- [x] Trait-level brawler profiles with provenance and conflict handling
- [x] Qualitative brawler/map-geometry interaction rules with conflict handling
- [ ] Calibrated combined model, match import, and analytics reporting

The project is intentionally being built in small, verifiable steps. No match outcomes, pick statistics, or meta claims are fabricated.

## Python engine integration

The Astra 6.3 / BrawlFish 1.0.1 search core is ported as a reusable Python module in `engine/python/core.py`, retaining Alpha-Beta, policy-weighted population search, iterative deepening, MultiPV, single-ban analysis, and perft. The project adapter normalizes player/map context but does not invent the model coefficients required for real recommendations. A Python CLI is available via `python -m engine.python.cli` with `context`, `init`, `audit`, `evidence-audit`, `import-matches`, `validate`, `analyze`, `ban`, `eval`, `perft`, `policy`, and `calibrate` commands. The `import-matches` command validates user-entered six-pick Ranked records and appends them atomically to a separate history file; it does not infer missing data or compute global statistics. Use `--project-context` to import the 21-brawler player pool, 24 Ranked Season 52 maps, six modes, and dated meta snapshot into an explicit Astra-format model database without turning meta statistics into coefficients. The read-only `audit` command reports coefficient-table coverage and malformed keys without filling missing values or certifying production readiness. The `evidence-audit` bridge validates and groups active verified Ranked matchup/synergy records by exact map/mode/pair, preserves provenance, and flags conflicts; it deliberately writes zero Astra coefficients because the two scoring scales are not calibrated. An end-to-end search wiring test uses synthetic coefficients; a production Astra coefficient database is still missing. Probability calibration is isolated and requires source-backed labelled Ranked matches; the production dataset is currently empty and the search core still emits no calibrated win probability. It creates no synthetic model database. Run `python -m unittest discover -s tests -v` for Python tests. See [docs/PYTHON_ENGINE_INTEGRATION.md](docs/PYTHON_ENGINE_INTEGRATION.md).

## Draft engine

The engine validates the six-pick 1-2-2-1 sequence, bans, duplicate brawlers, and player-pool eligibility. Matchup scoring is gated on complete, unambiguous, verified Ranked evidence. Next-pick recommendations use the same conservative evidence policy. See [docs/DRAFT_ENGINE.md](docs/DRAFT_ENGINE.md) and [docs/RECOMMENDATIONS.md](docs/RECOMMENDATIONS.md). Run tests with `npm test` (Node.js 20+).

## Core Ranked map pool

The dated core 3v3 Ranked map pool is recorded in `data/ranked_map_pool_2026-12-20.json` (Season 52): Gem Grab, Brawl Ball, Hot Zone, Heist, Bounty, and Knockout, with four maps per mode. The exact-match validator and lookup helpers are in `src/draft/ranked-map-pool.js`. This is a seasonal map-membership snapshot only; it does not infer geometry, map-specific picks, or matchup scores. See [docs/RANKED_MAP_POOL.md](docs/RANKED_MAP_POOL.md).

## Ranked map geometry review

The current 24-map Season 52 pool has a separate visual review queue in `data/map_geometry_review_queue.json`. Its map-layout asset references and first-pass geometry notes are explicitly provisional and are not consumed by the draft engine. Production geometry remains in `data/map_geometry.json` and must stay empty for any map that has not passed human review against the current in-game layout. See [docs/MAP_GEOMETRY_REVIEW.md](docs/MAP_GEOMETRY_REVIEW.md).

## Brawler profile review

The provisional identity and game-class review queue is in `data/brawler_profile_review_queue.json`. It records source-backed candidate classes separately from the production trait registry; all candidates remain non-engine-eligible pending human review. The ambiguous `thunderfrogs` entry is deliberately unresolved. See [docs/BRAWLER_PROFILE_REVIEW.md](docs/BRAWLER_PROFILE_REVIEW.md).

## Team synergy and map geometry

Team synergy is evaluated in a separate evidence registry and is not automatically added to matchup scores. Map geometry is currently a descriptive, source-backed context component; it does not rank brawlers or produce a draft score. The map profile registry in `data/map_geometry.json` and brawler trait registry in `data/brawler_profiles.json` start empty until verified records are reviewed. Brawler traits are descriptive only and never change numeric scores. Map-fit rules join verified traits to exact map features as qualitative expert-review context only; the rule registry in `data/map_fit_rules.json` starts empty and does not change numeric scores. See [docs/SYNERGY.md](docs/SYNERGY.md), [docs/MAP_GEOMETRY.md](docs/MAP_GEOMETRY.md), and [docs/BRAWLER_PROFILES.md](docs/BRAWLER_PROFILES.md), and [docs/MAP_FIT.md](docs/MAP_FIT.md).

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
