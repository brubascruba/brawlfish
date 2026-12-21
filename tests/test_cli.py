import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from engine.python.cli import main


class CliTests(unittest.TestCase):
    def test_init_creates_config_and_position_but_not_fake_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.json"
            position = root / "position.json"
            database = root / "database.json"
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([
                    "init", "--config", str(config),
                    "--position", str(position),
                    "--database", str(database), "--json"
                ])
            self.assertEqual(code, 0)
            self.assertTrue(config.exists())
            self.assertTrue(position.exists())
            self.assertFalse(database.exists())
            self.assertIn("database_required", output.getvalue())

    def test_calibrate_rejects_empty_dataset_without_model_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset = root / "calibration.json"
            output = root / "model.json"
            dataset.write_text(json.dumps({"examples": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                main([
                    "calibrate", "--calibration-data", str(dataset),
                    "--output", str(output), "--json"
                ])
            self.assertFalse(output.exists())

    def test_project_context_loads_into_astra_and_runs_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "database.json"
            position = root / "position.json"
            names = [
                "Chester", "Thunderfrogs", "Colt", "Najia", "Meeple", "Frank",
                "Stu", "Bull", "Gus", "Gene", "Lumi", "Tick", "Dynamike",
                "Mico", "Bo", "Pierce", "Leon", "Otis", "Janet", "Edgar", "Draco"
            ]
            roster = {name: {"strength": 0.0, "mechanics": []} for name in names}
            database.write_text(json.dumps({
                "patch": "TEST", "brawlers": roster, "maps": {}, "modes": {},
                "counters": {}, "synergies": {}, "triples": {},
                "mechanic_interactions": {}, "policy": {},
            }), encoding="utf-8")
            position.write_text(json.dumps({
                "map": "Gem Fort", "mode": "Gem Grab", "first_pick": "Blue",
                "user_team": "Blue", "user_slot": 1, "bans": [], "picks": []
            }), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([
                    "analyze", "--database", str(database), "--position", str(position),
                    "--project-context", "--mode", "optimal", "--depth", "1",
                    "--time", "2000", "--json"
                ])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result["status"], "complete")
            self.assertEqual(result["region"], "EU")
            self.assertEqual(result["rank"], "Legendary")
            self.assertEqual(result["map"], "Gem Fort")
            self.assertEqual(result["mode"], "Gem Grab")
            self.assertIsNone(result["model_probability"])

    def test_evidence_audit_writes_non_scoring_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            (data_dir / "brawlfish.json").write_text(json.dumps({
                "player_profile": {
                    "rank": "Legendary", "region": "Europe", "power_level": 11,
                    "brawlers": ["Tick"], "name_aliases": {}
                }
            }), encoding="utf-8")
            (data_dir / "ranked_map_pool_2026-12-20.json").write_text(json.dumps({
                "modes": [{"mode": "Gem Grab", "maps": ["Gem Fort", "A", "B", "C"]}]
            }), encoding="utf-8")
            (data_dir / "meta_snapshot_2026-12-20.json").write_text(json.dumps({
                "snapshot_date": "2026-12-20", "source": {"name": "fixture"},
                "user_pool_ranked_results": [], "policy": {}
            }), encoding="utf-8")
            matchup = root / "matchups.json"
            synergy = root / "synergies.json"
            database = root / "database.json"
            output_path = root / "manifest.json"
            matchup.write_text(json.dumps({"records": [{
                "evidence_id": "m1", "map": "Gem Fort", "mode": "Gem Grab",
                "user_brawler": "Tick", "opponent_brawler": "Bo", "advantage": 1,
                "status": "active", "scope": "ranked", "confidence": "verified",
                "source_name": "fixture", "source_url": "https://example.org/a",
                "retrieved_at": "2026-12-20T12:00:00Z", "rationale": "fixture"
            }]}), encoding="utf-8")
            synergy.write_text(json.dumps({"records": []}), encoding="utf-8")
            database.write_text(json.dumps({
                "brawlers": {"Tick": {"strength": 0}, "Bo": {"strength": 0},
                             "Gene": {"strength": 0}, "Colt": {"strength": 0},
                             "Gus": {"strength": 0}, "Frank": {"strength": 0}}
            }), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([
                    "evidence-audit", "--database", str(database),
                    "--data-dir", str(data_dir), "--matchup-data", str(matchup),
                    "--synergy-data", str(synergy), "--evidence-output", str(output_path),
                    "--json"
                ])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result["eligible_record_counts"]["matchup"], 1)
            self.assertEqual(result["astra_coefficients_written"], 0)
            self.assertFalse(result["scoring_eligible"])
            self.assertTrue(output_path.exists())


    def test_import_matches_cli_appends_validated_user_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            incoming = root / "incoming.json"
            history = root / "history.json"
            record = {
                "match_id": "cli-match-1", "mode": "Gem Grab", "map": "Gem Fort",
                "first_pick_team": "user", "user_team": "user", "user_slot": 1,
                "bans": ["Mico"],
                "pick_order": [
                    {"step": 1, "team": "user", "brawler": "Tick", "eval": 1, "tag": "!"},
                    {"step": 2, "team": "opponent", "brawler": "Colt", "eval": 0, "tag": None},
                    {"step": 3, "team": "opponent", "brawler": "Frank", "eval": 0, "tag": None},
                    {"step": 4, "team": "user", "brawler": "Gus", "eval": 0, "tag": None},
                    {"step": 5, "team": "user", "brawler": "Gene", "eval": 0, "tag": None},
                    {"step": 6, "team": "opponent", "brawler": "Stu", "eval": 0, "tag": None}
                ],
                "result": "win", "key_mistake": None
            }
            incoming.write_text(json.dumps({"matches": [record]}), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["import-matches", "--match-input", str(incoming),
                             "--match-history", str(history), "--json"])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result["imported_count"], 1)
            saved = json.loads(history.read_text(encoding="utf-8"))
            self.assertEqual(saved["matches"][0]["match_id"], "cli-match-1")

    def test_validate_accepts_explicit_model_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            database = root / "database.json"
            roster = {f"B{i}": {"strength": 0.0, "mechanics": []} for i in range(6)}
            database.write_text(json.dumps({
                "patch": "TEST", "region": "EU", "rank": "Legendary",
                "brawlers": roster, "player_pool": ["B0"],
                "maps": {"Map": {"mode": "Mode"}}, "modes": {"Mode": {}},
                "policy": {"positions": {}, "maps": {}, "modes": {}, "global": {}}
            }), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["validate", "--database", str(database), "--json"])
            self.assertEqual(code, 0)
            self.assertIn('"status": "valid"', output.getvalue())


if __name__ == "__main__":
    unittest.main()
