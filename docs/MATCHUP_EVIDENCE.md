# Matchup Evidence Registry v1.0

## Purpose

This registry stores traceable matchup observations for the draft engine. It starts empty. No brawler is assigned a matchup rating until a source-backed record is reviewed and added.

## Record contract

Each record contains:

- `evidence_id`: stable unique identifier
- `map` and `mode`: exact map and mode context
- `user_brawler` and `opponent_brawler`: exact names
- `advantage`: expert-coded value from -2 to +2, always from the user's team perspective
- `status`: only `active` records are eligible
- `scope`: `ranked`, `professional_esports`, or `game_reference`
- `confidence`: `verified`, `partial`, or `unverified`
- `source_name`, `source_url`, and `retrieved_at`
- `rationale`: concise explanation of the observation

## Eligibility

Only records that are active, verified, and scoped to Ranked can be returned as scoring evidence. Professional esports observations are retained separately and cannot silently become Ranked evidence. Partial and unverified records may be reviewed but are not scoring inputs.

The source URL must be HTTPS and the retrieval timestamp must parse as a date. A reviewer must verify the source and rationale before activating a record.

## Advantage scale

| Value | Meaning |
|---:|---|
| -2 | Strongly favors the opponent |
| -1 | Favors the opponent |
| 0 | Neutral or no supported directional edge |
| +1 | Favors the user's team |
| +2 | Strongly favors the user's team |

These are curated evidence labels, not win probabilities. They must not be inferred from popularity or professional pick rates.

## Current status

`data/matchup_evidence.json` contains zero records. Therefore the engine must not produce a matchup score from this registry yet.

## Code

- `src/draft/evidence.js` validates individual records and finds exact map/mode/pair matches.
- `test/evidence.test.js` covers validation and lookup behavior.

## Adding evidence

1. Confirm the exact map and mode names.
2. Record the source and retrieval timestamp.
3. Identify the data scope.
4. Write a concise, falsifiable rationale.
5. Review the record before setting `status` to `active`.
6. Keep contradictory observations as separate records rather than silently overwriting history.
