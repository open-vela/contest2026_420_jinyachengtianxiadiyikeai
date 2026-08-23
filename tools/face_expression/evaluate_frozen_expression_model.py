#!/usr/bin/env python3
"""Evaluate one frozen checkpoint and frozen thresholds on the test split."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.face_expression.calibrate_expression_thresholds import (
    collect_outputs,
    load_model,
)
from tools.face_expression.train_mobilenetv3_expression import (
    LABELS,
    ManifestDataset,
    confusion_metrics,
    file_sha256,
)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--thresholds", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--batch-size", type=int, default=32)
    return parser.parse_args()


def selective_metrics(
    expected: np.ndarray,
    predicted: np.ndarray,
    confidence: np.ndarray,
    threshold_payload: dict,
) -> dict:
    results = {}
    total_accepted = 0
    for index, label in enumerate(LABELS):
        rule = threshold_payload["thresholds"][label]
        if not rule["enabled"]:
            results[label] = {
                "enabled": False,
                "threshold": None,
                "accepted": 0,
                "true_positive": 0,
                "selective_precision": None,
            }
            continue
        threshold = float(rule["threshold"])
        accepted = (predicted == index) & (confidence >= threshold)
        count = int(accepted.sum())
        correct = int(((expected == index) & accepted).sum())
        total_accepted += count
        results[label] = {
            "enabled": True,
            "threshold": threshold,
            "accepted": count,
            "true_positive": correct,
            "selective_precision": round(correct / count, 6) if count else None,
        }
    return {
        "per_class": results,
        "accepted_total": total_accepted,
        "abstained_total": int(len(expected) - total_accepted),
        "coverage": round(total_accepted / len(expected), 6),
    }


def main() -> int:
    args = arguments()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this recorded evaluation")
    threshold_payload = json.loads(args.thresholds.read_text(encoding="utf-8"))
    if threshold_payload.get("test_split_opened") is not False:
        raise RuntimeError("threshold file does not prove validation-only calibration")
    if tuple(threshold_payload.get("labels", ())) != LABELS:
        raise RuntimeError("threshold label order does not match the checkpoint interface")
    checkpoint_hash = file_sha256(args.checkpoint)
    if threshold_payload.get("checkpoint_sha256") != checkpoint_hash:
        raise RuntimeError("thresholds were calibrated for a different checkpoint")
    manifest_hash = file_sha256(args.dataset / "manifest.csv")
    if threshold_payload.get("dataset_manifest_sha256") != manifest_hash:
        raise RuntimeError("thresholds were calibrated for a different dataset manifest")

    device = torch.device("cuda:0")
    dataset = ManifestDataset(args.dataset, "test", training=False)
    loader = DataLoader(
        dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=True,
    )
    model = load_model(args.checkpoint, device)
    expected, probabilities = collect_outputs(model, loader, device)
    predicted = probabilities.argmax(axis=1)
    confidence = probabilities.max(axis=1)
    raw = confusion_metrics(expected.tolist(), predicted.tolist())
    selective = selective_metrics(
        expected, predicted, confidence, threshold_payload
    )
    payload = {
        "schema_version": 1,
        "scope": "v_expression_frozen_model_one_time_test",
        "split": "test",
        "test_split_opened": True,
        "test_opening_policy": "one formal evaluation after checkpoint and thresholds were frozen",
        "labels": list(LABELS),
        "test_sample_count": len(dataset),
        "dataset_manifest_sha256": manifest_hash,
        "checkpoint_sha256": checkpoint_hash,
        "threshold_file_sha256": file_sha256(args.thresholds),
        "device": torch.cuda.get_device_name(0),
        "raw_argmax": raw,
        "selective": selective,
        "interpretation_boundary": "Visible expression classification on this controlled dataset only.",
        "post_test_rule": "Do not tune the model or thresholds against this result.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
