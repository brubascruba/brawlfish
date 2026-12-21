# Python engine integration

## Current stage

The integration branch adds a conservative Python adapter for BrawlFish-owned
player and Ranked map data. It does **not** yet port or replace the Astra 6.3
search engine. The original Astra 6.3 source is required to preserve its exact
Alpha-Beta, Expectimax, transposition-table, iterative-deepening, MultiPV,
ban-search, and perft behavior.

## Adapter contract

- Reads `data/brawlfish.json` and the dated Ranked map-pool snapshot.
- Normalizes case and the confirmed aliases `tik -> Tick`, `bow -> Bo`,
  and `jene -> Gene`.
- Maps project region `Europe` to Astra's `EU` label.
- Preserves `Thunderfrogs` as the user-confirmed spelling without assigning
  an unverified game-data ID.
- Rejects duplicate pool entries after alias normalization.
- Validates that each map-pool mode has exactly four unique maps.

## Deliberate scoring gate

The current project does not provide verified strength, map/mode, directed
matchup, synergy, triple-synergy, or mechanic-interaction coefficients.
The adapter therefore reports `model_data_status: insufficient` and lists
missing inputs. It does not create defaults or convert a heuristic into a
calibrated win probability.

## Tests

Run:

```bash
python -m unittest discover -s tests -v
```

The current tests cover alias normalization, region normalization, duplicate
rejection, map-pool validation, and the no-fabricated-coefficients gate.

## Next integration step

Port the exact Astra 6.3 engine implementation behind this adapter, then
validate its database schema against the project data and add regression tests
for move ordering, team-turn sequence, duplicate bans/pool entries, search
timeouts, transposition-table correctness, and both user seat positions.
