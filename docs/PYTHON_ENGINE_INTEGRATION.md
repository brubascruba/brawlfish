# Python engine integration

## Current stage

The original Astra 6.3 / BrawlFish 1.0.1 search architecture has been ported
into `engine/python/core.py` as a reusable Python module. It retains the
Alpha-Beta search with a transposition table, Expectimax-style population
search, iterative deepening, MultiPV root ranking, single-ban analysis,
personal-pool move filtering, and perft.

The project adapter remains separate in `engine/python/adapter.py`. It
normalizes the player pool and Ranked map context but does not fabricate the
numeric database required by the search model.

## Search core API

- `Database(data)`: validates an explicit Astra-format model database.
- `Position(db, data)`: validates map/mode, rank/region/patch, bans, picks,
  user seat, and the 1-2-2-1 pick-order context.
- `BrawlFish(db, position, config)`: constructs the search instance.
- `engine.analyze()`: runs iterative-deepening pick analysis.
- `engine.analyze_bans()`: evaluates single-ban candidates.
- `engine.optimal(picks, depth)`: Alpha-Beta search.
- `engine.population(picks, depth)`: policy-weighted opponent search.
- `engine.perft(picks, depth)`: counts legal continuation nodes.

The command-line interface is available as `engine/python/cli.py` and uses
Python's module runner from the repository root. Use Python 3.10+ and the
standard library only.

```bash
# Show normalized project profile, Ranked map pool, and missing model inputs
python -m engine.python.cli context --json

# Create starter config and position files (does not create fake coefficients)
python -m engine.python.cli init

# Validate an Astra-format model database with the BrawlFish profile/map/meta context attached
python -m engine.python.cli validate --database database.json --project-context

# Run analysis using the Astra coefficients plus the project-owned profile and Ranked map pool
python -m engine.python.cli analyze --database database.json --position position.json --project-context --depth 4 --time 2500 --multipv 5 --json

# Other commands: ban, eval, perft, policy
python -m engine.python.cli ban --json
python -m engine.python.cli perft --depth 3

# Fit a Platt calibration model from source-backed Ranked match examples
python -m engine.python.cli calibrate --calibration-data data/calibration_dataset.json --output calibration_model.json --json
```

The CLI never creates a placeholder database with invented strengths or
matchups. `init` creates only configuration and position templates. Search
commands require a valid explicit model database. Add `--all` to disable
personal-pool filtering for search; the default is to respect the configured
player pool.

## User-entered match history import

