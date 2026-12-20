# Brawler profiles

The descriptive brawler-profile component lives in `src/draft/brawler-profiles.js`.
The registry at `data/brawler_profiles.json` starts empty. No brawler attributes
are populated from memory or assumed game knowledge.

## Trait contract

Each profile identifies one exact brawler and contains trait-level records.
Supported traits are:

- `range_class`: very_short, short, medium, long, very_long, variable, unknown
- `mobility`: low, medium, high, very_high, unknown
- `wall_interaction`: limited, breaks_walls, destroys_cover, wall_dependent, neutral, unknown
- `bush_interaction`: weak, situational, strong, reveals_bushes, unknown
- `area_control`, `objective_pressure`, `survivability`: low, medium, high, very_high, unknown
- `role_tags`: lane, controller, assassin, support, tank, damage, thrower, sniper, hybrid, unknown

Every trait must carry its own source name, HTTPS URL, retrieval timestamp,
scope (`game_reference` or `expert_review`), verified confidence, and active
status. Game-reference facts and expert-review classifications are kept
distinguishable. A trait is not eligible for use without this provenance.

## Analysis

`analyzeBrawlerProfiles(draft, profiles)` attaches available traits to the
six exact picks. Missing profiles remain missing. Conflicting verified values
for the same brawler/trait are reported and withheld.

This component is descriptive only: it does not rank brawlers, infer a trait
from a map, estimate win rate, recommend a pick, or add a numeric bonus to
matchup, synergy, or map-geometry results. Synthetic test fixtures are not
real brawler data.
