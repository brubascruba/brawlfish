import json
import tempfile
import unittest
from pathlib import Path

from engine.python.adapter import (
    ProjectDataError, apply_player_context_to_astra_database, build_player_context,
    canonicalize_brawler, load_project_context, validate_ranked_map_pool,
)


class AdapterTests(unittest.TestCase):
    def test_aliases_and_case_are_normalized(self):
        self.assertEqual(canonicalize_brawler("tik"), "Tick")
        self.assertEqual(canonicalize_brawler("bow"), "Bo")
        self.assertEqual(canonicalize_brawler("JENE"), "Gene")
        self.assertEqual(canonicalize_brawler("thunderfrogs"), "Thunderfrogs")
        self.assertEqual(canonicalize_brawler("Thunder Frogs"), "Thunderfrogs")

    def test_project_profile_normalizes_region_and_names(self):
        db = {"player_profile": {
            "rank": "Legendary", "region": "Europe", "power_level": 11,
            "brawlers": ["colt", "Tik", "Thunderfrogs"],
            "name_aliases": {"tik": "Tick"},
        }}
        player = build_player_context(db)
        self.assertEqual(player.region, "EU")
        self.assertEqual(player.brawlers, ("Colt", "Tick", "Thunderfrogs"))

    def test_duplicate_after_alias_normalization_is_rejected(self):
        db = {"player_profile": {
            "rank": "Legendary", "region": "Europe", "power_level": 11,
            "brawlers": ["Tick", "tik"], "name_aliases": {"tik": "Tick"},
        }}
        with self.assertRaises(ProjectDataError):
            build_player_context(db)

    def test_player_context_is_applied_without_changing_model_coefficients(self):
        player = build_player_context({"player_profile": {
            "rank": "Legendary", "region": "Europe", "power_level": 11,
            "brawlers": ["Tick", "Thunder Frogs"], "name_aliases": {}
        }})
        model = {"patch": "TEST", "brawlers": {
            "Tick": {"strength": 1.25}, "Thunderfrogs": {"strength": -0.5}
        }, "counters": {"Tick|Thunderfrogs": 0.3}}
        adapted = apply_player_context_to_astra_database(model, player)
        self.assertEqual(adapted["player_pool"], ["Tick", "Thunderfrogs"])
        self.assertEqual(adapted["region"], "EU")
        self.assertEqual(adapted["brawlers"], model["brawlers"])
        self.assertEqual(adapted["counters"], model["counters"])

    def test_adapter_rejects_pool_missing_from_model_roster(self):
        player = build_player_context({"player_profile": {
            "rank": "Legendary", "region": "Europe", "power_level": 11,
            "brawlers": ["Thunderfrogs"], "name_aliases": {}
        }})
        with self.assertRaises(ProjectDataError):
            apply_player_context_to_astra_database({"brawlers": {}}, player)

    def test_ranked_map_pool_requires_four_unique_maps(self):
        self.assertEqual(len(validate_ranked_map_pool({"modes": [
            {"mode": "Gem Grab", "maps": ["A", "B", "C", "D"]}
        ]})["Gem Grab"]), 4)
        with self.assertRaises(ProjectDataError):
            validate_ranked_map_pool({"modes": [
                {"mode": "Gem Grab", "maps": ["A", "A", "C", "D"]}
            ]})

    def test_load_project_context_does_not_invent_coefficients(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "brawlfish.json").write_text(json.dumps({"player_profile": {
                "rank": "Legendary", "region": "Europe", "power_level": 11,
                "brawlers": ["Tick"], "name_aliases": {}
            }}), encoding="utf-8")
            (root / "ranked_map_pool_2026-12-20.json").write_text(json.dumps({"modes": [
                {"mode": "Gem Grab", "maps": ["A", "B", "C", "D"]}
            ]}), encoding="utf-8")
            context = load_project_context(root)
            self.assertEqual(context["model_data_status"], "insufficient")
            self.assertIsNone(context.get("score"))
            self.assertGreater(len(context["missing_model_data"]), 0)


if __name__ == "__main__":
    unittest.main()
