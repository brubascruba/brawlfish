"""Conservative adapter from BrawlFish project JSON to a Python draft profile.

This module deliberately does not invent Astra engine coefficients. It only
normalizes project-owned player/map context and reports missing model data.
Python 3.10+, standard library only.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ALIASES = {"tik": "Tick", "bow": "Bo", "jene": "Gene", "thunder frogs": "Thunderfrogs"}
CANONICAL_NAMES = {
    "chester": "Chester", "thunderfrogs": "Thunderfrogs", "colt": "Colt",
    "najia": "Najia", "meeple": "Meeple", "frank": "Frank", "stu": "Stu",
    "bull": "Bull", "gus": "Gus", "gene": "Gene", "lumi": "Lumi",
    "tick": "Tick", "dynamike": "Dynamike", "mico": "Mico", "bo": "Bo",
    "pierce": "Pierce", "leon": "Leon", "otis": "Otis", "janet": "Janet",
    "edgar": "Edgar", "draco": "Draco",
}


class ProjectDataError(ValueError):
    """Raised when project JSON cannot safely be adapted."""


@dataclass(frozen=True)
class PlayerContext:
    rank: str
    region: str
    power_level: int
    brawlers: tuple[str, ...]
    aliases: dict[str, str]


def canonicalize_brawler(name: str, aliases: dict[str, str] | None = None) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ProjectDataError("Brawler name must be a non-empty string.")
    raw = name.strip()
    alias_map = {**ALIASES, **(aliases or {})}
    alias_target = alias_map.get(raw.casefold())
    if alias_target:
        raw = alias_target
    return CANONICAL_NAMES.get(raw.casefold(), raw)


def build_player_context(database: dict[str, Any]) -> PlayerContext:
    try:
        profile = database["player_profile"]
        raw_brawlers = profile["brawlers"]
    except (KeyError, TypeError) as exc:
        raise ProjectDataError("player_profile.brawlers is required.") from exc
    if not isinstance(raw_brawlers, list) or not raw_brawlers:
        raise ProjectDataError("player_profile.brawlers must be a non-empty list.")
    aliases = profile.get("name_aliases", {})
    if not isinstance(aliases, dict):
        raise ProjectDataError("player_profile.name_aliases must be an object.")
    normalized = tuple(canonicalize_brawler(name, aliases) for name in raw_brawlers)
    folded = [name.casefold() for name in normalized]
    if len(set(folded)) != len(folded):
        raise ProjectDataError("Player pool contains duplicate brawlers after alias normalization.")
    rank = profile.get("rank")
    region = profile.get("region")
    power_level = profile.get("power_level")
    if not isinstance(rank, str) or not rank.strip():
        raise ProjectDataError("player_profile.rank is required.")
    if not isinstance(region, str) or not region.strip():
        raise ProjectDataError("player_profile.region is required.")
    if not isinstance(power_level, int) or isinstance(power_level, bool) or power_level < 1:
        raise ProjectDataError("player_profile.power_level must be a positive integer.")
    normalized_region = {"europe": "EU"}.get(region.casefold(), region.upper())
    return PlayerContext(rank.strip(), normalized_region, power_level, normalized, dict(aliases))


def validate_ranked_map_pool(dataset: dict[str, Any]) -> dict[str, Any]:
    modes = dataset.get("modes") if isinstance(dataset, dict) else None
    if not isinstance(modes, list) or not modes:
        raise ProjectDataError("Ranked map pool must contain a non-empty modes list.")
    result: dict[str, tuple[str, ...]] = {}
    for item in modes:
        if not isinstance(item, dict):
            raise ProjectDataError("Each map-pool mode must be an object.")
        mode, maps = item.get("mode"), item.get("maps")
        if not isinstance(mode, str) or not mode.strip() or not isinstance(maps, list):
            raise ProjectDataError("Each mode requires a name and maps array.")
        if mode in result:
            raise ProjectDataError(f"Duplicate mode: {mode}")
        if len(maps) != 4 or any(not isinstance(m, str) or not m.strip() for m in maps):
            raise ProjectDataError(f"Mode {mode} must contain exactly four named maps.")
        if len({m.casefold() for m in maps}) != 4:
            raise ProjectDataError(f"Mode {mode} contains duplicate maps.")
        result[mode] = tuple(maps)
    return result


def load_project_context(data_dir: str | Path) -> dict[str, Any]:
    root = Path(data_dir)
    try:
        database = json.loads((root / "brawlfish.json").read_text(encoding="utf-8"))
        map_pool = json.loads((root / "ranked_map_pool_2026-12-20.json").read_text(encoding="utf-8"))
        meta_snapshot = json.loads((root / "meta_snapshot_2026-12-20.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProjectDataError(f"Unable to load project data: {exc}") from exc
    player = build_player_context(database)
    maps = validate_ranked_map_pool(map_pool)
    return {
        "player": player,
        "ranked_maps": maps,
        "meta_snapshot": meta_snapshot,
        "model_data_status": "insufficient",
        "missing_model_data": [
            "brawler strength coefficients",
            "map and mode evaluation coefficients",
            "verified directed matchup coefficients",
            "verified pair/triple synergy coefficients",
            "mechanic interaction coefficients",
        ],
        "notes": [
            "Thunderfrogs is preserved as the user-confirmed spelling; its game-data identity remains unverified.",
            "No numeric model coefficients are generated by this adapter.",
            "Ranked map membership does not imply map geometry or brawler recommendations.",
        ],
    }



def apply_player_context_to_astra_database(
    model_database: dict[str, Any],
    player: PlayerContext,
) -> dict[str, Any]:
    """Return a copy of an explicit Astra model DB with the project player context.

    This only transfers identity/context fields. Strengths, matchups, map
    modifiers, synergies, mechanics and policy remain exactly as supplied.
    """
    if not isinstance(model_database, dict):
        raise ProjectDataError("Astra model database must be an object.")
    roster = model_database.get("brawlers")
    if not isinstance(roster, dict):
        raise ProjectDataError("Astra model database must contain a brawlers object.")
    unknown = set(player.brawlers) - set(roster)
    if unknown:
        raise ProjectDataError(
            "Player pool contains brawlers absent from the model roster: "
            + ", ".join(sorted(unknown))
        )
    adapted = dict(model_database)
    adapted["player_pool"] = list(player.brawlers)
    adapted["region"] = player.region
    adapted["rank"] = player.rank
    return adapted



def apply_full_project_context_to_astra_database(
    model_database: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    """Attach project-owned profile/map/meta context to an explicit Astra DB.

    The numeric Astra model tables are preserved byte-for-byte at the JSON
    value level. Meta statistics are attached as descriptive context only and
    are never converted into strength, matchup, synergy, or policy weights.
    """
    if not isinstance(context, dict) or not isinstance(context.get("player"), PlayerContext):
        raise ProjectDataError("A valid loaded project context is required.")
    player = context["player"]
    adapted = apply_player_context_to_astra_database(model_database, player)
    maps = context.get("ranked_maps")
    if not isinstance(maps, dict):
        raise ProjectDataError("Project Ranked map context is missing.")
    meta = context.get("meta_snapshot")
    if not isinstance(meta, dict):
        raise ProjectDataError("Project meta snapshot is missing.")
    raw_maps = adapted.get("maps", {})
    raw_modes = adapted.get("modes", {})
    if not isinstance(raw_maps, dict) or not isinstance(raw_modes, dict):
        raise ProjectDataError("Astra maps and modes tables must be objects.")
    merged_maps = dict(raw_maps)
    merged_modes = dict(raw_modes)
    for mode, map_names in maps.items():
        merged_modes.setdefault(mode, {})
        if not isinstance(merged_modes[mode], dict):
            raise ProjectDataError(f"Invalid Astra mode record: {mode}")
        for map_name in map_names:
            if map_name in merged_maps:
                if not isinstance(merged_maps[map_name], dict):
                    raise ProjectDataError(f"Invalid Astra map record: {map_name}")
                existing_mode = merged_maps[map_name].get("mode")
                if existing_mode is not None and existing_mode != mode:
                    raise ProjectDataError(f"Map/mode conflict for {map_name}")
                merged_maps[map_name] = {**merged_maps[map_name], "mode": mode}
            else:
                merged_maps[map_name] = {"mode": mode}
    adapted["maps"] = merged_maps
    adapted["modes"] = merged_modes
    adapted["project_context"] = {
        "rank": player.rank,
        "region": player.region,
        "power_level": player.power_level,
        "player_pool": list(player.brawlers),
        "ranked_maps": {mode: list(names) for mode, names in maps.items()},
        "meta_snapshot_date": meta.get("snapshot_date"),
        "meta_snapshot_source": meta.get("source"),
        "meta_brawler_rows": meta.get("user_pool_ranked_results", []),
        "meta_policy": meta.get("policy", {}),
        "scoring_eligible": False,
        "note": "Descriptive Ranked meta context only. Not converted to Astra coefficients.",
    }
    return adapted
