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
