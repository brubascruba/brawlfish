# Brawler profile review queue

The provisional source review queue is stored in `data/brawler_profile_review_queue.json`.
It cross-checks exact names, game IDs, and official in-game class labels exposed by
BrawlAPI's game-data-derived brawler records.

## Important separation

- The queue is **not** the production profile registry.
- Every candidate is marked `needs_human_review`, `provisional`, and
  `engine_eligible: false`.
- Candidate game classes are mapped to the existing `role_tags` vocabulary
  only as a review aid.
- The queue does not infer range, mobility, wall interaction, bush interaction,
  area control, objective pressure, survivability, map fit, or draft strength.
- No candidate is copied into `data/brawler_profiles.json` until it has been
  reviewed and converted to a trait record that passes the production validator.

## Current review batch

Sixteen exact player-pool names have a captured BrawlAPI identity and game-class
candidate in this batch: Chester, Colt, Najia, Meeple, Frank, Stu, Bull, Gus,
Gene, Lumi, Tick, Dynamike, Mico, Bo, Pierce, and Leon.

Otis, Janet, Edgar, and Draco remain in the pending capture list. The user clarified that the player entry `thunderfrogs` means the localized/display name
`громожабы`. Its canonical English brawler identity and game-data ID are still
unverified, so the queue preserves the user wording without guessing a match.

## Source

- BrawlAPI brawler data: https://api.brawlapi.com/v1/brawlers
- BrawlAPI reference: https://brawlapi.com/

BrawlAPI documents the endpoint as game-data-derived and exposes brawler IDs,
names, class labels, and ability descriptions. BrawlFish uses this as a
third-party game-reference source, not as a Supercell-operated API. Retrieved
candidate values still require review before production use.

Run `npm test` with Node.js 20+ to validate queue separation and pending names.
