"""Strict importer for user-entered Ranked match history.

This module validates records and merges them into a separate history dataset.
It does not infer missing draft events, outcomes, or evaluations.
"""
from __future__ import annotations

from copy import deepcopy
import math
from typing import Any


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_match_record(
    record: Any,
    ranked_maps: dict[str, list[str]],
    player_pool: list[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["record must be an object"]

    required = ("match_id", "mode", "map", "first_pick_team", "user_team",
                "user_slot", "bans", "pick_order", "result", "key_mistake")
    for field in required:
        if field not in record:
            errors.append(f"{field} is required")
    if errors:
        return errors

    if not _nonempty(record["match_id"]):
        errors.append("match_id must be a non-empty string")
    if not _nonempty(record["mode"]) or not isinstance(record["mode"], str) or record["mode"] not in ranked_maps:
        errors.append("mode must be a known Ranked mode")
    if not _nonempty(record["map"]) or not isinstance(record["map"], str) or not _nonempty(record["mode"]) or not isinstance(record["mode"], str) or record["mode"] not in ranked_maps or record["map"] not in ranked_maps.get(record["mode"], []):
        errors.append("map must belong to the exact Ranked mode")
    if record["first_pick_team"] not in ("user", "opponent"):
        errors.append("first_pick_team must be user or opponent")
    if record["user_team"] not in ("user", "opponent"):
        errors.append("user_team must be user or opponent")
    if isinstance(record["user_slot"], bool) or record["user_slot"] not in (1, 2):
        errors.append("user_slot must be 1 or 2")

    bans = record["bans"]
    if not isinstance(bans, list) or any(not _nonempty(x) for x in bans):
        errors.append("bans must be an array of non-empty brawler names")
        bans = []
    elif len(bans) != len(set(bans)):
        errors.append("duplicate brawler in bans")

    picks = record["pick_order"]
    if not isinstance(picks, list) or len(picks) != 6:
        errors.append("pick_order must contain exactly six picks")
        picks = []
    expected = ([record["first_pick_team"]] * 1 +
                (["opponent" if record["first_pick_team"] == "user" else "user"] * 2) +
                [record["first_pick_team"]] * 2 +
                (["opponent" if record["first_pick_team"] == "user" else "user"] * 1)) if record["first_pick_team"] in ("user", "opponent") else []
    names: list[str] = []
    if picks:
        for index, pick in enumerate(picks, 1):
            if not isinstance(pick, dict):
                errors.append(f"pick {index} must be an object")
                continue
            if pick.get("step") != index:
                errors.append(f"pick {index} has an invalid step")
            if pick.get("team") not in ("user", "opponent"):
                errors.append(f"pick {index} has an invalid team")
            elif index <= len(expected) and pick["team"] != expected[index - 1]:
                errors.append(f"pick {index} breaks the 1-2-2-1 sequence")
            if not _nonempty(pick.get("brawler")):
                errors.append(f"pick {index} needs a brawler name")
            else:
                names.append(pick["brawler"])
            value = pick.get("eval")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not -10 <= value <= 10:
                errors.append(f"pick {index} eval must be numeric in [-10, 10]")
            if pick.get("tag") not in ("!!", "!", "?!", "?", "??", None):
                errors.append(f"pick {index} has an invalid tag")

    if len(names) != len(set(names)):
        errors.append("duplicate brawler in picks")
    if set(names) & set(bans):
        errors.append("a banned brawler also appears in picks")
    if player_pool is not None and picks:
        allowed = set(player_pool)
        for pick in picks:
            if isinstance(pick, dict) and pick.get("team") == record["user_team"] and _nonempty(pick.get("brawler")) and pick["brawler"] not in allowed:
                errors.append(f"user pick is outside the player pool: {pick['brawler']}")

    if record["result"] not in ("win", "loss", "unknown"):
        errors.append("result must be win, loss, or unknown")
    if record["key_mistake"] is not None and not isinstance(record["key_mistake"], str):
        errors.append("key_mistake must be a string or null")
    return errors


def merge_match_history(
    existing: Any,
    incoming: Any,
    ranked_maps: dict[str, list[str]],
    player_pool: list[str] | None = None,
) -> dict[str, Any]:
    """Validate and append records; duplicate IDs reject the entire import."""
    if not isinstance(existing, dict) or not isinstance(existing.get("matches"), list):
        raise ValueError("Existing history must contain a matches array")
    if not isinstance(incoming, list):
        raise ValueError("Incoming match data must be an array")
    current = deepcopy(existing["matches"])
    ids: set[str] = set()
    for index, row in enumerate(current):
        if not isinstance(row, dict) or not _nonempty(row.get("match_id")):
            raise ValueError(f"Existing history record {index} has a missing or invalid match_id")
        match_id = row["match_id"]
        if match_id in ids:
            raise ValueError("Existing history has duplicate match IDs")
        ids.add(match_id)
    accepted = []
    errors = []
    for index, record in enumerate(incoming):
        row_errors = validate_match_record(record, ranked_maps, player_pool)
        if isinstance(record, dict) and record.get("match_id") in ids:
            row_errors.append("duplicate match_id")
        if row_errors:
            errors.append({"index": index, "match_id": record.get("match_id") if isinstance(record, dict) else None,
                           "errors": row_errors})
        else:
            ids.add(record["match_id"])
            accepted.append(deepcopy(record))
    if errors:
        raise ValueError({"import_rejected": errors, "accepted_before_rejection": len(accepted)})
    return {**deepcopy(existing), "matches": current + accepted}
