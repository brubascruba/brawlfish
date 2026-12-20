# Team synergy evidence

`evaluateTeamSynergy(draft, evidenceRecords)` is exported from
`src/draft/synergy.js`. It evaluates the three unordered pairs among the
user team's three selected brawlers for the exact map and mode.

A score is emitted only when all three pairs have exactly one distinct value
from active, verified Ranked synergy records. Records from professional esports,
other maps/modes, partial confidence, or unverified confidence are excluded.
Contradictory verified values cause a conflict and suppress the score.

The input value scale is -2..+2 from the user's team perspective. The output
is the mean scaled by five to -10..+10. Pair order is normalized, so A/B and
B/A represent the same pair.

Synergy remains a separate component from opponent matchup evaluation. The
engine must not add the two scores until a calibrated combined model and
independent validation data exist. Test fixtures are synthetic and are not
real game evidence.
