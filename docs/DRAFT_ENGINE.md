# Draft Engine v0.1

## Scope

The first engine milestone validates a completed six-pick Ranked draft and enforces the player's configured brawler pool. It does not yet rank picks by meta strength.

## Pick order

The engine models the 1-2-2-1 sequence as four consecutive blocks. The input must identify `firstPickTeam` as either `user` or `opponent`. The resulting team sequence is:

1. First-pick team: 1 pick
2. Other team: 2 picks
3. First-pick team: 2 picks
4. Other team: 1 pick

The explicit `team` field on every pick is checked against this sequence. This avoids inferring the user's side from a screenshot or an incomplete draft.

## Validation rules

- Exactly six picks are required for a completed draft.
- Pick steps must be numbered 1 through 6 in order.
- Every pick must have a team and a non-empty brawler name.
- A brawler cannot be picked twice.
- A banned brawler cannot be picked.
- Every user-team pick must be present in `playerPool`.
- Brawler names are compared exactly. Ambiguous profile names are not silently canonicalized.

## Draft context

`analyzeDraftContext(draft, playerPool)` is exported from `src/draft/context.js`. It labels each pick by its position in the 1-2-2-1 sequence, identifies which team owns the opening and closing picks, and reports bans that remove brawlers from the configured player pool. It does not score picks or infer ban value. Invalid drafts return no timing interpretation.

## Evaluation contract

A structurally valid draft currently returns:

- `status: "insufficient_matchup_data"`
- `score: null`
- `tag: null`
- `confidence: "not_scored"`

This is intentional. A score from -10 to +10 must not be generated until BrawlFish has curated, versioned evidence for map/mode matchups, team synergy, and counter-picks. The evaluator returns score components, evidence references, rationale, and confidence rather than a black-box number. Pick timing and pool-ban effects are exposed separately as context, not as evidence of advantage.

## Run tests

Requires Node.js 20 or newer:

```bash
npm test
```

## Next milestone

Add a versioned matchup dataset with provenance fields, then implement scoring as independently testable components. Keep professional tournament data separate from Ranked evidence.
