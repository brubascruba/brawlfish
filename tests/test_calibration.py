import unittest

from engine.python.calibration import (
    CalibrationError, fit_platt, predict_probability, validate_examples,
)


def examples():
    rows = []
    outcomes = [0, 0, 0, 0, 1, 1, 1, 1]
    scores = [-8, -6, -4, -2, 2, 4, 6, 8]
    for index, (score, outcome) in enumerate(zip(scores, outcomes)):
        rows.append({
            "match_id": f"synthetic-{index}",
            "scope": "ranked",
            "confidence": "verified",
            "status": "active",
            "source_url": "https://example.com/synthetic-fixture",
            "retrieved_at": "2026-12-21T00:00:00Z",
            "patch": "TEST",
            "region": "EU",
            "rank": "Legendary",
            "mode": "Gem Grab",
            "map": "Test Map",
            "score": score,
            "outcome": outcome,
        })
    return rows


class CalibrationTests(unittest.TestCase):
    def test_fit_is_monotonic_and_probabilities_are_bounded(self):
        model = fit_platt(examples())
        low = predict_probability(-5, model)
        high = predict_probability(5, model)
        self.assertGreater(high, low)
        self.assertGreaterEqual(low, 0.0)
        self.assertLessEqual(high, 1.0)
        self.assertFalse(model["production_eligible"])
        self.assertEqual(model["validation_status"], "in_sample_only")

    def test_metrics_are_finite(self):
        model = fit_platt(examples())
        self.assertTrue(0 <= model["metrics"]["brier_in_sample"] <= 1)
        self.assertGreaterEqual(model["metrics"]["log_loss_in_sample"], 0)

    def test_requires_both_outcomes(self):
        rows = examples()
        for row in rows:
            row["outcome"] = 1
        with self.assertRaises(CalibrationError):
            fit_platt(rows)

    def test_rejects_duplicate_match_ids(self):
        rows = examples()
        rows[1]["match_id"] = rows[0]["match_id"]
        with self.assertRaises(CalibrationError):
            validate_examples(rows)

    def test_rejects_unverified_or_non_ranked_examples(self):
        rows = examples()
        rows[0]["confidence"] = "partial"
        with self.assertRaises(CalibrationError):
            fit_platt(rows)
        rows = examples()
        rows[0]["scope"] = "professional_esports"
        with self.assertRaises(CalibrationError):
            fit_platt(rows)

    def test_rejects_invalid_score_and_missing_provenance(self):
        rows = examples()
        rows[0]["score"] = float("nan")
        with self.assertRaises(CalibrationError):
            fit_platt(rows)
        rows = examples()
        rows[0]["source_url"] = "http://example.com"
        with self.assertRaises(CalibrationError):
            fit_platt(rows)

    def test_rejects_constant_scores(self):
        rows = examples()
        for row in rows:
            row["score"] = 1.0
        with self.assertRaises(CalibrationError):
            fit_platt(rows)


if __name__ == "__main__":
    unittest.main()
