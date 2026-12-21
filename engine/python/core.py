"""BrawlFish 1.0.1 search core, integrated with the project adapter.

Python 3.10+, standard library only. Coefficients are supplied by an explicit
Astra-format database; this module never manufactures model data.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from typing import Any

INF = float("inf")
VERSION = "1.0.1"


class EngineError(Exception):
    pass


class MissingData(EngineError):
    pass


class SearchTimeout(Exception):
    pass


def number(value: Any) -> float:
    if isinstance(value, bool) or value is None:
        raise MissingData("Invalid numerical coefficient")
    result = float(value)
    if not math.isfinite(result):
        raise EngineError("Non-finite coefficient")
    return result


def pair(a: str, b: str) -> str:
    return "|".join(sorted((a, b)))


def triple(a: str, b: str, c: str) -> str:
    return "|".join(sorted((a, b, c)))


@dataclass(frozen=True, slots=True)
class Result:
    score: float
    pv: tuple[str, ...] = ()
    variance: float = 0.0


class Database:
    def __init__(self, data: dict[str, Any]):
        if not isinstance(data, dict):
            raise EngineError("Database must be an object")
        self.data = data
        self.patch = data.get("patch")
        self.region = data.get("region", "EU")
        self.rank = data.get("rank", "Legendary")
        self.brawlers = data.get("brawlers", {})
        self.maps = data.get("maps", {})
        self.modes = data.get("modes", {})
        self.counters = data.get("counters", {})
        self.synergies = data.get("synergies", {})
        self.triples = data.get("triples", {})
        self.interactions = data.get("mechanic_interactions", {})
        self.policy = data.get("policy", {})
        raw_pool = data.get("player_pool", [])
        if not isinstance(raw_pool, list) or any(not isinstance(x, str) or not x for x in raw_pool):
            raise EngineError("player_pool must be a list of non-empty brawler names")
        if len(raw_pool) != len(set(raw_pool)):
            raise EngineError("Duplicate player_pool entries")
        self.pool = frozenset(raw_pool)
        if not isinstance(self.brawlers, dict):
            raise EngineError("brawlers must be an object")
        self.roster = tuple(sorted(self.brawlers))
        self.validate()

    def validate(self) -> None:
        if not isinstance(self.patch, str) or not self.patch.strip():
            raise MissingData("Database patch is not specified")
        if not isinstance(self.brawlers, dict) or len(self.roster) < 6:
            raise MissingData("Database requires at least 6 brawlers")
        for name, item in self.brawlers.items():
            if not isinstance(name, str) or not name or "|" in name:
                raise EngineError(f"Invalid brawler name: {name}")
            if not isinstance(item, dict) or "strength" not in item:
                raise MissingData(f"Missing strength: {name}")
            number(item["strength"])
            mechanics = item.get("mechanics", [])
            if not isinstance(mechanics, list) or any(not isinstance(x, str) or not x for x in mechanics):
                raise EngineError(f"Invalid mechanics list: {name}")
        for attr in ("maps", "modes", "policy"):
            if not isinstance(getattr(self, attr), dict):
                raise EngineError(f"{attr} must be an object")
        for name, item in self.maps.items():
            if not isinstance(item, dict):
                raise EngineError(f"Invalid map record: {name}")
        for name, item in self.modes.items():
            if not isinstance(item, dict):
                raise EngineError(f"Invalid mode record: {name}")
        for table_name in ("counters", "synergies", "triples", "interactions"):
            table = getattr(self, table_name)
            if not isinstance(table, dict):
                raise EngineError(f"{table_name} must be an object")
            for key, value in table.items():
                if not isinstance(key, str):
                    raise EngineError(f"Invalid {table_name} key")
                number(value)
        for table_name, size in (("counters", 2), ("synergies", 2), ("triples", 3)):
            for key in getattr(self, table_name):
                names = key.split("|")
                if len(names) != size or len(set(names)) != size:
                    raise EngineError(f"Invalid interaction key: {key}")
                if not set(names) <= set(self.roster):
                    raise MissingData(f"Unknown brawler in: {key}")
                if table_name != "counters" and key != "|".join(sorted(names)):
                    raise EngineError(f"Key must be sorted: {key}")
        for key in self.interactions:
            mechanics = key.split("|")
            if len(mechanics) != 2 or any(not item for item in mechanics):
                raise EngineError(f"Invalid mechanic interaction key: {key}")
        if not isinstance(self.pool, frozenset) or any(not isinstance(x, str) for x in self.pool):
            raise EngineError("Invalid player pool")
        for section in ("positions", "maps", "modes", "global"):
            if not isinstance(self.policy.get(section, {}), dict):
                raise EngineError(f"policy.{section} must be an object")


class Position:
    ORDER = ("Blue", "Red", "Red", "Blue", "Blue", "Red")

    def __init__(self, db: Database, data: dict[str, Any]):
        if not isinstance(data, dict):
            raise EngineError("Position must be an object")
        self.db = db
        self.data = data
        self.map = data.get("map")
        self.mode = data.get("mode")
        self.first = data.get("first_pick", "Blue")
        self.user = data.get("user_team", "Blue")
        slot = data.get("user_slot", 1)
        if isinstance(slot, bool):
            raise EngineError("Invalid user slot")
        try:
            self.slot = int(slot)
        except (TypeError, ValueError) as error:
            raise EngineError("Invalid user slot") from error
        self.order = self.ORDER if self.first == "Blue" else ("Red", "Blue", "Blue", "Red", "Red", "Blue")
        raw_picks = data.get("picks", [])
        raw_bans = data.get("bans", [])
        if not isinstance(raw_picks, list) or any(not isinstance(x, str) or not x for x in raw_picks):
            raise EngineError("picks must be a list of non-empty brawler names")
        if not isinstance(raw_bans, list) or any(not isinstance(x, str) or not x for x in raw_bans):
            raise EngineError("bans must be a list of non-empty brawler names")
        self.picks = tuple(raw_picks)
        if len(raw_bans) != len(set(raw_bans)):
            raise EngineError("Duplicate ban")
        self.bans = frozenset(raw_bans)
        self.validate()

    def validate(self) -> None:
        if self.first not in ("Blue", "Red") or self.user not in ("Blue", "Red"):
            raise EngineError("Invalid team")
        if self.map not in self.db.maps:
            raise MissingData(f"Unknown map: {self.map}")
        if self.mode not in self.db.modes:
            raise MissingData(f"Unknown mode: {self.mode}")
        map_mode = self.db.maps[self.map].get("mode")
        if map_mode and map_mode != self.mode:
            raise EngineError("Map/mode mismatch")
        if self.data.get("region", self.db.region) != self.db.region:
            raise EngineError("Region mismatch")
        if self.data.get("rank", self.db.rank) != self.db.rank:
            raise EngineError("Rank mismatch")
        if self.data.get("patch", self.db.patch) != self.db.patch:
            raise EngineError("Patch mismatch")
        if not 1 <= self.slot <= 6 or self.order[self.slot - 1] != self.user:
            raise EngineError("User slot/team mismatch")
        if len(self.picks) > 6:
            raise EngineError("Invalid picks")
        if any(not isinstance(x, str) for x in (*self.picks, *self.bans)):
            raise EngineError("Bans and picks must be brawler names")
        if len(set(self.picks)) != len(self.picks):
            raise EngineError("Duplicate pick")
        if self.bans.intersection(self.picks):
            raise EngineError("Banned brawler selected")
        used = set(self.bans).union(self.picks)
        unknown = used - set(self.db.roster)
        if unknown:
            raise MissingData(f"Unknown brawlers: {sorted(unknown)}")
        if len(self.db.roster) - len(self.bans) < 6:
            raise EngineError("Not enough available brawlers")


class BrawlFish:
    def __init__(self, db: Database, position: Position, config: dict[str, Any]):
        self.db, self.pos, self.cfg = db, position, config
        self.mode = config.get("search_mode", "hybrid")
        self.depth = int(config.get("max_depth", 6))
        self.multipv = int(config.get("multipv", 5))
        self.movetime = int(config.get("movetime_ms", 5000))
        self.use_pool = bool(config.get("use_personal_pool", True))
        if self.mode not in ("hybrid", "optimal", "population"):
            raise EngineError("Invalid search mode")
        if min(self.depth, self.multipv, self.movetime) < 1:
            raise EngineError("Invalid configuration")
        if self.use_pool:
            if not db.pool:
                raise MissingData("Personal pool is empty")
            unknown = db.pool - set(db.roster)
            if unknown:
                raise MissingData(f"Unknown pool entries: {sorted(unknown)}")
            if len(position.picks) >= position.slot and position.picks[position.slot - 1] not in db.pool:
                raise EngineError("User pick outside personal pool")
        self.nodes = self.cutoffs = self.tt_hits = 0
        self.deadline = INF
        self.tt: dict[tuple, tuple[str, Result]] = {}
        self.map_data = db.maps[position.map]
        self.mode_data = db.modes[position.mode]

    def check_time(self) -> None:
        if time.monotonic() >= self.deadline:
            raise SearchTimeout()

    def visit(self) -> None:
        self.check_time()
        self.nodes += 1

    def actor(self, picks: tuple[str, ...]) -> str:
        return self.pos.order[len(picks)]

    def user_turn(self, picks: tuple[str, ...]) -> bool:
        return len(picks) + 1 == self.pos.slot

    def teams(self, picks: tuple[str, ...]) -> tuple[tuple[str, ...], tuple[str, ...]]:
        allies, enemies = [], []
        for i, name in enumerate(picks):
            (allies if self.pos.order[i] == self.pos.user else enemies).append(name)
        return tuple(sorted(allies)), tuple(sorted(enemies))

    @lru_cache(maxsize=100000)
    def legal(self, picks: tuple[str, ...]) -> tuple[str, ...]:
        if len(picks) >= 6:
            return ()
        occupied = self.pos.bans.union(picks)
        moves = tuple(x for x in self.db.roster if x not in occupied)
        if self.use_pool and self.user_turn(picks):
            moves = tuple(x for x in moves if x in self.db.pool)
        return moves

    def ordered_moves(self, picks: tuple[str, ...], preferred: str | None = None) -> tuple[str, ...]:
        maximizing = self.actor(picks) == self.pos.user
        candidates = [(move, self.static(picks + (move,))) for move in self.legal(picks)]
        if not candidates:
            raise MissingData("No legal continuation")
        candidates.sort(key=lambda item: (item[0] != preferred, -item[1] if maximizing else item[1], item[0]))
        return tuple(move for move, _ in candidates)

    @lru_cache(maxsize=4096)
    def individual(self, name: str) -> float:
        brawler = self.db.brawlers[name]
        value = number(brawler["strength"])
        value += number(self.map_data.get("brawler_modifiers", {}).get(name, 0))
        value += number(self.mode_data.get("brawler_modifiers", {}).get(name, 0))
        geometry = self.map_data.get("geometry", {})
        affinity = brawler.get("geometry_affinity", {})
        for feature, coefficient in affinity.items():
            if feature not in geometry:
                raise MissingData(f"Missing geometry feature: {feature}")
            value += number(coefficient) * number(geometry[feature])
        return value

    @lru_cache(maxsize=100000)
    def team_value(self, team: tuple[str, ...]) -> float:
        value = sum(self.individual(name) for name in team)
        for a, b in combinations(team, 2):
            key = pair(a, b)
            value += number(self.db.synergies.get(key, 0))
            value += number(self.map_data.get("synergies", {}).get(key, 0))
            value += number(self.mode_data.get("synergies", {}).get(key, 0))
        if len(team) == 3:
            key = triple(*team)
            value += number(self.db.triples.get(key, 0))
            value += number(self.map_data.get("triples", {}).get(key, 0))
        return value

    def directed_matchup(self, a: str, b: str) -> float:
        key = f"{a}|{b}"
        value = number(self.db.counters.get(key, 0))
        value += number(self.map_data.get("counters", {}).get(key, 0))
        value += number(self.mode_data.get("counters", {}).get(key, 0))
        first = self.db.brawlers[a].get("mechanics", [])
        second = self.db.brawlers[b].get("mechanics", [])
        for ma in sorted(set(first)):
            for mb in sorted(set(second)):
                value += number(self.db.interactions.get(f"{ma}|{mb}", 0))
        return value

    @lru_cache(maxsize=50000)
    def matchup(self, a: str, b: str) -> float:
        return self.directed_matchup(a, b) - self.directed_matchup(b, a)

    @lru_cache(maxsize=200000)
    def evaluate(self, allies: tuple[str, ...], enemies: tuple[str, ...]) -> float:
        self.check_time()
        value = self.team_value(allies) - self.team_value(enemies)
        for ally in allies:
            for enemy in enemies:
                value += self.matchup(ally, enemy)
        return 20.0 / (1.0 + math.exp(-value)) - 10.0 if abs(value) < 700 else (10.0 if value > 0 else -10.0)

    def static(self, picks: tuple[str, ...]) -> float:
        return self.evaluate(*self.teams(picks))

    def policy_key(self, picks: tuple[str, ...]) -> str:
        return json.dumps({"map": self.pos.map, "mode": self.pos.mode, "first": self.pos.first, "bans": sorted(self.pos.bans), "picks": list(picks)}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    @lru_cache(maxsize=100000)
    def policy(self, picks: tuple[str, ...]) -> tuple[str, tuple[tuple[str, float], ...]]:
        self.check_time()
        moves = self.legal(picks)
        slot = str(len(picks) + 1)
        if not moves:
            raise MissingData("No moves for policy calculation")
        policy = self.db.policy
        levels = (
            ("position", policy.get("positions", {}).get(self.policy_key(picks))),
            ("map", policy.get("maps", {}).get(self.pos.map, {}).get(slot)),
            ("mode", policy.get("modes", {}).get(self.pos.mode, {}).get(slot)),
            ("global", policy.get("global", {}).get(slot)),
        )
        for source, distribution in levels:
            if not isinstance(distribution, dict) or not distribution:
                continue
            weighted = []
            for move in moves:
                weight = number(distribution.get(move, 0))
                if weight < 0:
                    raise EngineError("Negative policy weight")
                if weight > 0:
                    weighted.append((move, weight))
            total = sum(weight for _, weight in weighted)
            if total:
                return source, tuple((move, weight / total) for move, weight in sorted(weighted, key=lambda x: (-x[1], x[0])))
        raise MissingData(f"No human statistics for pick {slot}")

    def optimal(self, picks: tuple[str, ...], depth: int, alpha: float = -INF, beta: float = INF) -> Result:
        self.visit()
        if depth == 0 or len(picks) == 6:
            return Result(self.static(picks))
        key = (picks, depth)
        original_alpha, original_beta = alpha, beta
        preferred = None
        entry = self.tt.get(key)
        if entry:
            self.tt_hits += 1
            bound, result = entry
            if result.pv:
                preferred = result.pv[0]
            if bound == "EXACT":
                return result
            if bound == "LOWER":
                alpha = max(alpha, result.score)
            elif bound == "UPPER":
                beta = min(beta, result.score)
            if alpha >= beta:
                return result
        maximizing = self.actor(picks) == self.pos.user
        best_score = -INF if maximizing else INF
        best_pv: tuple[str, ...] = ()
        for move in self.ordered_moves(picks, preferred):
            child = self.optimal(picks + (move,), depth - 1, alpha, beta)
            improves = child.score > best_score if maximizing else child.score < best_score
            if improves:
                best_score, best_pv = child.score, (move,) + child.pv
            if maximizing:
                alpha = max(alpha, best_score)
            else:
                beta = min(beta, best_score)
            if alpha >= beta:
                self.cutoffs += 1
                break
        result = Result(best_score, best_pv)
        bound = "UPPER" if best_score <= original_alpha else "LOWER" if best_score >= original_beta else "EXACT"
        if len(self.tt) < 200000:
            self.tt[key] = (bound, result)
        return result

    @lru_cache(maxsize=200000)
    def population(self, picks: tuple[str, ...], depth: int) -> Result:
        self.visit()
        if depth == 0 or len(picks) == 6:
            return Result(self.static(picks))
        if self.user_turn(picks):
            best = None
            for move in self.legal(picks):
                child = self.population(picks + (move,), depth - 1)
                if best is None or child.score > best.score:
                    best = Result(child.score, (move,) + child.pv, child.variance)
            if best is None:
                raise MissingData("No legal personal pick")
            return best
        _, distribution = self.policy(picks)
        mean = second = 0.0
        representative = ()
        for move, probability in distribution:
            child = self.population(picks + (move,), depth - 1)
            mean += probability * child.score
            second += probability * (child.variance + child.score ** 2)
            if not representative:
                representative = (move,) + child.pv
        return Result(mean, representative, max(0.0, second - mean ** 2))

    def root_search(self, depth: int) -> list[dict[str, Any]]:
        lines = []
        for move in self.ordered_moves(self.pos.picks):
            self.check_time()
            child = self.pos.picks + (move,)
            static = self.static(child)
            opt = self.optimal(child, depth - 1) if self.mode in ("optimal", "hybrid") else None
            pop = self.population(child, depth - 1) if self.mode in ("population", "hybrid") else None
            primary = pop if pop is not None else opt
            assert primary is not None
            lines.append({"move": move, "score": primary.score, "static": static,
                          "population": pop.score if pop else None, "optimal": opt.score if opt else None,
                          "volatility": math.sqrt(pop.variance) if pop else None,
                          "pop_pv": [move, *pop.pv] if pop else [], "opt_pv": [move, *opt.pv] if opt else []})
        lines.sort(key=lambda x: (-x["score"], -(x["optimal"] if x["optimal"] is not None else -INF), x["move"]))
        return lines[:self.multipv]

    def analyze(self) -> dict[str, Any]:
        picks = self.pos.picks
        if len(picks) == 6:
            return {"version": VERSION, "patch": self.db.patch, "status": "terminal", "score": self.static(picks), "model_probability": None}
        if not self.user_turn(picks):
            raise EngineError("Current pick is not the user's slot")
        start = time.monotonic()
        self.deadline = start + self.movetime / 1000
        remaining, completed, lines = 6 - len(picks), 0, []
        status, message = "complete", None
        try:
            for depth in range(1, min(self.depth, remaining) + 1):
                candidate = self.root_search(depth)
                self.check_time()
                completed, lines = depth, candidate
        except SearchTimeout:
            status = "timeout"
        except MissingData as error:
            status, message = "missing_data", str(error)
        finally:
            self.deadline = INF
        elapsed = time.monotonic() - start
        full_depth = completed == remaining
        return {"engine": "BrawlFish", "version": VERSION, "patch": self.db.patch,
                "region": self.db.region, "rank": self.db.rank, "map": self.pos.map, "mode": self.pos.mode,
                "status": status, "message": message, "search_mode": self.mode, "depth": completed,
                "remaining": remaining, "full_depth": full_depth, "nodes": self.nodes, "cutoffs": self.cutoffs,
                "tt_hits": self.tt_hits, "time_ms": round(elapsed * 1000, 2),
                "nps": round(self.nodes / max(elapsed, 1e-6)), "bestmove": lines[0]["move"] if lines else None,
                "lines": lines, "model_probability": None}

    def analyze_bans(self) -> dict[str, Any]:
        if self.pos.picks:
            raise EngineError("Ban search requires an empty pick list")
        if len(self.pos.bans) >= 6 or len(self.db.roster) - len(self.pos.bans) < 7:
            raise EngineError("Ban phase completed or insufficient roster")
        start, deadline = time.monotonic(), time.monotonic() + self.movetime / 1000
        workers = []
        for candidate in self.db.roster:
            if candidate in self.pos.bans:
                continue
            data = dict(self.pos.data)
            data["bans"] = list(self.pos.bans) + [candidate]
            worker = BrawlFish(self.db, Position(self.db, data), self.cfg)
            worker.deadline = deadline
            workers.append((candidate, worker))
        lines, completed, status, message = [], 0, "complete", None
        try:
            for depth in range(1, min(self.depth, 6) + 1):
                current = []
                for candidate, worker in workers:
                    worker.check_time()
                    pop = worker.population((), depth) if self.mode in ("population", "hybrid") else None
                    opt = worker.optimal((), depth) if self.mode in ("optimal", "hybrid") else None
                    primary = pop if pop is not None else opt
                    assert primary is not None
                    current.append({"move": candidate, "score": primary.score,
                                    "population": pop.score if pop else None, "optimal": opt.score if opt else None,
                                    "pop_pv": list(pop.pv) if pop else [], "opt_pv": list(opt.pv) if opt else []})
                if time.monotonic() >= deadline:
                    raise SearchTimeout()
                current.sort(key=lambda x: (-x["score"], x["move"]))
                lines, completed = current[:self.multipv], depth
        except SearchTimeout:
            status = "timeout"
        except MissingData as error:
            status, message = "missing_data", str(error)
        return {"version": VERSION, "analysis": "single_ban", "status": status, "message": message,
                "depth": completed, "remaining": 6, "full_depth": completed == 6,
                "nodes": sum(worker.nodes for _, worker in workers),
                "time_ms": round((time.monotonic() - start) * 1000, 2),
                "bestban": lines[0]["move"] if lines else None, "lines": lines}

    def perft(self, picks: tuple[str, ...], depth: int) -> int:
        if depth < 0:
            raise EngineError("Invalid perft depth")
        if depth == 0:
            return 1
        if len(picks) == 6:
            return 0
        return sum(self.perft(picks + (move,), depth - 1) for move in self.legal(picks))
