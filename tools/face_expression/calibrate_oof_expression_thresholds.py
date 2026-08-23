#!/usr/bin/env python3
"""Calibrate selective thresholds from grouped out-of-fold predictions."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

try:
    from tools.face_expression.calibrate_expression_thresholds import select_threshold
    from tools.face_expression.train_mobilenetv3_expression import LABELS
except ModuleNotFoundError:
    from calibrate_expression_thresholds import select_threshold
    from train_mobilenetv3_expression import LABELS


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--architecture", default="resnet18")
    parser.add_argument("--target-precision", type=float, default=0.90)
    parser.add_argument("--minimum-accepted", type=int, default=20)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_oof(payload: dict, architecture: str) -> tuple[np.ndarray, np.ndarray, list[str]]:
    expected = []
    probabilities = []
    identities = []
    for fold in payload["fold_results"]:
        if fold["architecture"] != architecture:
            continue
        for row in fold["predictions"]:
            expected.append(LABELS.index(row["expected"]))
            probabilities.append(row["probabilities"])
            identities.append(f"{row['subject']}:{row['prepared']}")
    if not probabilities:
        raise RuntimeError(f"no out-of-fold predictions for {architecture}")
    if len(identities) != len(set(identities)):
        raise RuntimeError("duplicate out-of-fold prediction identity")
    return (
        np.asarray(expected, dtype=np.int64),
        np.asarray(probabilities, dtype=np.float64),
        identities,
    )


def main() -> int:
    args = arguments()
    if not 0 < args.target_precision <= 1:
        raise ValueError("target precision must be in (0, 1]")
    if args.minimum_accepted < 1:
        raise ValueError("minimum accepted must be positive")
    payload = json.loads(args.comparison.read_text(encoding="utf-8"))
    if payload.get("mutfer_external_test_opened") is not False:
        raise RuntimeError("comparison does not prove that MUTFER remained closed")
    expected, probabilities, identities = collect_oof(payload, args.architecture)
    predicted = probabilities.argmax(axis=1)
    confidence = probabilities.max(axis=1)
    thresholds = {
        label: select_threshold(
            expected,
            predicted,
            confidence,
            index,
            args.target_precision,
            args.minimum_accepted,
        )
        for index, label in enumerate(LABELS)
    }
    output = {
        "schema_version": 1,
        "scope": "v_expression_grouped_out_of_fold_threshold_calibration",
        "architecture": args.architecture,
        "labels": list(LABELS),
        "sample_count": len(expected),
        "unique_prediction_count": len(identities),
        "target_selective_precision": args.target_precision,
        "minimum_accepted_predictions": args.minimum_accepted,
        "comparison_sha256": file_sha256(args.comparison),
        "historical_test_used": False,
        "mutfer_external_test_opened": False,
        "thresholds": thresholds,
        "policy": {
            "comparison": "accept when argmax confidence is greater than or equal to the class threshold",
            "disabled_class_action": "unknown-and-silent",
            "external_test_usage": "freeze this file and final model hashes before opening MUTFER2024 once",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
