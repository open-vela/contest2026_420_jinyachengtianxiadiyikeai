#!/usr/bin/env python3
"""Align every face in a prepared expression manifest with YuNet landmarks."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import cv2 as cv
import numpy as np

try:
    from .run_reference import TEMPLATE, similarity
except ImportError:
    from run_reference import TEMPLATE, similarity


OUTPUT_SIZE = 224
OUTPUT_TEMPLATE = TEMPLATE * (OUTPUT_SIZE / 112.0)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--yunet", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--score-threshold", type=float, default=0.45)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_empty_destination(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise RuntimeError(f"destination must be absent or empty: {output}")
    output.mkdir(parents=True, exist_ok=True)


def make_detector(path: Path, score_threshold: float) -> cv.FaceDetectorYN:
    return cv.FaceDetectorYN.create(
        str(path),
        "",
        (320, 320),
        score_threshold,
        0.3,
        5000,
        cv.dnn.DNN_BACKEND_OPENCV,
        cv.dnn.DNN_TARGET_CPU,
    )


def detect_primary(
    detector: cv.FaceDetectorYN, image: np.ndarray
) -> tuple[np.ndarray, int]:
    height, width = image.shape[:2]
    detector.setInputSize((width, height))
    _, faces = detector.detect(image)
    if faces is None or len(faces) == 0:
        raise RuntimeError("no face passed the YuNet threshold")
    areas = np.maximum(faces[:, 2], 0.0) * np.maximum(faces[:, 3], 0.0)
    return faces[int(np.argmax(areas))].astype(np.float64), len(faces)


def align_224(image: np.ndarray, face: np.ndarray) -> np.ndarray:
    transform = similarity(face[4:14].reshape(5, 2), OUTPUT_TEMPLATE)
    return cv.warpAffine(
        image,
        transform,
        (OUTPUT_SIZE, OUTPUT_SIZE),
        flags=cv.INTER_LINEAR,
        borderMode=cv.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )


def main() -> int:
    args = arguments()
    manifest_path = args.dataset / "manifest.csv"
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    if not args.yunet.is_file():
        raise FileNotFoundError(args.yunet)
    ensure_empty_destination(args.output)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open(encoding="utf-8", newline="") as stream:
        source_rows = list(csv.DictReader(stream))
    detector = make_detector(args.yunet, args.score_threshold)
    output_rows = []
    failures = []
    face_counts = Counter()
    for index, row in enumerate(source_rows, start=1):
        source = args.dataset / row["prepared"]
        image = cv.imread(str(source), cv.IMREAD_COLOR)
        if image is None:
            failures.append({"prepared": row["prepared"], "reason": "decode failed"})
            continue
        try:
            face, face_count = detect_primary(detector, image)
            aligned = align_224(image, face)
        except (RuntimeError, ValueError) as error:
            failures.append({"prepared": row["prepared"], "reason": str(error)})
            continue
        relative = Path(row["split"]) / row["label"] / Path(row["prepared"]).name
        destination = args.output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not cv.imwrite(str(destination), aligned, [cv.IMWRITE_JPEG_QUALITY, 95]):
            raise RuntimeError(f"failed to write {destination}")
        face_counts[face_count] += 1
        output_rows.append(
            {
                **row,
                "raw_prepared": row["prepared"],
                "prepared": relative.as_posix(),
                "aligned_width": OUTPUT_SIZE,
                "aligned_height": OUTPUT_SIZE,
                "detector_score": f"{float(face[14]):.8f}",
                "detected_face_count": face_count,
                "aligned_sha256": file_sha256(destination),
            }
        )
        if index % 100 == 0:
            print(f"aligned {index}/{len(source_rows)}", flush=True)

    fields = list(output_rows[0]) if output_rows else []
    output_manifest = args.output / "manifest.csv"
    if output_rows:
        with output_manifest.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(output_rows)
    evidence = {
        "schema_version": 1,
        "scope": "v_expression_yunet_five_point_alignment",
        "source_manifest_sha256": file_sha256(manifest_path),
        "yunet_sha256": file_sha256(args.yunet),
        "score_threshold": args.score_threshold,
        "input_rows": len(source_rows),
        "aligned_rows": len(output_rows),
        "failures": failures,
        "detected_face_count_histogram": {
            str(key): value for key, value in sorted(face_counts.items())
        },
        "output_size": [OUTPUT_SIZE, OUTPUT_SIZE],
        "output_manifest_sha256": file_sha256(output_manifest)
        if output_manifest.is_file()
        else None,
    }
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    if failures or len(output_rows) != len(source_rows):
        raise RuntimeError("alignment is incomplete; inspect the evidence file")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
