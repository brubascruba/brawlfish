"""Read-only completeness and provenance audit for an Astra model database."""
from __future__ import annotations

from itertools import combinations
from typing import Any


def _coverage(actual: int, expected: int) -> dict[str, Any]:
    return {
        "present": actual,
        "expected": expected,
        "fraction": round(actual / expected, 4) if expected else 1.0,
    }


def audit_database(data: dict[str, Any]) -> dict[str, Any]:
    """Report model-table coverage without filling defaults or changing the input."""
    if not isinstance(data, dict):
        raise ValueError("Database must be an object")

    brawlers = data.get("brawlers", {})
    maps = data.get("maps", {})
    modes = data.get("modes", {})
    if not isinstance(brawlers, dict) or not isinstance(maps, dict) or not isinstance(modes, dict):
        raise ValueError("brawlers, maps, and modes must be objects")

    roster = sorted(name for name in brawlers if isinstance(name, str) and name)
    n = len(roster)
    counters = data.get("counters", {})
    synergies = data.get("synergies", {})
    triples = data.get("triples", {})
    policy = data.get("policy", {})
    for name, value in (("counters", counters), ("synergies", synergies),
                        ("triples", triples), ("policy", policy)):
        if not isinstance(value, dict):
            raise ValueError(f"{name} must be an object")

    valid_directed = {f"{a}|{b}" for a in roster for b in roster if a != b}
    valid_pairs = {"|".join(pair) for pair in combinations(roster, 2)}
    valid_triples = {"|".join(triple) for triple in combinations(roster, 3)}

    strength_count = sum(
        isinstance(record, dict) and "strength" in record
        for record in brawlers.values()
    )
    mechanics_count = sum(
        isinstance(record, dict) and isinstance(record.get("mechanics", []), list)
        for record in brawlers.values()
    )
    counter_keys = {key for key in counters if isinstance(key, str)}
    synergy_keys = {key for key in synergies if isinstance(key, str)}
    triple_keys = {key for key in triples if isinstance(key, str)}

    def modifier_count(records: dict[str, Any], field: str) -> int:
        return sum(
            isinstance(record, dict) and isinstance(record.get(field, {}), dict)
            and bool(record.get(field, {}))
            for record in records.values()
        )

    policy_counts = {}
    for section in ("positions", "maps", "modes", "global"):
        table = policy.get(section, {})
        policy_counts[section] = len(table) if isinstance(table, dict) else 0
    policy_present = sum(policy_counts.values())

    provenance = data.get("provenance")
    provenance_declared = isinstance(provenance, dict) and bool(provenance)
    explicit_eligible = data.get("model_eligible") is True
    structural_complete = (
        n >= 6 and strength_count == n and mechanics_count == n
        and not (counter_keys - valid_directed)
        and not (synergy_keys - valid_pairs)
        and not (triple_keys - valid_triples)
        and all(isinstance(key, str) for key in counters)
        and all(isinstance(key, str) for key in synergies)
        and all(isinstance(key, str) for key in triples)
    )
    return {
        "status": "audit_complete",
        "patch": data.get("patch"),
        "roster_size": n,
        "coverage": {
            "brawler_strengths": _coverage(strength_count, n),
            "brawler_mechanics_records": _coverage(mechanics_count, n),
            "directed_matchups": _coverage(len(counter_keys & valid_directed), len(valid_directed)),
            "pair_synergies": _coverage(len(synergy_keys & valid_pairs), len(valid_pairs)),
            "triple_synergies": _coverage(len(triple_keys & valid_triples), len(valid_triples)),
            "maps_with_brawler_modifiers": _coverage(
                modifier_count(maps, "brawler_modifiers"), len(maps)),
            "modes_with_brawler_modifiers": _coverage(
                modifier_count(modes, "brawler_modifiers"), len(modes)),
            "policy_distributions": {"present": policy_present, "by_section": policy_counts},
        },
        "invalid_keys": {
            "directed_matchups": sorted(counter_keys - valid_directed)
                + [repr(key) for key in counters if not isinstance(key, str)],
            "pair_synergies": sorted(synergy_keys - valid_pairs)
                + [repr(key) for key in synergies if not isinstance(key, str)],
            "triple_synergies": sorted(triple_keys - valid_triples)
                + [repr(key) for key in triples if not isinstance(key, str)],
        },
        "provenance_declared": provenance_declared,
        "model_eligible_declared": explicit_eligible,
        "structural_complete": structural_complete,
        "declared_ready": bool(structural_complete and provenance_declared and explicit_eligible),
        "production_ready": False,
        "warnings": [
            "Coverage is descriptive; absent table entries may be interpreted as zero by the search core.",
            "A declared provenance object is not proof that every coefficient is independently verified.",
            "declared_ready only reflects database flags; this audit cannot independently verify source evidence.",
            "production_ready remains false until coefficient-level evidence has been independently reviewed.",
        ],
    }
