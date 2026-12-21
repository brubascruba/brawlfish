import unittest

from engine.python.evidence_import import build_evidence_manifest


class EvidenceImportTests(unittest.TestCase):
    def setUp(self):
        self.maps = {"Gem Grab": ["Gem Fort", "Double Swoosh"]}
        self.roster = ["Tick", "Bo", "Gene"]

    def matchup(self, **updates):
        row = {
            "evidence_id": "m-1", "map": "Gem Fort", "mode": "Gem Grab",
            "user_brawler": "Tick", "opponent_brawler": "Bo", "advantage": 1,
            "status": "active", "scope": "ranked", "confidence": "verified",
            "source_name": "Reviewed source", "source_url": "https://example.org/evidence",
            "retrieved_at": "2026-12-20T12:00:00Z", "rationale": "Synthetic test fixture",
        }
        row.update(updates)
        return row

    def synergy(self, **updates):
        row = {
            "evidence_id": "s-1", "map": "Gem Fort", "mode": "Gem Grab",
            "brawler_a": "Tick", "brawler_b": "Gene", "advantage": 0.5,
            "status": "active", "scope": "ranked", "confidence": "verified",
            "source_name": "Reviewed source", "source_url": "https://example.org/evidence",
            "retrieved_at": "2026-12-20T12:00:00+00:00", "rationale": "Synthetic test fixture",
        }
        row.update(updates)
        return row

    def test_valid_records_are_grouped_but_never_converted_to_weights(self):
        result = build_evidence_manifest(
            [self.matchup()], [self.synergy()], self.roster, self.maps)
        self.assertEqual(result["eligible_record_counts"], {"matchup": 1, "synergy": 1})
        self.assertEqual(result["astra_coefficients_written"], 0)
        self.assertFalse(result["scoring_eligible"])
        self.assertEqual(result["matchup_groups"][0]["advantages"], [1])
        self.assertEqual(result["matchup_groups"][0]["sources"][0]["source_name"], "Reviewed source")

    def test_conflicting_values_are_flagged_not_averaged(self):
        result = build_evidence_manifest(
            [self.matchup(), self.matchup(evidence_id="m-2", advantage=-1)],
            [], self.roster, self.maps)
        self.assertEqual(len(result["conflicts"]), 1)
        self.assertEqual(result["conflicts"][0]["advantages"], [-1, 1])

    def test_invalid_scope_map_mode_and_roster_are_rejected(self):
        result = build_evidence_manifest(
            [self.matchup(scope="professional_esports"),
             self.matchup(evidence_id="m-2", map="Not Ranked"),
             self.matchup(evidence_id="m-3", opponent_brawler="Unknown")],
            [], self.roster, self.maps)
        self.assertEqual(result["rejected_record_count"], 3)
        self.assertEqual(result["eligible_record_counts"]["matchup"], 0)

    def test_duplicate_ids_across_registries_are_rejected(self):
        result = build_evidence_manifest(
            [self.matchup()], [self.synergy(evidence_id="m-1")],
            self.roster, self.maps)
        self.assertEqual(result["eligible_record_counts"]["matchup"], 1)
        self.assertEqual(result["eligible_record_counts"]["synergy"], 0)
        self.assertIn("duplicate evidence_id across registries",
                      result["rejected_records"][0]["errors"] if result["rejected_records"][0]["kind"] == "synergy"
                      else result["rejected_records"][1]["errors"])

    def test_bad_url_and_invalid_timestamp_are_rejected(self):
        result = build_evidence_manifest(
            [self.matchup(source_url="http://example.org", retrieved_at="yesterday")],
            [], self.roster, self.maps)
        self.assertEqual(result["rejected_record_count"], 1)

    def test_non_finite_advantages_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                result = build_evidence_manifest(
                    [self.matchup(advantage=value)], [], self.roster, self.maps)
                self.assertEqual(result["rejected_record_count"], 1)

    def test_naive_timestamp_is_rejected(self):
        result = build_evidence_manifest(
            [self.matchup(retrieved_at="2026-12-20T12:00:00")], [], self.roster, self.maps)
        self.assertEqual(result["rejected_record_count"], 1)

    def test_duplicate_map_names_inside_mode_are_rejected(self):
        with self.assertRaises(ValueError):
            build_evidence_manifest([], [], self.roster,
                                    {"Gem Grab": ["Gem Fort", "Gem Fort"]})

    def test_non_numeric_boolean_advantage_is_rejected(self):
        result = build_evidence_manifest(
            [self.matchup(advantage=True)], [], self.roster, self.maps)
        self.assertEqual(result["rejected_record_count"], 1)


if __name__ == "__main__":
    unittest.main()
