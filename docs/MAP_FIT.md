# Brawler and map-geometry interaction

The qualitative map-fit component lives in `src/draft/map-fit.js`.
Its rule registry, `data/map_fit_rules.json`, starts empty.

## Rule contract

A rule joins one exact brawler trait/value to one exact map-geometry feature/level.
It must include a concise rationale, HTTPS source URL, source name, retrieval
timestamp, `scope: "expert_review"`, `confidence: "verified"`, and
`status: "active"`.

The effect is one of:

- `supports`: the reviewed interaction is considered favorable to the trait.
- `constrains`: the reviewed interaction is considered limiting.
- `situational`: the reviewed interaction depends on other draft conditions.

These are qualitative expert-review judgments, not game-mechanics facts,
measured win-rate effects, or causal estimates. Each rule must be reviewed
and sourced independently. Do not populate rules from intuition alone.

## Evaluation

`analyzeMapFit(draft, mapGeometry, brawlerContext, rules)` applies rules only
when both the verified map profile and the exact picked brawler trait/value
are available. Geometry level and trait value must match exactly. Missing
context produces `insufficient_context`; missing rules remain explicit.
Contradictory effects for the same condition are withheld and reported.

The component returns per-brawler findings only. It does not rank picks,
recommend a brawler, estimate win rates, or produce a numeric draft score.
It must remain separate from matchup and team-synergy scores until a future
calibrated model is supported by appropriate data.

Synthetic test fixtures are not real brawler or map evaluations.
