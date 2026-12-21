"""Evidence-gated probability calibration for BrawlFish scores.

Fits a two-parameter Platt-style logistic model to labelled Ranked match
examples. It never trains on synthetic fixtures in production and is kept
separate from the draft search/evaluation function.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit


class CalibrationError(ValueError):
    """Raised when calibration evidence is incomplete or invalid."""


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or value is None:
        raise CalibrationError(f"{field} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise CalibrationError(f"{field} must be a finite number") from error
    if not math.isfinite(result):
        raise CalibrationError(f"{field} must be a finite number")
    return result


def validate_examples(examples: Any) -> list[dict[str, Any]]:
    if not isinstance(examples, list) or not examples:
        raise CalibrationError("Calibration examples must be a non-empty list")
    validated = []
    seen = set()
    for index, row in enumerate(examples):
        if not isinstance(row, dict):
            raise CalibrationError(f"Example {index} must be an object")
        match_id = row.get("match_id")
        if not isinstance(match_id, str) or not match_id.strip():
            raise CalibrationError(f"Example {index} has no match_id")
        if match_id in seen:
            raise CalibrationError(f"Duplicate match_id: {match_id}")
        seen.add(match_id)
        if row.get("scope") != "ranked":
            raise CalibrationError(f"Example {match_id} is not Ranked scope")
        if row.get("confidence") != "verified" or row.get("status") != "active":
            raise CalibrationError(f"Example {match_id} is not active verified evidence")
        source_url = row.get("source_url")
        parsed_url = urlsplit(source_url) if isinstance(source_url, str) else None
        if parsed_url is None or parsed_url.scheme != "https" or not parsed_url.netloc:
            raise CalibrationError(f"Example {match_id} requires a valid HTTPS source_url")
        retrieved_at = row.get("retrieved_at")
        if not isinstance(retrieved_at, str):
            raise CalibrationError(f"Example {match_id} requires retrieved_at")
        try:
            parsed_time = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
            if parsed_time.tzinfo is None:
                raise ValueError("timezone required")
        except ValueError as error:
            raise CalibrationError(f"Example {match_id} has invalid timezone-aware retrieved_at") from error
        for field in ("patch", "region", "rank", "mode", "map"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise CalibrationError(f"Example {match_id} requires {field}")
        score = _finite_number(row.get("score"), f"{match_id}.score")
        if not -10 <= score <= 10:
            raise CalibrationError(f"Example {match_id}.score must be in [-10, 10]")
        outcome = row.get("outcome")
        if isinstance(outcome, bool) or outcome not in (0, 1):
            raise CalibrationError(f"Example {match_id}.outcome must be 0 or 1")
        validated.append({**row, "score": score, "outcome": int(outcome)})
    if {row["outcome"] for row in validated} != {0, 1}:
        raise CalibrationError("Calibration requires both wins and losses")
    return validated


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-min(value, 700.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(value, -700.0))
    return z / (1.0 + z)


def predict_probability(score: Any, model: dict[str, Any]) -> float:
    x = _finite_number(score, "score")
    if not isinstance(model, dict) or model.get("method") != "platt_logistic":
        raise CalibrationError("Unsupported calibration model")
    slope = _finite_number(model.get("slope"), "slope")
    intercept = _finite_number(model.get("intercept"), "intercept")
    return _sigmoid(slope * x + intercept)


def fit_platt(examples: Any, max_iter: int = 100, tolerance: float = 1e-9) -> dict[str, Any]:
    rows = validate_examples(examples)
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise CalibrationError("max_iter must be a positive integer")
    scores = [row["score"] for row in rows]
    outcomes = [row["outcome"] for row in rows]
    mean = sum(scores) / len(scores)
    variance = sum((x - mean) ** 2 for x in scores) / len(scores)
    if variance < 1e-12:
        raise CalibrationError("Calibration scores have no usable variation")

    positives = sum(outcomes)
    negatives = len(outcomes) - positives
    slope = 0.0
    intercept = math.log(positives / negatives)
    regularization = 1e-8

    for _ in range(max_iter):
        g_a = regularization * slope
        g_b = 0.0
        h_aa = regularization
        h_ab = 0.0
        h_bb = 0.0
        for x, y in zip(scores, outcomes):
            p = _sigmoid(slope * x + intercept)
            residual = p - y
            weight = max(p * (1.0 - p), 1e-12)
            g_a += residual * x
            g_b += residual
            h_aa += weight * x * x
            h_ab += weight * x
            h_bb += weight
        determinant = h_aa * h_bb - h_ab * h_ab
        if determinant <= 1e-18:
            raise CalibrationError("Calibration fit is singular")
        delta_a = (h_bb * g_a - h_ab * g_b) / determinant
        delta_b = (-h_ab * g_a + h_aa * g_b) / determinant
        slope -= delta_a
        intercept -= delta_b
        if max(abs(delta_a), abs(delta_b)) < tolerance:
            break

    if not math.isfinite(slope) or not math.isfinite(intercept):
        raise CalibrationError("Calibration fit did not produce finite parameters")

    probabilities = [_sigmoid(slope * x + intercept) for x in scores]
    epsilon = 1e-15
    brier = sum((p - y) ** 2 for p, y in zip(probabilities, outcomes)) / len(rows)
    log_loss = -sum(
        y * math.log(max(p, epsilon)) + (1 - y) * math.log(max(1 - p, epsilon))
        for p, y in zip(probabilities, outcomes)
    ) / len(rows)
    return {
        "method": "platt_logistic",
        "slope": slope,
        "intercept": intercept,
        "sample_count": len(rows),
        "wins": positives,
        "losses": negatives,
        "metrics": {
            "brier_in_sample": brier,
            "log_loss_in_sample": log_loss,
        },
        "validation_status": "in_sample_only",
        "production_eligible": False,
        "warning": "Requires independent holdout validation and sufficient source-backed Ranked samples before production use.",
        "data_scope": {
            "patches": sorted({row["patch"] for row in rows}),
            "regions": sorted({row["region"] for row in rows}),
            "ranks": sorted({row["rank"] for row in rows}),
            "modes": sorted({row["mode"] for row in rows}),
            "maps": sorted({row["map"] for row in rows}),
        },
    }
