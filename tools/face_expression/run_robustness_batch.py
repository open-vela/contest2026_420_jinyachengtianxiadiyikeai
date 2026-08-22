#!/usr/bin/env python3
"""Run mixed positive and no-face robustness samples through the host pipeline."""

from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np

from run_reference import (
    LABELS,
    align,
    annotated,
    classify,
    detect,
    file_sha256,
    make_detector,
    make_fer,
    private_image,
)


EXPECTED_LABELS = LABELS + ["no_face"]


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yunet", required=True, type=Path)
    parser.add_argument("--fer", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--private-output", required=True, type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--score-threshold", type=float, default=0.6)
    parser.add_argument("--nms-threshold", type=float, default=0.3)
    parser.add_argument("--top-k", type=int, default=5000)
    parser.add_argument(
        "--sample",
        action="append",
        nargs=4,
        required=True,
        metavar=("ID", "EXPECTED", "CONDITION", "IMAGE"),
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    return args


def rounded(values: np.ndarray, digits: int = 8) -> list:
    return np.round(np.asarray(values, dtype=np.float64), digits).tolist()


def stage_summary(records: list[dict], name: str) -> dict | None:
    values = [record["timing_ms"][name] for record in records]
    values = [value for value in values if value is not None]
    if not values:
        return None
    return {
        "min": round(min(values), 3),
        "median": round(float(np.median(values)), 3),
        "max": round(max(values), 3),
    }


def mark_no_face(image: np.ndarray) -> np.ndarray:
    result = image.copy()
    cv.putText(
        result,
        "no_face",
        (20, 45),
        cv.FONT_HERSHEY_SIMPLEX,
        1.0,
        (0, 0, 255),
        2,
        cv.LINE_AA,
    )
    return result


def run_sample(
    detector: cv.FaceDetectorYN,
    network: cv.dnn.Net,
    sample: list[str],
    private_output: Path,
    runs: int,
) -> dict:
    sample_id, expected, condition, source_text = sample
    if expected not in EXPECTED_LABELS:
        raise ValueError(f"unsupported expected label for {sample_id}: {expected}")
    source = Path(source_text)
    image = cv.imread(str(source), cv.IMREAD_COLOR)
    if image is None:
        raise RuntimeError(f"failed to decode {sample_id}")
    height, width = image.shape[:2]
    records = []
    first_face = None
    first_aligned = None

    for index in range(1, runs + 1):
        total_start = time.perf_counter_ns()
        detector_start = time.perf_counter_ns()
        try:
            face, face_count = detect(detector, image)
        except RuntimeError as error:
            detector_ms = (time.perf_counter_ns() - detector_start) / 1e6
            records.append(
                {
                    "run": index,
                    "status": "no_face",
                    "face_count": 0,
                    "primary_face": None,
                    "alignment_transform": None,
                    "logits": None,
                    "probabilities": None,
                    "prediction": {"label": "no_face", "probability": None},
                    "failure_reason": str(error),
                    "timing_ms": {
                        "detector": round(detector_ms, 3),
                        "alignment": None,
                        "fer": None,
                        "total": round(
                            (time.perf_counter_ns() - total_start) / 1e6, 3
                        ),
                    },
                }
            )
            continue

        detector_ms = (time.perf_counter_ns() - detector_start) / 1e6
        alignment_start = time.perf_counter_ns()
        aligned_face, transform = align(image, face)
        alignment_ms = (time.perf_counter_ns() - alignment_start) / 1e6
        fer_start = time.perf_counter_ns()
        logits, probabilities = classify(network, aligned_face)
        fer_ms = (time.perf_counter_ns() - fer_start) / 1e6
        prediction_index = int(np.argmax(probabilities))
        records.append(
            {
                "run": index,
                "status": "face_detected",
                "face_count": int(face_count),
                "primary_face": {
                    "bbox_xywh": rounded(face[:4], 4),
                    "landmarks_xy": rounded(face[4:14].reshape(5, 2), 4),
                    "score": round(float(face[14]), 8),
                },
                "alignment_transform": rounded(transform),
                "logits": dict(zip(LABELS, rounded(logits))),
                "probabilities": dict(zip(LABELS, rounded(probabilities))),
                "prediction": {
                    "label": LABELS[prediction_index],
                    "probability": round(float(probabilities[prediction_index]), 8),
                },
                "failure_reason": None,
                "timing_ms": {
                    "detector": round(detector_ms, 3),
                    "alignment": round(alignment_ms, 3),
                    "fer": round(fer_ms, 3),
                    "total": round(
                        (time.perf_counter_ns() - total_start) / 1e6, 3
                    ),
                },
            }
        )
        if first_face is None:
            first_face = face
            first_aligned = aligned_face

    outcomes = [record["prediction"]["label"] for record in records]
    detected_records = [record for record in records if record["status"] == "face_detected"]
    consistent_outcome = outcomes[0] if len(set(outcomes)) == 1 else "inconsistent"
    if detected_records:
        probability_vectors = np.asarray(
            [list(record["probabilities"].values()) for record in detected_records]
        )
        boxes = np.asarray(
            [record["primary_face"]["bbox_xywh"] for record in detected_records]
        )
        landmarks = np.asarray(
            [record["primary_face"]["landmarks_xy"] for record in detected_records]
        )
        probability_delta = round(
            float(np.max(np.ptp(probability_vectors, axis=0))), 10
        )
        bbox_delta = round(float(np.max(np.ptp(boxes, axis=0))), 6)
        landmark_delta = round(float(np.max(np.ptp(landmarks, axis=0))), 6)
    else:
        probability_delta = None
        bbox_delta = None
        landmark_delta = None

    private_artifacts = {
        "annotated_preview": private_image(
            private_output / f"{sample_id}_annotated.jpg",
            annotated(
                image,
                first_face,
                consistent_outcome,
                detected_records[0]["prediction"]["probability"],
            )
            if first_face is not None
            else mark_no_face(image),
        ),
        "aligned_face": private_image(
            private_output / f"{sample_id}_aligned.jpg", first_aligned
        )
        if first_aligned is not None
        else None,
    }

    return {
        "sample_id": sample_id,
        "expected_visible_outcome": expected,
        "capture_condition": condition,
        "input": {
            "sha256": file_sha256(source),
            "size_bytes": source.stat().st_size,
            "decoded_width": width,
            "decoded_height": height,
        },
        "summary": {
            "predicted_visible_outcome": consistent_outcome,
            "matches_expected_outcome": consistent_outcome == expected,
            "identical_outcome_across_runs": len(set(outcomes)) == 1,
            "detected_face_runs": len(detected_records),
            "max_probability_delta_across_detected_runs": probability_delta,
            "max_bbox_delta_pixels_across_detected_runs": bbox_delta,
            "max_landmark_delta_pixels_across_detected_runs": landmark_delta,
            "timing_ms": {
                name: stage_summary(records, name)
                for name in ("detector", "alignment", "fer", "total")
            },
        },
        "runs": records,
        "private_artifacts": private_artifacts,
    }


def main() -> int:
    args = arguments()
    for model in (args.yunet, args.fer):
        if not model.is_file():
            raise FileNotFoundError(model)
    args.private_output.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(args.private_output, 0o700)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    detector = make_detector(args)
    network = make_fer(args.fer)
    samples = [
        run_sample(detector, network, sample, args.private_output, args.runs)
        for sample in args.sample
    ]
    payload = {
        "schema_version": 1,
        "scope": "authorized_mixed_robustness_host_reference",
        "interpretation_boundary": "Visible face presence and facial-expression classification only; no identity, mental-state, medical-state, or intent inference.",
        "authorization": "Samples were supplied by the participant for this project validation.",
        "runtime": {
            "python": platform.python_version(),
            "opencv": cv.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        },
        "configuration": {
            "runs_per_sample": args.runs,
            "detector_score_threshold": args.score_threshold,
            "detector_nms_threshold": args.nms_threshold,
            "detector_top_k": args.top_k,
            "no_face_semantics": "No YuNet detection passed the configured threshold; FER was not executed.",
        },
        "models": {
            "yunet": {
                "filename": args.yunet.name,
                "sha256": file_sha256(args.yunet),
                "size_bytes": args.yunet.stat().st_size,
            },
            "fer": {
                "filename": args.fer.name,
                "sha256": file_sha256(args.fer),
                "size_bytes": args.fer.stat().st_size,
            },
        },
        "samples": samples,
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "samples": [
                    {"sample_id": item["sample_id"], "summary": item["summary"]}
                    for item in samples
                ]
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
