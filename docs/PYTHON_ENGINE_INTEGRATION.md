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

This stage exposes the search API as a module; the original standalone CLI and
terminal renderer have not yet been ported. Use Python 3.10+ and the standard
library only.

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
