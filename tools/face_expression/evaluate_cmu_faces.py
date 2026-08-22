#!/usr/bin/env python3
"""Evaluate the host FER reference on the CC BY 4.0 CMU Face Images dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import cv2 as cv
import numpy as np

try:
    from .run_reference import (
        LABELS,
        align,
        classify,
        detect,
        file_sha256,
        make_detector,
        make_fer,
        stable_softmax,
    )
except ImportError:
    from run_reference import (
        LABELS,
        align,
        classify,
        detect,
        file_sha256,
        make_detector,
        make_fer,
        stable_softmax,
    )


CMU_LABELS = ("angry", "happy", "neutral", "sad")
FERPLUS_LABELS = (
    "neutral",
    "happy",
    "surprised",
    "sad",
    "angry",
    "disgust",
    "fearful",
    "contempt",
)
NAME_PATTERN = re.compile(
    r"^(?P<subject>[^_]+)_(?P<pose>straight|left|right|up)_"
    r"(?P<label>neutral|happy|sad|angry)_"
    r"(?P<eyes>open|sunglasses)\.pgm$"
)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--yunet", required=True, type=Path)
    parser.add_argument("--fer", required=True, type=Path)
    parser.add_argument(
        "--classifier",
        choices=("opencv-zoo-mobilefacenet", "onnx-ferplus"),
        default="opencv-zoo-mobilefacenet",
    )
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--raw-output", required=True, type=Path)
    parser.add_argument("--score-threshold", type=float, default=0.60)
    parser.add_argument("--expression-threshold", type=float, default=0.70)
    parser.add_argument("--nms-threshold", type=float, default=0.30)
    parser.add_argument("--top-k", type=int, default=5000)
    return parser.parse_args()


def parse_name(path: Path) -> dict[str, str] | None:
    match = NAME_PATTERN.match(path.name)
    return match.groupdict() if match else None


def inventory_digest(paths: list[Path], root: Path) -> str:
    digest = hashlib.sha256()
    for path in paths:
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_sha256(path).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def blank_matrix(labels=LABELS) -> dict[str, dict[str, int]]:
    return {
        expected: {predicted: 0 for predicted in labels}
        for expected in CMU_LABELS
    }


def ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def group_summary(records: list[dict], field: str) -> dict[str, dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        groups[record[field]].append(record)
    result = {}
    for name, items in sorted(groups.items()):
        detected = [item for item in items if item["detected"]]
        accepted = [item for item in detected if item["accepted"]]
        correct = [item for item in accepted if item["correct"]]
        result[name] = {
            "total": len(items),
            "detected": len(detected),
            "accepted": len(accepted),
            "correct_accepted": len(correct),
            "detection_rate": ratio(len(detected), len(items)),
            "coverage": ratio(len(accepted), len(items)),
            "selective_accuracy": ratio(len(correct), len(accepted)),
        }
    return result


def summarize(records: list[dict], labels=LABELS) -> dict:
    detected = [record for record in records if record["detected"]]
    accepted = [record for record in detected if record["accepted"]]
    correct_top1 = [record for record in detected if record["correct"]]
    correct_accepted = [record for record in accepted if record["correct"]]
    confusion = blank_matrix(labels)
    accepted_confusion = blank_matrix(labels)
    for record in detected:
        confusion[record["expected"]][record["predicted"]] += 1
        if record["accepted"]:
            accepted_confusion[record["expected"]][record["predicted"]] += 1

    per_expected = {}
    for expected in CMU_LABELS:
        items = [record for record in records if record["expected"] == expected]
        found = [record for record in items if record["detected"]]
        kept = [record for record in found if record["accepted"]]
        correct = [record for record in kept if record["correct"]]
        per_expected[expected] = {
            "total": len(items),
            "detected": len(found),
            "accepted": len(kept),
            "correct_accepted": len(correct),
            "detection_rate": ratio(len(found), len(items)),
            "top1_accuracy_on_detected": ratio(
                sum(record["correct"] for record in found), len(found)
            ),
            "coverage": ratio(len(kept), len(items)),
            "selective_accuracy": ratio(len(correct), len(kept)),
        }

    timings = [record["total_ms"] for record in records]
    return {
        "total": len(records),
        "detected": len(detected),
        "accepted": len(accepted),
        "correct_top1_detected": len(correct_top1),
        "correct_accepted": len(correct_accepted),
        "detection_rate": ratio(len(detected), len(records)),
        "top1_accuracy_on_detected": ratio(len(correct_top1), len(detected)),
        "coverage": ratio(len(accepted), len(records)),
        "selective_accuracy": ratio(len(correct_accepted), len(accepted)),
        "confusion_top1": confusion,
        "confusion_accepted": accepted_confusion,
        "per_expected": per_expected,
        "per_pose": group_summary(records, "pose"),
        "per_eyes": group_summary(records, "eyes"),
        "predicted_distribution": dict(
            sorted(Counter(record["predicted"] for record in detected).items())
        ),
        "total_ms": {
            "min": round(min(timings), 3),
            "median": round(statistics.median(timings), 3),
            "max": round(max(timings), 3),
        },
    }


def classify_ferplus(network: cv.dnn.Net, aligned: np.ndarray) -> np.ndarray:
    gray = cv.cvtColor(aligned, cv.COLOR_BGR2GRAY)
    resized = cv.resize(gray, (64, 64), interpolation=cv.INTER_LINEAR)
    blob = resized.astype(np.float32).reshape(1, 1, 64, 64)
    network.setInput(blob)
    scores = np.asarray(network.forward(), dtype=np.float64).reshape(-1)
    if scores.shape != (8,):
        raise RuntimeError(f"unexpected FERPlus output shape: {scores.shape}")
    return stable_softmax(scores)


def main() -> int:
    args = arguments()
    paths = sorted(path for path in args.dataset.rglob("*.pgm") if parse_name(path))
    if not paths:
        raise RuntimeError("no original-resolution CMU PGM samples found")

    detector = make_detector(args)
    network = make_fer(args.fer)
    classifier_labels = (
        FERPLUS_LABELS if args.classifier == "onnx-ferplus" else tuple(LABELS)
    )
    records = []
    for index, path in enumerate(paths, start=1):
        metadata = parse_name(path)
        assert metadata is not None
        expected = metadata.pop("label")
        image = cv.imread(str(path), cv.IMREAD_COLOR)
        if image is None:
            raise RuntimeError(f"failed to decode {path.name}")
        start = time.perf_counter_ns()
        record = {
            "sample": path.name,
            "expected": expected,
            **metadata,
            "detected": False,
            "accepted": False,
            "predicted": None,
            "confidence": None,
            "detector_score": None,
            "correct": False,
        }
        try:
            face, face_count = detect(detector, image)
            aligned, _ = align(image, face)
            if args.classifier == "onnx-ferplus":
                probabilities = classify_ferplus(network, aligned)
            else:
                _, probabilities = classify(network, aligned)
            prediction_index = int(np.argmax(probabilities))
            predicted = classifier_labels[prediction_index]
            confidence = float(probabilities[prediction_index])
            record.update(
                detected=True,
                accepted=confidence >= args.expression_threshold,
                predicted=predicted,
                confidence=round(confidence, 8),
                detector_score=round(float(face[14]), 8),
                face_count=int(face_count),
                probabilities={
                    label: round(float(probability), 8)
                    for label, probability in zip(classifier_labels, probabilities)
                },
                correct=predicted == expected,
            )
        except RuntimeError as error:
            record["failure_reason"] = str(error)
        record["total_ms"] = round(
            (time.perf_counter_ns() - start) / 1e6, 3
        )
        records.append(record)
        if index % 100 == 0:
            print(f"processed {index}/{len(paths)}", flush=True)

    raw = {
        "schema_version": 1,
        "dataset": "CMU Face Images",
        "samples": records,
    }
    args.raw_output.parent.mkdir(parents=True, exist_ok=True)
    args.raw_output.write_text(
        json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    output = {
        "schema_version": 1,
        "scope": "cmu_face_images_host_cross_dataset_evaluation",
        "interpretation_boundary": (
            "Visible expression label evaluation only. No identity, mental-state, "
            "medical-state, or intent inference."
        ),
        "dataset": {
            "name": "CMU Face Images",
            "repository": "UCI Machine Learning Repository",
            "doi": "10.24432/C5JC79",
            "url": "https://archive.ics.uci.edu/dataset/124/cmu+face+images",
            "license": "CC BY 4.0",
            "archive_sha256": args.archive_sha256,
            "inventory_sha256": inventory_digest(paths, args.dataset),
            "original_resolution_samples": len(paths),
        },
        "runtime": {
            "python": platform.python_version(),
            "opencv": cv.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "configuration": {
            "detector_score_threshold": args.score_threshold,
            "expression_threshold": args.expression_threshold,
            "nms_threshold": args.nms_threshold,
            "top_k": args.top_k,
            "labels_present": list(CMU_LABELS),
            "scale_selection": "original 128x120 images without _2 or _4 suffix",
            "classifier": args.classifier,
            "classifier_labels": list(classifier_labels),
        },
        "models": {
            "yunet_sha256": file_sha256(args.yunet),
            "fer_sha256": file_sha256(args.fer),
        },
        "summary": summarize(records, classifier_labels),
        "raw_result": {
            "filename": args.raw_output.name,
            "sha256": file_sha256(args.raw_output),
            "location": "external model cache, not committed",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(output["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
