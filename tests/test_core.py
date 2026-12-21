import unittest
from unittest.mock import patch

from engine.python.core import BrawlFish, Database, EngineError, MissingData, Position, SearchTimeout

NAMES = [f"B{i}" for i in range(8)]


def fixture(policy=True):
    brawlers = {name: {"strength": (i - 3.5) * 0.1, "mechanics": []} for i, name in enumerate(NAMES)}
    data = {
        "patch": "TEST",
        "region": "EU",
        "rank": "Legendary",
        "brawlers": brawlers,
        "player_pool": NAMES[:4],
        "maps": {"Map": {"mode": "Mode"}},
        "modes": {"Mode": {}},
        "counters": {"B0|B1": 0.2},
        "synergies": {"B0|B2": 0.1},
        "triples": {},
        "mechanic_interactions": {},
        "policy": {"global": {str(i): {name: 1 for name in NAMES} for i in range(1, 7)}} if policy else {},
    }
    return Database(data)


def position(db, **overrides):
    data = {
        "map": "Map", "mode": "Mode", "first_pick": "Blue",
        "user_team": "Blue", "user_slot": 1, "bans": [], "picks": [],
    }
    data.update(overrides)
    return Position(db, data)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.db = fixture()
        self.pos = position(self.db)
        self.cfg = {"search_mode": "hybrid", "max_depth": 2, "multipv": 3,
                    "movetime_ms": 5000, "use_personal_pool": True}

    def test_pick_order_and_red_first(self):
        self.assertEqual(self.pos.order, ("Blue", "Red", "Red", "Blue", "Blue", "Red"))
        red = position(self.db, first_pick="Red", user_team="Red", user_slot=1)
        self.assertEqual(red.order[0], "Red")
        with self.assertRaises(EngineError):
            position(self.db, first_pick="Red", user_team="Blue", user_slot=1)

    def test_duplicate_bans_are_rejected_before_set_conversion(self):
        with self.assertRaises(EngineError):
            position(self.db, bans=["B0", "B0"])

    def test_duplicate_picks_and_banned_pick_rejected(self):
        with self.assertRaises(EngineError):
            position(self.db, picks=["B0", "B0"])
        with self.assertRaises(EngineError):
            position(self.db, bans=["B0"], picks=["B0"])

    def test_map_mode_and_unknown_brawler_validation(self):
        with self.assertRaises(EngineError):
            position(self.db, mode="Other")
        with self.assertRaises(MissingData):
            position(self.db, picks=["NotInRoster"])

    def test_historical_user_pick_outside_pool_requires_explicit_all_mode(self):
        pos = position(self.db, picks=["B7"])
        with self.assertRaises(EngineError):
            BrawlFish(self.db, pos, self.cfg)
        cfg = dict(self.cfg, use_personal_pool=False)
        self.assertIsInstance(BrawlFish(self.db, pos, cfg), BrawlFish)

    def test_malformed_mechanic_interaction_key_is_rejected(self):
        data = {
            "patch": "TEST", "brawlers": {x: {"strength": 0} for x in NAMES},
            "maps": {"Map": {}}, "modes": {"Mode": {}},
            "mechanic_interactions": {"dash": 0.4},
        }
        with self.assertRaises(EngineError):
            Database(data)

    def test_duplicate_personal_pool_rejected(self):
        data = {
            "patch": "TEST", "brawlers": {x: {"strength": 0} for x in NAMES},
            "player_pool": ["B0", "B0"], "maps": {"Map": {}}, "modes": {"Mode": {}},
        }
        with self.assertRaises(EngineError):
            Database(data)

    def test_personal_pool_filters_only_user_turn(self):
        engine = BrawlFish(self.db, self.pos, self.cfg)
        self.assertEqual(set(engine.legal(())), set(NAMES[:4]))
        self.assertEqual(set(engine.legal(("B0",))), set(NAMES[1:]))

    def test_non_user_first_pick_does_not_apply_personal_pool_filter(self):
        red_pos = position(self.db, user_team="Red", user_slot=2)
        engine = BrawlFish(self.db, red_pos, self.cfg)
        self.assertEqual(set(engine.legal(())), set(NAMES))
        self.assertEqual(set(engine.legal(("B0",))), set(NAMES[:4]) - {"B0"})
        with self.assertRaises(EngineError):
            engine.analyze()

    def test_alpha_beta_matches_exhaustive_minimax_at_depth_two(self):
        engine = BrawlFish(self.db, self.pos, self.cfg)

        def brute(picks, depth):
            if depth == 0 or len(picks) == 6:
                return engine.static(picks)
            scores = [brute(picks + (move,), depth - 1) for move in engine.legal(picks)]
            return max(scores) if engine.actor(picks) == self.pos.user else min(scores)

        self.assertAlmostEqual(engine.optimal((), 2).score, brute((), 2))

    def test_evaluation_is_antisymmetric_when_user_team_is_swapped(self):
        picks = ("B0", "B1", "B2", "B3", "B4", "B5")
        blue_engine = BrawlFish(
            self.db, position(self.db, user_team="Blue", user_slot=1),
            dict(self.cfg, use_personal_pool=False)
        )
        red_engine = BrawlFish(
            self.db, position(self.db, user_team="Red", user_slot=2),
            dict(self.cfg, use_personal_pool=False)
        )
        self.assertAlmostEqual(blue_engine.static(picks), -red_engine.static(picks), places=10)

    def test_policy_is_normalized_and_uses_available_moves(self):
        engine = BrawlFish(self.db, self.pos, self.cfg)
        source, distribution = engine.policy(("B0",))
        self.assertEqual(source, "global")
        self.assertAlmostEqual(sum(p for _, p in distribution), 1.0)
        self.assertEqual({name for name, _ in distribution}, set(NAMES[1:]))

    def test_search_and_multipv(self):
        engine = BrawlFish(self.db, self.pos, self.cfg)
        result = engine.analyze()
        self.assertIn(result["status"], ("complete", "timeout", "missing_data"))
        if result["status"] == "complete":
            self.assertEqual(len(result["lines"]), 3)
            self.assertIsNone(result["model_probability"])

    def test_perft(self):
        cfg = dict(self.cfg, use_personal_pool=False)
        engine = BrawlFish(self.db, self.pos, cfg)
        self.assertEqual(engine.perft((), 0), 1)
        self.assertEqual(engine.perft((), 1), 8)
        self.assertEqual(engine.perft((), 2), 56)

    def test_terminal_score_has_no_uncalibrated_probability(self):
        cfg = dict(self.cfg, use_personal_pool=False)
        pos = position(self.db, picks=["B0", "B1", "B2", "B3", "B4", "B5"])
        result = BrawlFish(self.db, pos, cfg).analyze()
        self.assertEqual(result["status"], "terminal")
        self.assertIsNone(result["model_probability"])

    def test_iterative_deepening_returns_timeout_without_fake_completed_depth(self):
        engine = BrawlFish(self.db, self.pos, self.cfg)
        with patch.object(engine, "root_search", side_effect=SearchTimeout):
            result = engine.analyze()
        self.assertEqual(result["status"], "timeout")
        self.assertEqual(result["depth"], 0)
        self.assertFalse(result["full_depth"])
        self.assertEqual(result["lines"], [])

    def test_single_ban_search_returns_ranked_candidates(self):
        cfg = dict(self.cfg, max_depth=1, movetime_ms=5000)
        engine = BrawlFish(self.db, self.pos, cfg)
        result = engine.analyze_bans()
        self.assertEqual(result["analysis"], "single_ban")
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["depth"], 1)
        self.assertEqual(len(result["lines"]), 3)
        self.assertIsNotNone(result["bestban"])

    def test_ban_analysis_rejects_nonempty_pick_list(self):
        pos = position(self.db, picks=["B0"])
        with self.assertRaises(EngineError):
            BrawlFish(self.db, pos, self.cfg).analyze_bans()


if __name__ == "__main__":
    unittest.main()