The \`import-matches\` command validates and appends user-supplied Ranked match
records to a separate JSON history file. It checks exact map/mode membership in
the dated Ranked pool, the 1-2-2-1 pick sequence, unique picks and bans,
banned/picked overlap, user-pool eligibility, evaluation bounds, result labels,
and duplicate match IDs. A malformed batch is rejected as a whole; existing
history is not partially changed.

Prepare an input file as either a raw array or an object with a \`matches\`
array, then run:

\`\`\`bash
python -m engine.python.cli import-matches --match-input data/incoming_matches.json --match-history data/match_history.json --json
\`\`\`

The default history path is \`data/match_history.json\`; this dataset is separate
from the evidence registries and from global meta statistics. Importing records
does not assign evaluation labels, infer missing bans/picks, or update win-rate
aggregates. Opponent picks outside the player's personal pool are permitted;
only the user's own picks are checked against that pool.

## Probability calibration

`engine/python/calibration.py` fits a two-parameter Platt-style logistic
calibrator from explicitly labelled, source-backed Ranked matches. Each
example must include a unique match ID, model score in [-10, 10], binary
outcome, patch, region, rank, mode, map, active/verified evidence status,
HTTPS source URL, and timezone-aware retrieval timestamp.

The output includes in-sample Brier score and log loss, but is marked
`production_eligible: false`. There are currently no source-backed labelled
match examples in `data/calibration_dataset.json`, so the CLI correctly
refuses to fit a production model. A future calibrator must be evaluated on
an independent holdout set before any probability is exposed to users. The
search core continues to return `model_probability: null`; calibration is
not silently applied to draft scores.

## Safety and correctness hardening

Compared with the pasted 1.0.1 source:

- Duplicate bans are rejected before converting them to a set.
- Duplicate personal-pool entries are rejected instead of silently collapsing.
- Non-finite coefficients and malformed model tables are rejected.
- The model probability field is explicitly `null`: the score-to-probability
  linear transform in the original code was not calibrated.
- The search core does not invent fallback model coefficients.
- The first-pick side and user seat are checked against the configured order.
- Personal-pool filtering applies only on the user's actual pick slot.

The search model still depends on the quality and calibration of coefficients
provided in the Astra-format database. A syntactically valid coefficient is
not automatically evidence-backed or suitable for Ranked play.

## Astra database integration

Use `--project-context` with `validate`, `analyze`, `ban`, `eval`,
`perft`, or `policy` to attach the project-owned profile, Ranked map pool,
and meta snapshot to an explicit Astra-format model database.

- Copies the normalized 21-brawler player pool into Astra's `player_pool`.
- Copies the project rank and normalized `EU` region.
- Merges all 24 Ranked Season 52 maps and six modes into Astra's map/mode
  catalogue without overwriting existing map modifiers.
- Attaches dated meta statistics as descriptive `project_context` metadata.
- Never converts win rate, pick rate, tier, or tournament results into model
  coefficients. The attached meta context is explicitly marked
  `scoring_eligible: false`.
- Fails if the Astra model roster does not contain every player-pool brawler.

The CLI still requires an explicit Astra coefficient database. The repository
does not yet contain a production-ready one: the BrawlFish source registries
do not provide complete, verified strength, matchup, synergy, mechanic, or
policy coefficients. The end-to-end CLI test uses a clearly synthetic
zero-coefficient database only to verify wiring and search execution; it is
not a playable recommendation model.

## Project adapter

- Reads `data/brawlfish.json`, the dated Ranked map-pool snapshot, and the dated meta snapshot.
- Normalizes case and the confirmed aliases `tik -> Tick`, `bow -> Bo`,
  and `jene -> Gene`.
- Maps project region `Europe` to Astra's `EU` label.
- Preserves `Thunderfrogs` as the user-confirmed spelling without assigning
  an unverified game-data ID.
- Rejects duplicate pool entries after alias normalization.
- Validates that each map-pool mode has exactly four unique maps.

## Tests

Run:

```bash
python -m unittest discover -s tests -v
npm test
```

The Python suite also smoke-tests CLI initialization, database validation,
project-context import, and an end-to-end search with synthetic test
coefficients. The CLI initialization test asserts that no production database
file is fabricated.

Python regression tests cover adapter normalization, duplicate handling,
position validation, personal-pool filtering, policy normalization, perft,
terminal output, bounded search, and calibration fitting/validation. All
calibration fixtures are synthetic; they test the mathematics and safeguards,
not real Brawl Stars coefficients or recommendations.

## Remaining work

1. Populate the Astra coefficient database only from reviewed, provenance-
   bearing model evidence; the context bridge and end-to-end test are now in
   place, but production coefficients remain absent.
2. Collect source-backed labelled Ranked match examples and validate the
   calibrator on an independent holdout set; the production dataset is empty.
3. Add source-backed coefficients; until then the engine is a search framework,
   not a validated Ranked win predictor.
4. Add deeper differential tests for transposition-table bounds and ban-search
   seat symmetry.


## Read-only model database audit

Before running a search against an explicit Astra database, inspect its table
coverage with:

```bash
python -m engine.python.cli audit --database database.json --json
```

The audit reports brawler strength/mechanics records, directed matchup,
pair/triple synergy, map/mode modifier and policy coverage, plus malformed
interaction keys. It does not fill missing entries, infer zero coefficients,
or change the database. Coverage is descriptive: the engine currently treats
some absent entries as zero, so a structurally runnable database is not
necessarily a defensible model. The report only marks production readiness
when the database explicitly declares `model_eligible: true`, has a
non-empty provenance object, and passes structural checks. Those declarations
still require human source review; they are not automatically verified.


## Evidence bridge (no coefficient conversion)

The evidence bridge validates the project matchup and synergy registries and
groups eligible records by exact Ranked map, mode, and brawler pair:

```bash
python -m engine.python.cli evidence-audit \
  --database database.json --json
```

It reads `data/matchup_evidence.json` and
`data/synergy_evidence.json`, checks active/verified/Ranked scope,
HTTPS provenance, timezone-aware retrieval timestamps, finite numeric values,
roster membership, unique evidence IDs, and exact current Ranked map/mode
membership. NaN/infinity, naive timestamps, and duplicate map entries are
rejected. It writes `data/evidence_import_manifest.json` by
default (override with `--evidence-output`). Contradictory values are flagged
rather than averaged. The manifest preserves evidence IDs and coverage, but
writes **zero Astra coefficients** and always reports
`scoring_eligible: false`.

This is deliberate: BrawlFish evidence labels (-2..+2) are expert-coded
ordinal observations, while Astra consumes raw numeric coefficients inside
a separate nonlinear evaluator. No validated transformation currently links
those scales. A future scoring importer requires a defined transformation,
source review, and independent validation. The synergy registry currently
starts empty. Provisional brawler-profile and map-geometry review queues are
not promoted into numeric mechanics or map weights.
