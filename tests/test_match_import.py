import unittest

from engine.python.match_import import merge_match_history, validate_match_record


class MatchImportTests(unittest.TestCase):
    def setUp(self):
        self.maps = {"Gem Grab": ["Gem Fort", "Double Swoosh"]}
        self.pool = ["Tick", "Bo", "Gene"]
        self.record = {
            "match_id": "local-001", "mode": "Gem Grab", "map": "Gem Fort",
            "first_pick_team": "user", "user_team": "user", "user_slot": 1,
            "bans": ["Colt"],
            "pick_order": [
                {"step": 1, "team": "user", "brawler": "Tick", "eval": 1, "tag": "!"},
                {"step": 2, "team": "opponent", "brawler": "Bo", "eval": 0, "tag": None},
                {"step": 3, "team": "opponent", "brawler": "Gene", "eval": 0, "tag": None},
                {"step": 4, "team": "user", "brawler": "Chester", "eval": 1, "tag": "!"},
                {"step": 5, "team": "user", "brawler": "Frank", "eval": 0, "tag": None},
                {"step": 6, "team": "opponent", "brawler": "Stu", "eval": -1, "tag": "?"},
            ],
            "result": "win", "key_mistake": None,
        }

    def test_valid_record(self):
        self.assertEqual(validate_match_record(self.record, self.maps), [])

    def test_wrong_map_mode_and_pick_sequence_rejected(self):
        row = {**self.record, "mode": "Heist"}
        errors = validate_match_record(row, self.maps)
        self.assertTrue(any("exact Ranked mode" in error for error in errors))
        picks = [dict(p) for p in self.record["pick_order"]]
        picks[1]["team"] = "user"
        self.assertTrue(any("1-2-2-1" in error for error in validate_match_record(
            {**self.record, "pick_order": picks}, self.maps)))

    def test_personal_pool_applies_only_to_user_picks(self):
        errors = validate_match_record(self.record, self.maps, self.pool)
        self.assertTrue(any("outside the player pool: Chester" in error for error in errors))
        self.assertFalse(any("outside the player pool: Bo" in error for error in errors))

    def test_duplicate_bans_picks_and_banned_pick_rejected(self):
        row = {**self.record, "bans": ["Colt", "Colt"]}
        self.assertTrue(any("duplicate brawler in bans" in e for e in validate_match_record(row, self.maps)))
        picks = [dict(p) for p in self.record["pick_order"]]
        picks[3]["brawler"] = "Tick"
        errors = validate_match_record({**self.record, "pick_order": picks}, self.maps)
        self.assertTrue(any("duplicate brawler in picks" in e for e in errors))
        picks = [dict(p) for p in self.record["pick_order"]]
        picks[3]["brawler"] = "Colt"
        self.assertTrue(any("banned brawler" in e for e in validate_match_record(
            {**self.record, "pick_order": picks}, self.maps)))

    def test_merge_is_append_only_and_duplicate_ids_reject_import(self):
        base = {"matches": []}
        merged = merge_match_history(base, [self.record], self.maps)
        self.assertEqual(len(merged["matches"]), 1)
        with self.assertRaises(ValueError):
            merge_match_history(merged, [self.record], self.maps)
        self.assertEqual(base["matches"], [])


    def test_malformed_context_and_existing_history_are_rejected(self):
        self.assertTrue(validate_match_record(
            {**self.record, "mode": ["Gem Grab"]}, self.maps))
        with self.assertRaises(ValueError):
            merge_match_history({"matches": [{"mode": "Gem Grab"}]}, [], self.maps)
        with self.assertRaises(ValueError):
            merge_match_history({"matches": [{**self.record, "match_id": ""}]}, [], self.maps)

    def test_invalid_batch_is_rejected_atomically(self):
        with self.assertRaises(ValueError):
            merge_match_history({"matches": []}, [self.record, {**self.record, "match_id": "bad", "result": "maybe"}], self.maps)


if __name__ == "__main__":
    unittest.main()
