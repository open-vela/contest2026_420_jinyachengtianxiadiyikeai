#!/usr/bin/env python3
"""Host reference inference for authorized static face images.

Only anonymous numerical evidence is written to the public result. Source and
derived images remain in a caller-selected private directory outside the repo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

import cv2 as cv
import numpy as np


LABELS = ["angry", "disgust", "fearful", "happy", "neutral", "sad", "surprised"]
TEMPLATE = np.asarray(
    [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
     [41.5493, 92.3655], [70.7299, 92.2041]], dtype=np.float64
)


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
        "--sample", action="append", nargs=4, required=True,
        metavar=("ID", "EXPECTED", "CONDITION", "IMAGE")
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    return args


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def as_list(array: np.ndarray, digits: int = 8) -> list:
    return np.round(np.asarray(array, dtype=np.float64), digits).tolist()


def similarity(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Match OpenCV Zoo's non-reflective five-point alignment algorithm."""
    source = np.asarray(source, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    x = target[:, 0].reshape(-1, 1)
    y = target[:, 1].reshape(-1, 1)
    rows = np.vstack(
        (
            np.hstack((x, y, np.ones((5, 1)), np.zeros((5, 1)))),
            np.hstack((y, -x, np.zeros((5, 1)), np.ones((5, 1)))),
        )
    )
    values = np.vstack(
        (source[:, 0].reshape(-1, 1), source[:, 1].reshape(-1, 1))
    )
    params, _, rank, _ = np.linalg.lstsq(rows, values, rcond=-1)
    if rank < 4:
        raise ValueError("landmarks do not define a similarity transform")
    scale_cos, scale_sin, tx, ty = np.squeeze(params)
    inverse_transform = np.asarray(
        [[scale_cos, -scale_sin, 0.0],
         [scale_sin, scale_cos, 0.0],
         [tx, ty, 1.0]],
        dtype=np.float64,
    )
    transform = np.linalg.inv(inverse_transform)
    transform[:, 2] = (0.0, 0.0, 1.0)
    return transform[:, :2].T


def stable_softmax(logits: np.ndarray) -> np.ndarray:
    values = np.asarray(logits, dtype=np.float64).reshape(-1)
    exponentials = np.exp(values - np.max(values))
    return exponentials / exponentials.sum()


def make_detector(args: argparse.Namespace) -> cv.FaceDetectorYN:
    return cv.FaceDetectorYN.create(
        str(args.yunet), "", (320, 320), args.score_threshold,
        args.nms_threshold, args.top_k, cv.dnn.DNN_BACKEND_OPENCV,
        cv.dnn.DNN_TARGET_CPU
    )


def make_fer(path: Path) -> cv.dnn.Net:
    network = cv.dnn.readNet(str(path))
    network.setPreferableBackend(cv.dnn.DNN_BACKEND_OPENCV)
    network.setPreferableTarget(cv.dnn.DNN_TARGET_CPU)
    return network


def detect(detector: cv.FaceDetectorYN, image: np.ndarray) -> tuple[np.ndarray, int]:
    height, width = image.shape[:2]
    detector.setInputSize((width, height))
    _, faces = detector.detect(image)
    if faces is None or len(faces) == 0:
        raise RuntimeError("no face passed the YuNet threshold")
    return faces[int(np.argmax(faces[:, 14]))].astype(np.float64), len(faces)


def align(image: np.ndarray, face: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    transform = similarity(face[4:14].reshape(5, 2), TEMPLATE)
    aligned = cv.warpAffine(
        image, transform, (112, 112), flags=cv.INTER_LINEAR,
        borderMode=cv.BORDER_CONSTANT, borderValue=(0, 0, 0)
    )
    return aligned, transform


def classify(network: cv.dnn.Net, aligned: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rgb = cv.cvtColor(aligned, cv.COLOR_BGR2RGB).astype(np.float32) / 255.0
    blob = cv.dnn.blobFromImage((rgb - 0.5) / 0.5)
    network.setInput(blob, "data")
    logits = np.asarray(network.forward("label"), dtype=np.float64).reshape(-1)
    if logits.shape != (7,):
        raise RuntimeError(f"unexpected FER output shape: {logits.shape}")
    return logits, stable_softmax(logits)


def private_image(path: Path, image: np.ndarray) -> dict:
    if not cv.imwrite(str(path), image):
        raise RuntimeError(f"failed to write {path.name}")
    os.chmod(path, 0o600)
    return {"filename": path.name, "sha256": file_sha256(path),
            "size_bytes": path.stat().st_size}


def annotated(image: np.ndarray, face: np.ndarray, label: str, confidence: float) -> np.ndarray:
    result = image.copy()
    x, y, width, height = np.rint(face[:4]).astype(int)
    cv.rectangle(result, (x, y), (x + width, y + height), (0, 255, 0), 3)
    for point in np.rint(face[4:14].reshape(5, 2)).astype(int):
        cv.circle(result, tuple(point), 4, (0, 0, 255), -1)
    cv.putText(result, f"{label} {confidence:.3f}", (max(x, 0), max(y - 10, 24)),
               cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv.LINE_AA)
    return result


def timing_summary(records: list[dict]) -> dict:
    summary = {}
    for name in ("detector", "alignment", "fer", "total"):
        values = [record["timing_ms"][name] for record in records]
        summary[name] = {"min": round(min(values), 3),
                         "median": round(float(np.median(values)), 3),
                         "max": round(max(values), 3)}
    return summary


def run_sample(detector: cv.FaceDetectorYN, network: cv.dnn.Net,
               sample: list[str], private_dir: Path, runs: int) -> dict:
    sample_id, expected, condition, source_text = sample
    if expected not in LABELS:
        raise ValueError(f"unsupported expected label: {expected}")
    source = Path(source_text)
    image = cv.imread(str(source), cv.IMREAD_COLOR)
    if image is None:
        raise RuntimeError(f"failed to decode {sample_id}")
    height, width = image.shape[:2]
    records, aligned_first, face_first = [], None, None
    for index in range(1, runs + 1):
        total_start = time.perf_counter_ns()
        start = time.perf_counter_ns()
        face, face_count = detect(detector, image)
        detector_ms = (time.perf_counter_ns() - start) / 1e6
        start = time.perf_counter_ns()
        aligned_face, transform = align(image, face)
        alignment_ms = (time.perf_counter_ns() - start) / 1e6
        start = time.perf_counter_ns()
        logits, probabilities = classify(network, aligned_face)
        fer_ms = (time.perf_counter_ns() - start) / 1e6
        total_ms = (time.perf_counter_ns() - total_start) / 1e6
        prediction = int(np.argmax(probabilities))
        records.append({
            "run": index,
            "face_count": int(face_count),
            "primary_face": {"bbox_xywh": as_list(face[:4], 4),
                             "landmarks_xy": as_list(face[4:14].reshape(5, 2), 4),
                             "score": round(float(face[14]), 8)},
            "alignment_transform": as_list(transform),
            "logits": dict(zip(LABELS, as_list(logits))),
            "probabilities": dict(zip(LABELS, as_list(probabilities))),
            "prediction": {"label": LABELS[prediction],
                           "probability": round(float(probabilities[prediction]), 8)},
            "timing_ms": {"detector": round(detector_ms, 3),
                          "alignment": round(alignment_ms, 3),
                          "fer": round(fer_ms, 3), "total": round(total_ms, 3)}
        })
        if aligned_first is None:
            aligned_first, face_first = aligned_face, face
    predictions = [item["prediction"]["label"] for item in records]
    probabilities = np.asarray([list(item["probabilities"].values()) for item in records])
    boxes = np.asarray([item["primary_face"]["bbox_xywh"] for item in records])
    landmarks = np.asarray([item["primary_face"]["landmarks_xy"] for item in records])
    prediction = predictions[0] if len(set(predictions)) == 1 else "inconsistent"
    confidence = records[0]["prediction"]["probability"]
    artifacts = {
        "aligned_face": private_image(private_dir / f"{sample_id}_aligned.jpg", aligned_first),
        "annotated_preview": private_image(
            private_dir / f"{sample_id}_annotated.jpg",
            annotated(image, face_first, prediction, confidence)
        )
    }
    return {
        "sample_id": sample_id,
        "expected_visible_expression": expected,
        "capture_condition": condition,
        "input": {"sha256": file_sha256(source), "size_bytes": source.stat().st_size,
                  "decoded_width": width, "decoded_height": height},
        "summary": {
            "predicted_visible_expression": prediction,
            "matches_expected_label": prediction == expected,
            "identical_prediction_across_runs": len(set(predictions)) == 1,
            "max_probability_delta_across_runs": round(float(np.max(np.ptp(probabilities, axis=0))), 10),
            "max_bbox_delta_pixels_across_runs": round(float(np.max(np.ptp(boxes, axis=0))), 6),
            "max_landmark_delta_pixels_across_runs": round(float(np.max(np.ptp(landmarks, axis=0))), 6),
            "timing_ms": timing_summary(records)
        },
        "runs": records,
        "private_artifacts": artifacts
    }


def main() -> int:
    args = arguments()
    for model in (args.yunet, args.fer):
        if not model.is_file():
            raise FileNotFoundError(model)
    args.private_output.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(args.private_output, 0o700)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    detector, network = make_detector(args), make_fer(args.fer)
    samples = [run_sample(detector, network, sample, args.private_output, args.runs)
               for sample in args.sample]
    payload = {
        "schema_version": 1,
        "scope": "authorized_static_images_host_reference",
        "interpretation_boundary": "Visible facial-expression classification only; no identity, mental-state, medical-state, or intent inference.",
        "authorization": "Samples were supplied by the participant for this project validation.",
        "runtime": {"python": platform.python_version(), "opencv": cv.__version__,
                    "numpy": np.__version__, "platform": platform.platform(),
                    "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        "configuration": {"runs_per_sample": args.runs,
                          "detector_score_threshold": args.score_threshold,
                          "detector_nms_threshold": args.nms_threshold,
                          "detector_top_k": args.top_k,
                          "primary_face_selection": "highest YuNet score",
                          "alignment_output": [112, 112], "fer_labels": LABELS,
                          "fer_preprocessing": "BGR to RGB; float32 divide by 255; subtract 0.5; divide by 0.5",
                          "probability_derivation": "stable softmax over model output logits"},
        "models": {
            "yunet": {"filename": args.yunet.name, "sha256": file_sha256(args.yunet),
                      "size_bytes": args.yunet.stat().st_size},
            "fer": {"filename": args.fer.name, "sha256": file_sha256(args.fer),
                    "size_bytes": args.fer.stat().st_size}},
        "samples": samples
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"samples": [{"sample_id": item["sample_id"],
                                    "summary": item["summary"]} for item in samples]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
