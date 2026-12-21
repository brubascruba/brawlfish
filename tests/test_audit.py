import unittest

from engine.python.audit import audit_database


class AuditTests(unittest.TestCase):
    def test_empty_model_is_reported_incomplete_without_mutation(self):
        data = {
            "patch": "TEST",
            "brawlers": {f"B{i}": {"strength": 0.0, "mechanics": []} for i in range(6)},
            "maps": {"Map": {"mode": "Mode"}},
            "modes": {"Mode": {}},
            "counters": {}, "synergies": {}, "triples": {}, "policy": {},
        }
        before = repr(data)
        report = audit_database(data)
        self.assertEqual(report["status"], "audit_complete")
        self.assertEqual(report["coverage"]["brawler_strengths"]["fraction"], 1.0)
        self.assertEqual(report["coverage"]["directed_matchups"]["fraction"], 0.0)
        self.assertFalse(report["production_ready"])
        self.assertEqual(repr(data), before)

    def test_counts_only_valid_roster_keys(self):
        names = ["A", "B", "C", "D", "E", "F"]
        data = {
            "patch": "TEST",
            "brawlers": {name: {"strength": 1, "mechanics": []} for name in names},
            "maps": {}, "modes": {},
            "counters": {"A|B": 0.2, "A|UNKNOWN": 0.3},
            "synergies": {"A|B": 0.1, "B|A": 0.1},
            "triples": {"A|B|C": 0.2},
            "policy": {"positions": {"x": {"A": 1}}, "maps": {}, "modes": {}, "global": {}},
        }
        report = audit_database(data)
        self.assertEqual(report["coverage"]["directed_matchups"]["present"], 1)
        self.assertEqual(report["coverage"]["pair_synergies"]["present"], 1)
        self.assertEqual(report["coverage"]["triple_synergies"]["present"], 1)
        self.assertEqual(report["invalid_keys"]["directed_matchups"], ["A|UNKNOWN"])
        self.assertEqual(report["invalid_keys"]["pair_synergies"], ["B|A"])
        self.assertEqual(report["coverage"]["policy_distributions"]["present"], 1)

    def test_declared_ready_does_not_certify_production_readiness(self):
        names = ["A", "B", "C", "D", "E", "F"]
        data = {
            "patch": "TEST",
            "brawlers": {name: {"strength": 1, "mechanics": []} for name in names},
            "maps": {}, "modes": {}, "counters": {}, "synergies": {},
            "triples": {}, "policy": {}, "provenance": {"review": "test"},
            "model_eligible": True,
        }
        report = audit_database(data)
        self.assertFalse(report["production_ready"])
        self.assertTrue(report["declared_ready"])
        self.assertTrue(report["provenance_declared"])


if __name__ == "__main__":
    unittest.main()
