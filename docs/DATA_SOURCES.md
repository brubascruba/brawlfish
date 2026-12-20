# Data sources and integration policy

Last reviewed: 2026-12-20

BrawlFish must distinguish the source of each fact and must not treat professional esports data as Ranked match statistics.

## 1. Supercell Brawl Stars API

**Status:** official source; integration not implemented.

- Developer portal: https://developer.brawlstars.com/
- Intended use: official game data exposed by the API, subject to the current endpoint documentation and access rules.
- Credential handling: keep the API token in a server-side environment variable or secret manager. Never commit it, expose it to browser code, or store it in the player JSON.
- Before implementation: verify current endpoints, authentication requirements, IP restrictions, response fields, and rate limits in the official portal.
- Limitation: do not assume the API exposes draft-specific Ranked bans/picks or all data needed for a full draft recommendation. Confirm endpoint coverage first.

## 2. BrawlZone

**Status:** unverified; no public API contract confirmed for this project.

- Potential use: map/mode statistics and meta context, if an authorized API or export is available.
- Do not invent endpoint URLs, scrape pages without permission, or bypass access controls.
- Integration can proceed only after verifying official documentation, permitted use, rate limits, and attribution requirements.
- Until then, treat BrawlZone as a manually supplied research reference, not an automated data feed.

## 3. Liquipedia

**Status:** possible source for professional esports context; access and product fit must be confirmed.

- API information: https://liquipedia.net/api
- API terms: https://liquipedia.net/api-terms-of-use
- Liquipedia's terms distinguish its data API from its MediaWiki API. The MediaWiki API is not supported for general non-editing data use; use the approved data API route for that purpose.
- Access to LiquipediaDB data requires approval and is subject to the granted plan and rate limits.
- Reused content must follow the applicable attribution and license requirements. Cache results where possible and do not share API keys.
- Use only for tournaments, teams, players, and professional match context. Do not mix it into Ranked win-rate or pick-rate calculations.

## 4. Source metadata required for imported records

Every imported fact should carry as much of the following metadata as the provider makes available:

- `source_id`: stable internal source identifier
- `source_name`: provider name
- `source_url`: page or endpoint reference, when permitted
- `retrieved_at`: UTC timestamp
- `source_updated_at`: provider timestamp, if supplied
- `data_scope`: for example `ranked`, `professional_esports`, or `game_reference`
- `confidence`: `verified`, `partial`, or `unverified`

Do not manufacture missing metadata. Use `null` or omit optional fields when the provider does not supply them.

## 5. Data separation

| Dataset | Allowed use | Must not be used as |
|---|---|---|
| Supercell official game data | Game entities and fields exposed by official endpoints | Unavailable draft telemetry |
| BrawlZone (if authorized) | Map/mode/meta context within its documented scope | A source with assumed API access |
| Liquipedia | Professional tournaments and esports history | Ranked player statistics |
| User-entered match records | The user's own draft history and outcomes | Global meta statistics |

## 6. Implementation gate

An adapter must not be marked `active` until:
1. Official access and terms have been checked.
2. Authentication is implemented without exposing secrets.
3. Response parsing is validated against real provider responses.
4. Rate limiting, retries, and error handling are in place.
5. Imported records preserve provenance and data scope.
6. Tests cover missing, malformed, and partial responses.

## References

- Supercell Brawl Stars Developer Portal: https://developer.brawlstars.com/
- Liquipedia API: https://liquipedia.net/api
- Liquipedia API Terms of Use: https://liquipedia.net/api-terms-of-use
