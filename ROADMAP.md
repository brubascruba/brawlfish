# BrawlFish Roadmap

This roadmap tracks engineering readiness, not a promise that unverified data is complete.

## P0 — Make the data pipeline dependable

- [x] Add a strict user-entered Ranked match-history importer.
- [x] Expose the importer as a CLI command independent of the Astra model database.
- [x] Reject malformed existing history records and duplicate IDs.
- [ ] Add a documented match-history schema and representative anonymized fixtures.
- [ ] Add export/inspection commands for imported history without treating user labels as verified evidence.
- [ ] Define a human review process that can promote records into evidence registries with provenance.

## P1 — Establish trustworthy model inputs

- [ ] Resolve the canonical game-data identity for Thunderfrogs before relying on external statistics for it.
- [ ] Review all provisional map-geometry entries against current in-game map layouts.
- [ ] Review brawler identity/trait profiles and mark each reviewed field with provenance.
- [ ] Collect exact-map, exact-mode, patch-aware Ranked matchup and synergy observations.
- [ ] Keep contradictory observations visible; do not silently average or discard them.
- [ ] Define a validated transformation from reviewed evidence to Astra coefficient units, or keep the bridge non-scoring.

## P2 — Validate search quality

- [ ] Build a representative, source-backed Ranked draft dataset covering all six core modes.
- [ ] Compare engine rankings against expert-reviewed draft decisions and tournament drafts.
- [ ] Add held-out evaluation and regression cases for first/last pick, bans, counterpicks, map fit, and team synergy.
- [ ] Measure search stability, latency, and timeout behavior across realistic positions.
- [ ] Do not expose calibrated win probability until an independent holdout set supports it.

## P3 — Release readiness

- [ ] Complete Python and Node.js CI on the feature branch.
- [ ] Run end-to-end CLI validation against an explicitly supplied, reviewed Astra database.
- [ ] Audit provenance, data freshness, and model completeness.
- [ ] Document known limitations and reproducible setup instructions.
- [ ] Request explicit approval before merging the integration branch into `main`.

## Current known blockers

- The repository does not yet contain a production-ready Astra coefficient database.
- Matchup and synergy registries do not yet provide complete verified scoring evidence.
- Calibration data is insufficient for production probability output.
- Provisional geometry and brawler-profile review queues must not be used as verified scoring inputs.

## Priority rule

Correctness and evidence quality take precedence over adding more draft heuristics or producing more confident-looking scores.
