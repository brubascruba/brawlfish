# Next-pick recommendations

`rankNextPickCandidates(draft, playerPool, evidenceRecords)` is exported from
`src/draft/recommendations.js`.

It accepts a partial draft with zero to five completed picks and evaluates only
when the next slot belongs to the user's team. Candidate brawlers are limited to
the configured player pool and exclude all bans and prior picks.

A candidate is ranked only if every already-revealed opposing pick has exactly
one distinct advantage value among active, verified Ranked evidence records
for the exact map and mode. Missing evidence or contradictory values excludes
that candidate. Candidates are sorted by mean pairwise advantage scaled from
-2..+2 to -10..+10; ties are alphabetical for deterministic output.

This is deliberately a matchup-only recommendation, not a complete draft
optimizer. It does not infer synergy, map geometry, strategic ban value,
first/last-pick leverage, or current-meta strength. Duplicate evidence records
with the same value do not create a conflict; different values do.

Test fixtures use synthetic values and example.com solely to verify behavior.
They are not real Brawl Stars matchup claims and must not enter production data.
