"""Command-line interface for the integrated Astra 6.3 search core.

Run from the repository root:
  python -m engine.python.cli context
  python -m engine.python.cli audit --database database.json --json
  python -m engine.python.cli analyze --depth 4 --time 2500
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .adapter import ProjectDataError, apply_full_project_context_to_astra_database, load_project_context
from .audit import audit_database
from .core import BrawlFish, Database, EngineError, Position, VERSION
from .calibration import fit_platt
from .evidence_import import build_evidence_manifest
from .match_import import merge_match_history

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = {
    "search_mode": "hybrid",
    "max_depth": 6,
    "multipv": 5,
    "movetime_ms": 5000,
    "use_personal_pool": True,
    "precision": 2,
}


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise ProjectDataError(f"Cannot read {path}: {error}") from error


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=f"BrawlFish Python Engine {VERSION}")
    root.add_argument(
        "command",
        choices=("context", "init", "audit", "evidence-audit", "import-matches", "validate", "analyze", "ban", "eval", "perft", "policy", "calibrate"),
        nargs="?",
        default="context",
    )
    root.add_argument("--data-dir", type=Path, default=ROOT / "data")
    root.add_argument("--database", type=Path, default=ROOT / "database.json")
    root.add_argument("--position", type=Path, default=ROOT / "position.json")
    root.add_argument("--config", type=Path, default=ROOT / "config.json")
    root.add_argument("--depth", type=int)
    root.add_argument("--time", type=int, dest="movetime_ms")
    root.add_argument("--multipv", type=int)
    root.add_argument("--mode", choices=("hybrid", "optimal", "population"))
    root.add_argument("--all", action="store_true", help="Do not restrict user picks to personal pool")
    root.add_argument("--project-context", action="store_true", help="Merge the BrawlFish profile, Ranked map pool, and meta snapshot into the Astra database")
    root.add_argument("--json", action="store_true")
    root.add_argument("--save", action="store_true", help="Save analyze/ban output next to the position")
    root.add_argument("--calibration-data", type=Path, default=ROOT / "data" / "calibration_dataset.json")
    root.add_argument("--output", type=Path, default=ROOT / "calibration_model.json")
    root.add_argument("--matchup-data", type=Path, default=ROOT / "data" / "matchup_evidence.json")
    root.add_argument("--synergy-data", type=Path, default=ROOT / "data" / "synergy_evidence.json")
    root.add_argument("--evidence-output", type=Path, default=ROOT / "data" / "evidence_import_manifest.json")
    root.add_argument("--match-input", type=Path, default=ROOT / "data" / "incoming_matches.json")
    root.add_argument("--match-history", type=Path, default=ROOT / "data" / "match_history.json")
    return root


def emit(value: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                print(f"{key}: {json.dumps(item, ensure_ascii=False)}")
            else:
                print(f"{key}: {item}")
    else:
        print(value)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)

    if args.command == "context":
        context = load_project_context(args.data_dir)
        player = context["player"]
        result = {
            "engine": "BrawlFish",
            "version": VERSION,
            "rank": player.rank,
            "region": player.region,
            "power_level": player.power_level,
            "player_pool": list(player.brawlers),
            "ranked_modes": {mode: list(maps) for mode, maps in context["ranked_maps"].items()},
            "model_data_status": context["model_data_status"],
            "missing_model_data": context["missing_model_data"],
            "notes": context["notes"],
        }
        emit(result, args.json)
        return 0

    if args.command == "init":
        created = []
        if not args.config.exists():
            write_json(args.config, DEFAULT_CONFIG)
            created.append(str(args.config))
        if not args.position.exists():
            write_json(args.position, {
                "region": "EU", "rank": "Legendary", "patch": None,
                "map": "", "mode": "", "first_pick": "Blue",
                "user_team": "Blue", "user_slot": 1, "bans": [], "picks": [],
            })
            created.append(str(args.position))
        emit({"created": created, "database_required": str(args.database),
              "note": "No model database is generated; add reviewed coefficients explicitly."}, args.json)
        return 0

    if args.command == "calibrate":
        dataset = read_json(args.calibration_data)
        if not isinstance(dataset, dict) or not isinstance(dataset.get("examples"), list):
            raise ProjectDataError("Calibration dataset must contain an examples list.")
        model = fit_platt(dataset["examples"])
        write_json(args.output, model)
        emit({"model": model, "saved_to": str(args.output)}, args.json)
        return 0

    if args.command == "import-matches":
        incoming_data = read_json(args.match_input)
        if isinstance(incoming_data, dict):
            incoming = incoming_data.get("matches")
        else:
            incoming = incoming_data
        if not isinstance(incoming, list):
            raise ProjectDataError("Match input must be an array or an object containing a matches array.")

        existing = read_json(args.match_history) if args.match_history.exists() else {"matches": []}
        project_context = load_project_context(args.data_dir)
        merged = merge_match_history(
            existing,
            incoming,
            {mode: list(names) for mode, names in project_context["ranked_maps"].items()},
            list(project_context["player"].brawlers),
        )
        imported_count = len(merged["matches"]) - len(existing["matches"])
        write_json(args.match_history, merged)
        emit({
            "status": "imported",
            "imported_count": imported_count,
            "total_count": len(merged["matches"]),
            "history_file": str(args.match_history),
        }, args.json)
        return 0

    db_data = read_json(args.database)
    if args.command == "evidence-audit":
        matchup_data = read_json(args.matchup_data)
        synergy_data = read_json(args.synergy_data)
        if not isinstance(matchup_data, dict) or not isinstance(matchup_data.get("records"), list):
            raise ProjectDataError("Matchup evidence file must contain a records array.")
        if not isinstance(synergy_data, dict) or not isinstance(synergy_data.get("records"), list):
            raise ProjectDataError("Synergy evidence file must contain a records array.")
        project_context = load_project_context(args.data_dir)
        roster = list(db_data.get("brawlers", {})) if isinstance(db_data, dict) and isinstance(db_data.get("brawlers"), dict) else []
        manifest = build_evidence_manifest(
            matchup_data["records"], synergy_data["records"], roster,
            {mode: list(names) for mode, names in project_context["ranked_maps"].items()},
        )
        write_json(args.evidence_output, manifest)
        emit({**manifest, "saved_to": str(args.evidence_output)}, args.json)
        return 0
    if args.project_context:
        project_context = load_project_context(args.data_dir)
        db_data = apply_full_project_context_to_astra_database(db_data, project_context)

    # Audit is deliberately read-only and can inspect incomplete model tables
    # without constructing Database, which correctly rejects missing strengths.
    if args.command == "audit":
        emit(audit_database(db_data), args.json)
        return 0

    config = dict(DEFAULT_CONFIG)
    if args.config.exists():
        loaded_config = read_json(args.config)
        if not isinstance(loaded_config, dict):
            raise ProjectDataError("Config must be a JSON object.")
        config.update(loaded_config)
    if args.depth is not None:
        config["max_depth"] = args.depth
    if args.movetime_ms is not None:
        config["movetime_ms"] = args.movetime_ms
    if args.multipv is not None:
        config["multipv"] = args.multipv
    if args.mode is not None:
        config["search_mode"] = args.mode
    if args.all:
        config["use_personal_pool"] = False

    db = Database(db_data)
    if args.command == "validate":
        result = {
            "status": "valid",
            "patch": db.patch,
            "region": db.region,
            "rank": db.rank,
            "brawlers": len(db.roster),
            "player_pool": len(db.pool),
            "maps": len(db.maps),
            "modes": len(db.modes),
            "counters": len(db.counters),
            "synergies": len(db.synergies),
            "triples": len(db.triples),
            "project_context_attached": bool(db.data.get("project_context")),
            "ranked_map_count": len(db.data.get("project_context", {}).get("ranked_maps", {})),
        }
        emit(result, args.json)
        return 0

    position = Position(db, read_json(args.position))
    engine = BrawlFish(db, position, config)

    if args.command == "eval":
        emit({"score": engine.static(position.picks), "model_probability": None}, args.json)
        return 0
    if args.command == "perft":
        depth = args.depth if args.depth is not None else 3
        emit({"nodes": engine.perft(position.picks, depth)}, args.json)
        return 0
    if args.command == "policy":
        source, distribution = engine.policy(position.picks)
        emit({"source": source, "distribution": [
            {"brawler": name, "probability": probability}
            for name, probability in distribution
        ]}, args.json)
        return 0

    result = engine.analyze_bans() if args.command == "ban" else engine.analyze()
    if args.save:
        output = args.position.with_name("analysis.json")
        write_json(output, result)
        result = {**result, "saved_to": str(output)}
    emit(result, args.json)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EngineError, ProjectDataError, OSError, ValueError, TypeError, KeyError) as error:
        print(f"BRAWLFISH ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
