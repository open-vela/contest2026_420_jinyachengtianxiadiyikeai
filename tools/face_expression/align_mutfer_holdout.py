#!/usr/bin/env python3
"""Detect, validate, and align the sealed MUTFER external holdout.

This stage deliberately performs no expression inference. Every source row is
retained in the evidence so that rejected frames remain part of the later
end-to-end denominator.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2 as cv
import numpy as np

try:
    from .align_expression_dataset import align_224, make_detector
except ImportError:
    from align_expression_dataset import align_224, make_detector


MINIMUM_FACE_SIDE_PX = 48.0
MINIMUM_FACE_AREA_RATIO = 0.02
MINIMUM_ASPECT_RATIO = 0.60
MAXIMUM_ASPECT_RATIO = 1.67
MINIMUM_VISIBLE_FACE_RATIO = 0.85


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--yunet", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--score-threshold", type=float, default=0.60)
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


def face_geometry_status(
    face: np.ndarray,
    frame_width: int,
    frame_height: int,
) -> str:
    """Return the first deterministic geometry rejection reason or ``valid``."""

    if frame_width <= 0 or frame_height <= 0 or len(face) < 15:
        return "invalid_metadata"
    x, y, width, height = (float(value) for value in face[:4])
    if width <= 0 or height <= 0:
        return "non_positive_bbox"
    if min(width, height) < MINIMUM_FACE_SIDE_PX:
        return "face_too_small"
    if width * height / (frame_width * frame_height) < MINIMUM_FACE_AREA_RATIO:
        return "face_area_too_small"
    aspect_ratio = width / height
    if not MINIMUM_ASPECT_RATIO <= aspect_ratio <= MAXIMUM_ASPECT_RATIO:
        return "invalid_aspect_ratio"
    landmarks = face[4:14].reshape(5, 2)
    if not np.isfinite(landmarks).all():
        return "invalid_landmarks"
    if (
        (landmarks[:, 0] < 0).any()
        or (landmarks[:, 0] >= frame_width).any()
        or (landmarks[:, 1] < 0).any()
        or (landmarks[:, 1] >= frame_height).any()
    ):
        return "landmark_out_of_frame"
    visible_width = max(0.0, min(x + width, frame_width) - max(x, 0.0))
    visible_height = max(0.0, min(y + height, frame_height) - max(y, 0.0))
    visible_ratio = visible_width * visible_height / (width * height)
    if visible_ratio < MINIMUM_VISIBLE_FACE_RATIO:
        return "face_too_cropped"
    return "valid"


def detect_faces(detector: cv.FaceDetectorYN, image: np.ndarray) -> np.ndarray:
    height, width = image.shape[:2]
    detector.setInputSize((width, height))
    _, faces = detector.detect(image)
    if faces is None:
        return np.empty((0, 15), dtype=np.float64)
    return faces.astype(np.float64)


def main() -> int:
    args = arguments()
    if not args.manifest.is_file():
        raise FileNotFoundError(args.manifest)
    if not args.yunet.is_file():
        raise FileNotFoundError(args.yunet)
    ensure_empty_destination(args.output)
    args.evidence.parent.mkdir(parents=True, exist_ok=True)

    source_manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    source_rows = source_manifest["files"]
    if source_manifest.get("role") != "external-final-test-closed":
        raise RuntimeError("source manifest is not the sealed external holdout")

    detector = make_detector(args.yunet, args.score_threshold)
    output_rows: list[dict[str, object]] = []
    status_counts: Counter[str] = Counter()
    detected_face_counts: Counter[int] = Counter()

    for index, row in enumerate(source_rows, start=1):
        source = args.source_root / row["cache_relative_path"]
        result: dict[str, object] = {
            "label": row["label"],
            "source_relative_path": row["cache_relative_path"],
            "source_sha256": row["sha256"],
        }
        if not source.is_file() or file_sha256(source) != row["sha256"]:
            result["alignment_status"] = "source_hash_mismatch"
            status_counts["source_hash_mismatch"] += 1
            output_rows.append(result)
            continue
        image = cv.imread(str(source), cv.IMREAD_COLOR)
        if image is None:
            result["alignment_status"] = "decode_failed"
            status_counts["decode_failed"] += 1
            output_rows.append(result)
            continue

        faces = detect_faces(detector, image)
        face_count = len(faces)
        result["detected_face_count"] = face_count
        detected_face_counts[face_count] += 1
        if face_count == 0:
            result["alignment_status"] = "no_face"
            status_counts["no_face"] += 1
            output_rows.append(result)
            continue
        if face_count > 1:
            result["alignment_status"] = "multiple_faces"
            status_counts["multiple_faces"] += 1
            output_rows.append(result)
            continue

        face = faces[0]
        height, width = image.shape[:2]
        status = face_geometry_status(face, width, height)
        result.update(
            {
                "detector_score": float(face[14]),
                "bbox_xywh": [float(value) for value in face[:4]],
                "geometry_status": status,
            }
        )
        if status != "valid":
            result["alignment_status"] = status
            status_counts[status] += 1
            output_rows.append(result)
            continue

        aligned = align_224(image, face)
        relative = Path(row["label"]) / row["filename"]
        destination = args.output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not cv.imwrite(str(destination), aligned, [cv.IMWRITE_JPEG_QUALITY, 95]):
            raise RuntimeError(f"failed to write {destination}")
        result.update(
            {
                "alignment_status": "aligned",
                "aligned_relative_path": relative.as_posix(),
                "aligned_sha256": file_sha256(destination),
                "aligned_size": [224, 224],
            }
        )
        status_counts["aligned"] += 1
        output_rows.append(result)
        if index % 50 == 0:
            print(f"processed {index}/{len(source_rows)}", flush=True)

    evidence = {
        "schema_version": 1,
        "scope": "mutfer2024_yunet_alignment_without_expression_inference",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_manifest": str(args.manifest),
        "source_manifest_sha256": file_sha256(args.manifest),
        "yunet_sha256": file_sha256(args.yunet),
        "score_threshold": args.score_threshold,
        "quality_rules": {
            "required_face_count": 1,
            "minimum_face_side_px": MINIMUM_FACE_SIDE_PX,
            "minimum_face_area_ratio": MINIMUM_FACE_AREA_RATIO,
            "aspect_ratio_range": [MINIMUM_ASPECT_RATIO, MAXIMUM_ASPECT_RATIO],
            "minimum_visible_face_ratio": MINIMUM_VISIBLE_FACE_RATIO,
            "landmarks_must_be_inside_frame": True,
        },
        "expression_inference_executed": False,
        "input_rows": len(source_rows),
        "status_counts": dict(sorted(status_counts.items())),
        "detected_face_count_histogram": {
            str(key): value for key, value in sorted(detected_face_counts.items())
        },
        "rows": output_rows,
    }
    args.evidence.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in evidence.items() if key != "rows"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
