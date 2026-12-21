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

# Validate an explicitly supplied Astra-format model database
python -m engine.python.cli validate --database database.json

# Run analysis using database.json, position.json, and config.json
python -m engine.python.cli analyze --depth 4 --time 2500 --multipv 5 --json

# Other commands: ban, eval, perft, policy
python -m engine.python.cli ban --json
python -m engine.python.cli perft --depth 3
```

The CLI never creates a placeholder database with invented strengths or
matchups. `init` creates only configuration and position templates. Search
commands require a valid explicit model database. Add `--all` to disable
personal-pool filtering for search; the default is to respect the configured
player pool.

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

## Project adapter

- Reads `data/brawlfish.json` and the dated Ranked map-pool snapshot.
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

The Python suite also smoke-tests CLI initialization and database validation.
The CLI initialization test asserts that no database file is fabricated.

Python regression tests cover adapter normalization, duplicate handling,
position validation, personal-pool filtering, policy normalization, perft,
terminal output, and a bounded search smoke test. All fixtures are synthetic;
they do not establish real Brawl Stars coefficients or recommendations.

## Remaining work

1. Port the standalone CLI and JSON file workflow.
2. Build an explicit, provenance-bearing converter from project registries to
   Astra database format, once the coefficient schema and source evidence are
   agreed.
3. Add source-backed coefficients and calibration tests; until then the engine
   is a search framework, not a validated Ranked win predictor.
4. Add deeper differential tests for Alpha-Beta versus exhaustive minimax,
   transposition-table bounds, timeout behavior, and ban-search seat symmetry.
