"""Evidence bridge: validate and group reviewed records without inventing Astra weights.

The BrawlFish evidence scale (-2..+2) is not calibrated to Astra's raw
coefficient space. This module therefore emits an auditable import manifest,
not numeric model coefficients.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import math
from typing import Any
from urllib.parse import urlparse


def _valid_https(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.hostname)


def _valid_time(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def _base_errors(record: Any, required: tuple[str, ...]) -> list[str]:
    if not isinstance(record, dict):
        return ["record must be an object"]
    errors = [f"{field} is required" for field in required
              if not isinstance(record.get(field), str) or not record[field].strip()]
    if isinstance(record.get("source_url"), str) and not _valid_https(record["source_url"]):
        errors.append("source_url must be a valid HTTPS URL")
    if not _valid_time(record.get("retrieved_at")):
        errors.append("retrieved_at must be a parseable date/time")
    value = record.get("advantage")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not -2 <= value <= 2:
        errors.append("advantage must be numeric in [-2, 2]")
    if record.get("scope") != "ranked":
        errors.append("only Ranked-scope evidence is eligible")
    if record.get("confidence") != "verified":
        errors.append("only verified evidence is eligible")
    if record.get("status") != "active":
        errors.append("only active evidence is eligible")
    return errors


def build_evidence_manifest(
    matchup_records: list[Any],
    synergy_records: list[Any],
    roster: list[str],
    ranked_maps: dict[str, list[str]],
) -> dict[str, Any]:
    """Build a provenance-preserving import manifest; never emit Astra weights."""
    if not isinstance(matchup_records, list) or not isinstance(synergy_records, list):
        raise ValueError("Evidence registries must contain records arrays")
    if (not isinstance(roster, list) or any(not isinstance(name, str) or not name.strip() for name in roster)
            or len(roster) != len(set(roster))):
        raise ValueError("Roster must be a unique list of non-empty brawler names")
    if not isinstance(ranked_maps, dict):
        raise ValueError("ranked_maps must be an object")

    map_modes: dict[str, str] = {}
    for mode, maps in ranked_maps.items():
        if not isinstance(mode, str) or not mode.strip() or not isinstance(maps, list):
            raise ValueError("Invalid Ranked map-pool entry")
        if any(not isinstance(name, str) or not name.strip() for name in maps):
            raise ValueError("Ranked map names must be non-empty strings")
        if len(maps) != len(set(maps)):
            raise ValueError(f"Duplicate map inside Ranked mode: {mode}")
        for map_name in maps:
            if map_name in map_modes:
                raise ValueError(f"Map appears in multiple modes: {map_name}")
            map_modes[map_name] = mode

    rejected: list[dict[str, Any]] = []
    eligible_matchups: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    eligible_synergies: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    seen_ids: set[str] = set()

    for kind, records in (("matchup", matchup_records), ("synergy", synergy_records)):
        for index, record in enumerate(records):
            required = (
                ("evidence_id", "map", "mode", "user_brawler", "opponent_brawler",
                 "source_name", "source_url", "retrieved_at", "rationale")
                if kind == "matchup" else
                ("evidence_id", "map", "mode", "brawler_a", "brawler_b",
                 "source_name", "source_url", "retrieved_at", "rationale")
            )
            errors = _base_errors(record, required)
            if isinstance(record, dict):
                evidence_id = record.get("evidence_id")
                if isinstance(evidence_id, str) and evidence_id:
                    if evidence_id in seen_ids:
                        errors.append("duplicate evidence_id across registries")
                    seen_ids.add(evidence_id)
                if record.get("map") not in map_modes:
                    errors.append("map is not in the supplied Ranked map pool")
                elif map_modes[record["map"]] != record.get("mode"):
                    errors.append("map/mode does not match the supplied Ranked map pool")
                if kind == "matchup":
                    a, b = record.get("user_brawler"), record.get("opponent_brawler")
                else:
                    a, b = record.get("brawler_a"), record.get("brawler_b")
                if a not in roster or b not in roster:
                    errors.append("brawler is not in the supplied model roster")
                if a == b:
                    errors.append("self-pair evidence is invalid")
            if errors:
                rejected.append({"kind": kind, "index": index,
                                 "evidence_id": record.get("evidence_id") if isinstance(record, dict) else None,
                                 "errors": errors})
                continue
            item = dict(record)
            if kind == "matchup":
                key = (item["map"], item["mode"], item["user_brawler"], item["opponent_brawler"])
                eligible_matchups[key].append(item)
            else:
                pair = tuple(sorted((item["brawler_a"], item["brawler_b"])))
                key = (item["map"], item["mode"], pair[0] + "|" + pair[1])
                eligible_synergies[key].append(item)

    def groups(source: dict, kind: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        rows, conflicts = [], []
        for key, records in sorted(source.items()):
            values = sorted({record["advantage"] for record in records})
            row = {
                "kind": kind,
                "context": list(key[:2]),
                "pair": list(key[2:]) if kind == "matchup" else key[2],
                "evidence_ids": sorted(record["evidence_id"] for record in records),
                "advantages": values,
                "source_count": len(records),
                "sources": [
                    {field: record[field] for field in ("evidence_id", "source_name", "source_url", "retrieved_at", "rationale", "scope", "confidence", "status")}
                    for record in sorted(records, key=lambda item: item["evidence_id"])
                ],
                "status": "unambiguous" if len(values) == 1 else "conflict",
                "scoring_eligible": False,
                "scoring_blocker": "BrawlFish evidence labels are not calibrated to Astra coefficient units.",
            }
            rows.append(row)
            if len(values) > 1:
                conflicts.append(row)
        return rows, conflicts

    matchup_rows, matchup_conflicts = groups(eligible_matchups, "matchup")
    synergy_rows, synergy_conflicts = groups(eligible_synergies, "synergy")
    return {
        "schema_version": "1.0.0",
        "status": "evidence_manifest_built",
        "eligible_record_counts": {
            "matchup": sum(len(items) for items in eligible_matchups.values()),
            "synergy": sum(len(items) for items in eligible_synergies.values()),
        },
        "rejected_record_count": len(rejected),
        "rejected_records": rejected,
        "matchup_groups": matchup_rows,
        "synergy_groups": synergy_rows,
        "conflicts": matchup_conflicts + synergy_conflicts,
        "astra_coefficients_written": 0,
        "scoring_eligible": False,
        "policy": [
            "No BrawlFish evidence value is converted into an Astra numeric coefficient.",
            "Only active, verified Ranked evidence on an exact current Ranked map/mode is included.",
            "Contradictory values are retained and flagged, never averaged or overwritten.",
            "A calibrated transformation and independent validation are required before scoring import.",
        ],
    }
