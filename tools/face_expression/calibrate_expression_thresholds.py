#!/usr/bin/env python3
"""Calibrate per-class selective thresholds using the validation split only."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from torchvision.models import mobilenet_v3_small

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.face_expression.train_mobilenetv3_expression import (
    LABELS,
    ManifestDataset,
    file_sha256,
)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--target-precision", type=float, default=0.90)
    parser.add_argument("--minimum-accepted", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32)
    return parser.parse_args()


def load_model(checkpoint: Path, device: torch.device) -> torch.nn.Module:
    payload = torch.load(checkpoint, map_location=device, weights_only=True)
    labels = tuple(payload.get("labels", ()))
    if labels != LABELS:
        raise RuntimeError(f"unexpected checkpoint labels: {labels}")
    model = mobilenet_v3_small(weights=None)
    model.classifier[3] = torch.nn.Linear(model.classifier[3].in_features, len(LABELS))
    model.load_state_dict(payload["model"])
    return model.to(device).eval()


def select_threshold(
    expected: np.ndarray,
    predicted: np.ndarray,
    confidence: np.ndarray,
    class_index: int,
    target_precision: float,
    minimum_accepted: int,
) -> dict:
    candidates = sorted(
        {float(value) for value in confidence[predicted == class_index]}
    )
    passing = []
    for threshold in candidates:
        accepted = (predicted == class_index) & (confidence >= threshold)
        accepted_count = int(accepted.sum())
        if accepted_count < minimum_accepted:
            continue
        true_positive = int(((expected == class_index) & accepted).sum())
        precision = true_positive / accepted_count
        if precision >= target_precision:
            passing.append((accepted_count, threshold, true_positive, precision))
    if not passing:
        return {
            "enabled": False,
            "threshold": None,
            "accepted_validation_predictions": 0,
            "true_positive_validation_predictions": 0,
            "selective_precision": None,
            "reason": "no threshold met target precision and minimum accepted count",
        }
    accepted_count, threshold, true_positive, precision = max(
        passing, key=lambda item: (item[0], -item[1])
    )
    return {
        "enabled": True,
        "threshold": round(threshold, 8),
        "accepted_validation_predictions": accepted_count,
        "true_positive_validation_predictions": true_positive,
        "selective_precision": round(precision, 6),
        "reason": "validation-only selective threshold",
    }


def collect_outputs(
    model: torch.nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray]:
    expected = []
    probabilities = []
    with torch.inference_mode():
        for images, labels in loader:
            logits = model(images.to(device, non_blocking=True))
            probabilities.append(torch.softmax(logits, dim=1).cpu().numpy())
            expected.extend(labels.tolist())
    return np.asarray(expected, dtype=np.int64), np.concatenate(probabilities, axis=0)


def main() -> int:
    args = arguments()
    if not 0 < args.target_precision <= 1:
        raise ValueError("target precision must be in (0, 1]")
    if args.minimum_accepted < 1:
        raise ValueError("minimum accepted must be positive")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this recorded calibration")

    device = torch.device("cuda:0")
    dataset = ManifestDataset(args.dataset, "val", training=False)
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
    payload = {
        "schema_version": 1,
        "scope": "v_expression_validation_only_threshold_calibration",
        "split": "val",
        "test_split_opened": False,
        "labels": list(LABELS),
        "target_selective_precision": args.target_precision,
        "minimum_accepted_validation_predictions": args.minimum_accepted,
        "validation_sample_count": len(dataset),
        "dataset_manifest_sha256": file_sha256(args.dataset / "manifest.csv"),
        "checkpoint_sha256": file_sha256(args.checkpoint),
        "device": torch.cuda.get_device_name(0),
        "thresholds": thresholds,
        "policy": {
            "comparison": "accept when argmax confidence is greater than or equal to the class threshold",
            "disabled_class_action": "unknown-and-silent",
            "test_usage": "freeze this file before opening the test split",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
